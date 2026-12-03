'''Wallet top-ups through Razorpay, against a local stand-in for the Razorpay Orders API.'''
import hashlib
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler,HTTPServer
import pytest
from application.configuration import Config

KEY_ID,KEY_SECRET,WEBHOOK_SECRET='rzp_test_local','local-secret','local-webhook-secret'

class FakeRazorpay(BaseHTTPRequestHandler):
    orders=[]
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        expected='Basic '+__import__('base64').b64encode(f'{KEY_ID}:{KEY_SECRET}'.encode()).decode()
        if self.path!='/v1/orders' or self.headers.get('Authorization')!=expected:
            self.send_response(401); self.end_headers(); return
        order={'id':f'order_{len(self.orders)+1:06d}','amount':body['amount'],'currency':body['currency'],
               'receipt':body.get('receipt'),'status':'created'}
        self.orders.append(order)
        payload=json.dumps(order).encode()
        self.send_response(200); self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(payload))); self.end_headers(); self.wfile.write(payload)
    def log_message(self,*args):
        pass

@pytest.fixture()
def razorpay(monkeypatch):
    server=HTTPServer(('127.0.0.1',0),FakeRazorpay)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    FakeRazorpay.orders=[]
    monkeypatch.setattr(Config,'RAZORPAY_KEY_ID',KEY_ID)
    monkeypatch.setattr(Config,'RAZORPAY_KEY_SECRET',KEY_SECRET)
    monkeypatch.setattr(Config,'RAZORPAY_WEBHOOK_SECRET',WEBHOOK_SECRET)
    monkeypatch.setattr(Config,'RAZORPAY_API_URL',f'http://127.0.0.1:{server.server_port}')
    yield FakeRazorpay
    server.shutdown()

def checkout_signature(order_id,payment_id):
    return hmac.new(KEY_SECRET.encode(),f'{order_id}|{payment_id}'.encode(),hashlib.sha256).hexdigest()

def webhook(shop,event,amount,order_id,payment_id='pay_hook',secret=WEBHOOK_SECRET):
    body=json.dumps({'event':event,'payload':{'payment':{'entity':{'id':payment_id,'order_id':order_id,'amount':amount,
                                                                  'currency':'INR','status':'captured'}}}}).encode()
    signature=hmac.new(secret.encode(),body,hashlib.sha256).hexdigest()
    return shop.client.post('/payments/razorpay/webhook',data=body,
                            headers={'Content-Type':'application/json','X-Razorpay-Signature':signature})


def test_without_keys_the_sandbox_tops_up_directly(shop):
    assert shop.client.get('/me/wallet/config',headers=shop.human).json['provider']=='mock'
    assert shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':100}).json['balance_inr']==2100

def test_topup_creates_a_razorpay_order_and_does_not_credit_yet(shop,razorpay):
    assert shop.client.get('/me/wallet/config',headers=shop.human).json['provider']=='razorpay'
    started=shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':500}).json
    assert started['provider']=='razorpay' and started['key_id']==KEY_ID and started['amount_paise']==50000
    assert razorpay.orders[0]['amount']==50000 and razorpay.orders[0]['currency']=='INR'
    assert shop.balance()==2000

def test_a_valid_checkout_signature_credits_once(shop,razorpay):
    order=shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':500}).json['order_id']
    proof={'razorpay_order_id':order,'razorpay_payment_id':'pay_1','razorpay_signature':checkout_signature(order,'pay_1')}
    assert shop.client.post('/me/wallet/topup/confirm',headers=shop.human,json=proof).json['balance_inr']==2500
    assert shop.client.post('/me/wallet/topup/confirm',headers=shop.human,json=proof).json['balance_inr']==2500
    assert webhook(shop,'payment.captured',50000,order).json['credited'] is False    # already credited
    assert shop.balance()==2500

def test_a_forged_checkout_signature_credits_nothing(shop,razorpay):
    order=shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':500}).json['order_id']
    response=shop.client.post('/me/wallet/topup/confirm',headers=shop.human,json={
        'razorpay_order_id':order,'razorpay_payment_id':'pay_1','razorpay_signature':'0'*64})
    assert response.status_code==400 and response.json['error']['code']=='invalid_payment_signature'
    assert shop.balance()==2000

def test_the_webhook_credits_when_the_browser_never_comes_back(shop,razorpay):
    order=shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':300}).json['order_id']
    assert webhook(shop,'payment.captured',30000,order).json['credited'] is True
    assert webhook(shop,'order.paid',30000,order).json['credited'] is False
    assert shop.balance()==2300

def test_a_webhook_with_a_bad_signature_or_wrong_amount_credits_nothing(shop,razorpay):
    order=shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':300}).json['order_id']
    assert webhook(shop,'payment.captured',30000,order,secret='wrong').status_code==400
    assert webhook(shop,'payment.captured',100,order).json=={'ignored':'amount mismatch'}
    assert shop.balance()==2000

def test_an_agent_cannot_top_up_or_confirm(shop,razorpay):
    delegation=shop.delegate()
    for path in ('/me/wallet/topup','/me/wallet/topup/confirm'):
        assert shop.client.post(path,headers=shop.bearer(delegation),json={'amount_inr':500}).status_code in (401,403)
