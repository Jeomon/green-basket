import os
import sys
import tempfile

# Must be set before the application is imported: it builds its tables at import time.
_dir=tempfile.mkdtemp(prefix='gb-test-')
os.environ['GB_SANDBOX']='1'
os.environ['GB_DATABASE_URL']='sqlite:///'+os.path.join(_dir,'test.sqlite3')
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from application import app,db
import seed as seed_module
from agent.models import Wallet,Delegation,Approval,AuditLog,WalletTransaction,CheckoutRecord,Mandate,MemoryEntry,TopUp,OAuthRequest,OAuthGrant,OAuthClient
from cart.models import Cart
from order.models import Order
from product.models import Product

seed_module.seed()

class Shop:
    def __init__(self,client):
        self.client=client
        self.human=self._signin()

    def _signin(self):
        response=self.client.post('/user/customer/signin',json={'email':seed_module.CUSTOMER_EMAIL,'password':seed_module.DEMO_PASSWORD})
        assert response.json['access'] is True,response.json
        return {'Authentication-Token':response.json['token']}

    def delegate(self,scopes=None,per_order=500,total=1000,hours=24,name='TestBot'):
        scopes=scopes if scopes is not None else ['catalog:read','cart:read','cart:write','order:place','order:read']
        response=self.client.post('/me/delegations',headers=self.human,json={
            'agent_name':name,'scopes':scopes,'per_order_cap_inr':per_order,'total_cap_inr':total,'expires_in_hours':hours})
        assert response.status_code==201,response.json
        return response.json

    @staticmethod
    def bearer(delegation):
        return {'Authorization':'Bearer '+delegation['token']}

    def product(self,name):
        with app.app_context():
            return Product.query.filter_by(name=name).first().id

    def stock(self,name):
        with app.app_context():
            return Product.query.filter_by(name=name).first().inventory

    def balance(self):
        return self.client.get('/me/wallet',headers=self.human).json['balance_inr']

@pytest.fixture()
def shop():
    '''A clean customer each test: wallet 2000 INR, empty cart, no delegations, stock restored.'''
    client=app.test_client()
    with app.app_context():
        for model in (OAuthGrant,OAuthRequest,OAuthClient,TopUp,CheckoutRecord,Mandate,MemoryEntry,Approval,AuditLog,WalletTransaction,Order,Cart,Delegation):
            model.query.delete()
        for product in Product.query.all():
            product.inventory=50
        from user.models import User
        user=User.query.filter_by(email=seed_module.CUSTOMER_EMAIL).first()
        wallet=db.session.get(Wallet,user.id)
        wallet.balance_paise=200000
        db.session.commit()
    return Shop(client)
