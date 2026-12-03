'''Wallet top-ups through Razorpay (test or live mode, chosen by the keys).

Flow: the person asks for a top-up -> the store creates a Razorpay order for that amount and
records it -> Razorpay Checkout runs in the browser -> the store credits the wallet when either
the checkout callback (signature over "order_id|payment_id" with the key secret) or the webhook
(signature over the raw body with the webhook secret) proves payment. Crediting is guarded in SQL,
so the callback and the webhook together still credit once.

Agents never touch this: they only spend what is already in the wallet, within their caps.
'''
import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.request
from sqlalchemy import update
from application import db
from application.configuration import Config
from agent.errors import ApiError
from agent.models import TopUp,Wallet,WalletTransaction,utcnow
from agent import services

MIN_TOPUP_PAISE=100
MAX_TOPUP_PAISE=10_000_000

def provider():
    '''"razorpay" when keys are set, "mock" in sandbox mode without keys, else None (top-ups off).'''
    if Config.RAZORPAY_KEY_ID and Config.RAZORPAY_KEY_SECRET:
        return 'razorpay'
    return 'mock' if Config.SANDBOX else None

def _hmac_hex(key,message):
    return hmac.new(key.encode(),message if isinstance(message,bytes) else message.encode(),hashlib.sha256).hexdigest()

def checkout_signature_valid(order_id,payment_id,signature):
    return hmac.compare_digest(_hmac_hex(Config.RAZORPAY_KEY_SECRET,f'{order_id}|{payment_id}'),str(signature or ''))

def webhook_signature_valid(raw_body,signature):
    if not Config.RAZORPAY_WEBHOOK_SECRET:
        return False
    return hmac.compare_digest(_hmac_hex(Config.RAZORPAY_WEBHOOK_SECRET,raw_body),str(signature or ''))

def _create_razorpay_order(amount_paise,receipt):
    '''POST /v1/orders with Basic auth. Returns the order id.'''
    auth=base64.b64encode(f'{Config.RAZORPAY_KEY_ID}:{Config.RAZORPAY_KEY_SECRET}'.encode()).decode()
    request=urllib.request.Request(f'{Config.RAZORPAY_API_URL}/v1/orders',method='POST',
                                   data=json.dumps({'amount':amount_paise,'currency':services.CURRENCY,'receipt':receipt}).encode(),
                                   headers={'Content-Type':'application/json','Authorization':f'Basic {auth}'})
    try:
        with urllib.request.urlopen(request,timeout=15) as response:
            return json.loads(response.read())['id']
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode(errors='replace')[:300]
        raise ApiError(502,'payment_provider_error',f'Razorpay refused the order ({exc.code}).',detail=detail,retryable=exc.code>=500)
    except (urllib.error.URLError,TimeoutError) as exc:
        raise ApiError(502,'payment_provider_unreachable','Razorpay could not be reached.',retryable=True)

def start_topup(user,amount_paise):
    '''Returns what the page needs next: a Razorpay order to pay, or (mock) the new balance.'''
    if not MIN_TOPUP_PAISE<=amount_paise<=MAX_TOPUP_PAISE:
        raise ApiError(400,'invalid_amount','Top-up must be between 1 and 100000 INR.')
    kind=provider()
    if kind is None:
        raise ApiError(503,'payments_not_configured','Top-ups are off: set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET.')
    if kind=='mock':
        return {'provider':'mock','balance_inr':services.inr(services.top_up(user,amount_paise)),'currency':services.CURRENCY}
    topup=TopUp(user_id=user.id,provider='razorpay',amount_paise=amount_paise,provider_order_id='pending')
    topup.provider_order_id=_create_razorpay_order(amount_paise,receipt=topup.id)
    db.session.add(topup)
    services.audit(user.id,'wallet.topup.start','ok',amount_paise=amount_paise,detail={'order_id':topup.provider_order_id})
    db.session.commit()
    return {'provider':'razorpay','key_id':Config.RAZORPAY_KEY_ID,'order_id':topup.provider_order_id,
            'amount_paise':amount_paise,'currency':services.CURRENCY,'topup_id':topup.id}

def _credit(topup,payment_id,via):
    '''Mark paid and credit the wallet, once. Returns True if this call did the credit.'''
    paid=db.session.execute(update(TopUp).where(TopUp.id==topup.id,TopUp.status=='created').values(
        status='paid',provider_payment_id=payment_id,paid_at=utcnow())).rowcount
    if paid!=1:
        db.session.rollback()
        return False
    services.get_wallet(topup.user_id)
    db.session.execute(update(Wallet).where(Wallet.user_id==topup.user_id).values(
        balance_paise=Wallet.balance_paise+topup.amount_paise))
    db.session.add(WalletTransaction(user_id=topup.user_id,delta_paise=topup.amount_paise,kind='topup',ref=topup.provider_order_id))
    services.audit(topup.user_id,'wallet.topup','ok',amount_paise=topup.amount_paise,
                   detail={'provider':'razorpay','order_id':topup.provider_order_id,'payment_id':payment_id,'via':via})
    db.session.commit()
    return True

def confirm_from_checkout(user,order_id,payment_id,signature):
    topup=TopUp.query.filter_by(provider_order_id=order_id,user_id=user.id).first()
    if topup is None:
        raise ApiError(404,'topup_not_found','No top-up with that order id.')
    if not checkout_signature_valid(order_id,payment_id,signature):
        services.audit(user.id,'wallet.topup','denied',amount_paise=topup.amount_paise,detail={'order_id':order_id,'why':'bad_signature'})
        db.session.commit()
        raise ApiError(400,'invalid_payment_signature','The payment signature does not match; the wallet was not credited.')
    _credit(topup,payment_id,'checkout')
    return services.get_wallet(user.id).balance_paise

def handle_webhook(raw_body,signature):
    '''Returns (status, body). Unknown or irrelevant events are acknowledged so Razorpay stops retrying.'''
    if not webhook_signature_valid(raw_body,signature):
        return 400,{'error':{'code':'invalid_webhook_signature','message':'Signature mismatch.'}}
    event=json.loads(raw_body)
    if event.get('event') not in ('payment.captured','order.paid'):
        return 200,{'ignored':event.get('event')}
    payment=event.get('payload',{}).get('payment',{}).get('entity',{})
    topup=TopUp.query.filter_by(provider_order_id=payment.get('order_id')).first()
    if topup is None:
        return 200,{'ignored':'unknown order'}
    if payment.get('amount')!=topup.amount_paise or payment.get('currency')!=services.CURRENCY:
        services.audit(topup.user_id,'wallet.topup','denied',amount_paise=topup.amount_paise,
                       detail={'order_id':topup.provider_order_id,'why':'amount_mismatch','paid':payment.get('amount')})
        db.session.commit()
        return 200,{'ignored':'amount mismatch'}
    return 200,{'credited':_credit(topup,payment.get('id'),'webhook')}
