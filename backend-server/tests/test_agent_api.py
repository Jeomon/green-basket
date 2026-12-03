'''The guarantees an agent and the person rely on, checked against the real app.'''
from conftest import app


def add(shop,delegation,name,quantity):
    return shop.client.post('/agent/v1/cart/items',headers=shop.bearer(delegation),
                            json={'product_id':shop.product(name),'quantity':quantity})

def checkout(shop,delegation,key='k1'):
    return shop.client.post('/agent/v1/checkout',headers={**shop.bearer(delegation),'Idempotency-Key':key})


# ---------- identity ----------

def test_no_token_is_401_with_a_challenge(shop):
    response=shop.client.get('/agent/v1/me')
    assert response.status_code==401
    assert response.json['error']['code']=='missing_token'
    assert response.headers['WWW-Authenticate'].startswith('Bearer')

def test_unknown_token_is_401(shop):
    response=shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer gb_nope'})
    assert response.status_code==401
    assert response.json['error']['code']=='invalid_token'

def test_agent_never_needs_the_password_and_is_named(shop):
    delegation=shop.delegate(name='GroceryBot')
    me=shop.client.get('/agent/v1/me',headers=shop.bearer(delegation))
    assert me.status_code==200
    assert me.json['agent_name']=='GroceryBot'
    assert me.json['wallet_balance_inr']==2000

def test_x_api_key_header_also_works(shop):
    delegation=shop.delegate()
    assert shop.client.get('/agent/v1/me',headers={'x-api-key':delegation['token']}).status_code==200

def test_only_a_hash_of_the_token_is_stored(shop):
    delegation=shop.delegate()
    with app.app_context():
        from agent.models import Delegation
        from application import db
        row=db.session.get(Delegation,delegation['id'])
        assert delegation['token'] not in row.token_hash
        assert row.token_hash!=delegation['token']
    listed=shop.client.get('/me/delegations',headers=shop.human).json['delegations'][0]
    assert 'token' not in listed


# ---------- permissions ----------

def test_missing_scope_is_403_and_named(shop):
    delegation=shop.delegate(scopes=['catalog:read'])
    response=add(shop,delegation,'Tomato',1)
    assert response.status_code==403
    assert response.json['error']['code']=='insufficient_scope'
    assert response.json['error']['scope']=='cart:write'
    assert 'insufficient_scope' in response.headers['WWW-Authenticate']

def test_read_only_agent_can_search(shop):
    delegation=shop.delegate(scopes=['catalog:read'])
    response=shop.client.get('/agent/v1/products?q=milk',headers=shop.bearer(delegation))
    assert response.status_code==200
    assert response.json['products'][0]['name']=='Full Cream Milk'

def test_unknown_scope_is_rejected_when_creating_a_delegation(shop):
    response=shop.client.post('/me/delegations',headers=shop.human,json={
        'agent_name':'x','scopes':['admin:everything'],'per_order_cap_inr':10,'total_cap_inr':10})
    assert response.status_code==400
    assert response.json['error']['code']=='invalid_scopes'

def test_agent_token_cannot_use_the_persons_api(shop):
    delegation=shop.delegate()
    response=shop.client.get('/me/delegations',headers={'Authentication-Token':delegation['token']})
    assert response.status_code in (401,403)


# ---------- catalog ----------

def test_search_filters_and_paginates(shop):
    delegation=shop.delegate()
    head=shop.bearer(delegation)
    cheap=shop.client.get('/agent/v1/products?max_price=40&limit=3',headers=head).json
    assert cheap['products'] and all(p['price_inr']<=40 for p in cheap['products'])
    page1=shop.client.get('/agent/v1/products?limit=5',headers=head).json
    page2=shop.client.get(f"/agent/v1/products?limit=5&cursor={page1['next_cursor']}",headers=head).json
    assert not {p['id'] for p in page1['products']}&{p['id'] for p in page2['products']}
    assert 'reviews' not in page1['products'][0]

def test_discount_is_applied_to_the_price(shop):
    delegation=shop.delegate()
    apple=shop.client.get('/agent/v1/products?q=apple',headers=shop.bearer(delegation)).json['products'][0]
    assert apple['list_price_inr']==180 and apple['price_inr']==153


# ---------- cart ----------

def test_cart_rejects_more_than_stock_and_bad_quantities(shop):
    delegation=shop.delegate()
    assert add(shop,delegation,'Tomato',9999).status_code==400
    assert add(shop,delegation,'Tomato',0).status_code==400
    assert add(shop,delegation,'Tomato','2').status_code==400
    with app.app_context():
        from product.models import Product
        from application import db
        Product.query.filter_by(name='Tomato').first().inventory=3
        db.session.commit()
    over=add(shop,delegation,'Tomato',5)
    assert over.status_code==409 and over.json['error']['code']=='insufficient_stock'
    assert over.json['error']['available']==3


# ---------- payments ----------

def test_checkout_within_limits_pays_and_returns_a_signed_receipt(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',2)         # 80
    add(shop,delegation,'Full Cream Milk',2)  # 112
    response=checkout(shop,delegation)
    assert response.status_code==200
    receipt=response.json['receipt']
    assert receipt['total_paise']==19200
    assert shop.balance()==2000-192
    assert shop.stock('Tomato')==48
    assert shop.client.get('/agent/v1/cart',headers=shop.bearer(delegation)).json['items']==[]
    check=shop.client.get(f"/agent/v1/receipts/{receipt['receipt_id']}",headers=shop.bearer(delegation)).json
    assert check['signature_valid'] is True

def test_a_tampered_receipt_does_not_verify(shop):
    from agent import services
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',1)
    body=checkout(shop,delegation).json
    forged=dict(body['receipt'],total_paise=1)
    with app.app_context():
        assert services.verify_receipt(body['receipt'],body['signature'])
        assert not services.verify_receipt(forged,body['signature'])

def test_replaying_the_same_key_charges_once(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',2)
    first=checkout(shop,delegation,'same-key')
    again=checkout(shop,delegation,'same-key')
    assert first.status_code==again.status_code==200
    assert again.json['replayed'] is True
    assert again.json['receipt']['receipt_id']==first.json['receipt']['receipt_id']
    assert shop.balance()==2000-80
    assert shop.stock('Tomato')==48

def test_checkout_requires_an_idempotency_key(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',1)
    response=shop.client.post('/agent/v1/checkout',headers=shop.bearer(delegation))
    assert response.status_code==400
    assert response.json['error']['code']=='idempotency_key_required'

def test_empty_cart_is_409(shop):
    delegation=shop.delegate()
    assert checkout(shop,delegation).json['error']['code']=='cart_empty'

def test_not_enough_money_is_402_and_nothing_changes(shop):
    delegation=shop.delegate(per_order=5000,total=5000)
    add(shop,delegation,'Basmati Rice',20)   # 20 * 126 = 2520 > 2000
    response=checkout(shop,delegation)
    assert response.status_code==402
    assert response.json['error']['code']=='insufficient_funds'
    assert shop.balance()==2000 and shop.stock('Basmati Rice')==50

def test_stock_that_vanishes_between_cart_and_checkout_is_refused(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',5)
    with app.app_context():
        from product.models import Product
        from application import db
        Product.query.filter_by(name='Tomato').first().inventory=2
        db.session.commit()
    response=checkout(shop,delegation)
    assert response.status_code==409
    assert response.json['error']['code']=='insufficient_stock'
    assert shop.balance()==2000


# ---------- spend caps and approval ----------

def test_over_the_per_order_cap_asks_the_person_and_spends_nothing(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)          # 200 > 100
    response=checkout(shop,delegation)
    assert response.status_code==202
    assert response.json['status']=='approval_required'
    assert response.json['reason']=='over_per_order_cap'
    assert shop.balance()==2000 and shop.stock('Tomato')==50
    pending=shop.client.get('/me/approvals',headers=shop.human).json['approvals']
    assert pending[0]['status']=='pending' and pending[0]['amount_inr']==200

def test_retrying_while_waiting_does_not_pile_up_approvals(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    checkout(shop,delegation,'wait')
    checkout(shop,delegation,'wait')
    assert len(shop.client.get('/me/approvals',headers=shop.human).json['approvals'])==1

def test_person_approves_then_the_purchase_goes_through_once(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    approval_id=checkout(shop,delegation,'big').json['approval_id']
    done=shop.client.post(f'/me/approvals/{approval_id}/approve',headers=shop.human)
    assert done.status_code==200 and done.json['status']=='approved'
    assert shop.balance()==2000-200 and shop.stock('Tomato')==45
    seen=shop.client.get(f'/agent/v1/approvals/{approval_id}',headers=shop.bearer(delegation)).json
    assert seen['status']=='approved' and seen['receipt']['receipt']['total_paise']==20000
    again=checkout(shop,delegation,'big')
    assert again.json['replayed'] is True and shop.balance()==2000-200
    second=shop.client.post(f'/me/approvals/{approval_id}/approve',headers=shop.human)
    assert second.status_code==409

def test_person_rejects_and_the_agent_is_told(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    approval_id=checkout(shop,delegation,'no')
    approval_id=approval_id.json['approval_id']
    shop.client.post(f'/me/approvals/{approval_id}/reject',headers=shop.human)
    assert shop.client.get(f'/agent/v1/approvals/{approval_id}',headers=shop.bearer(delegation)).json['status']=='rejected'
    again=checkout(shop,delegation,'no')
    assert again.status_code==403 and again.json['error']['code']=='approval_rejected'
    assert shop.balance()==2000

def test_cart_changed_after_asking_invalidates_the_approval(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    approval_id=checkout(shop,delegation,'sneaky').json['approval_id']
    add(shop,delegation,'Mango',20)          # the cart grows after the person was asked about 200
    response=shop.client.post(f'/me/approvals/{approval_id}/approve',headers=shop.human)
    assert response.status_code==409 and response.json['error']['code']=='cart_changed'
    assert shop.balance()==2000

def test_total_cap_is_tracked_across_orders(shop):
    delegation=shop.delegate(per_order=300,total=400)
    add(shop,delegation,'Tomato',5)          # 200
    assert checkout(shop,delegation,'a').status_code==200
    add(shop,delegation,'Tomato',5)          # another 200 fits exactly
    assert checkout(shop,delegation,'b').status_code==200
    add(shop,delegation,'Tomato',1)          # 40 more would exceed 400
    response=checkout(shop,delegation,'c')
    assert response.status_code==202 and response.json['reason']=='over_total_cap'
    me=shop.client.get('/agent/v1/me',headers=shop.bearer(delegation)).json
    assert me['spent_inr']==400 and me['remaining_inr']==0


# ---------- revocation and expiry ----------

def test_revoking_stops_the_agent_at_once_and_drops_pending_approvals(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    approval_id=checkout(shop,delegation,'r').json['approval_id']
    revoked=shop.client.post(f"/me/delegations/{delegation['id']}/revoke",headers=shop.human)
    assert revoked.json['status']=='revoked'
    after=shop.client.get('/agent/v1/me',headers=shop.bearer(delegation))
    assert after.status_code==401 and after.json['error']['code']=='token_revoked'
    approvals=shop.client.get('/me/approvals',headers=shop.human).json['approvals']
    assert [a['status'] for a in approvals if a['id']==approval_id]==['rejected']

def test_expired_delegation_is_refused(shop):
    delegation=shop.delegate()
    with app.app_context():
        from datetime import timedelta
        from application import db
        from agent.models import Delegation,utcnow
        db.session.get(Delegation,delegation['id']).expires_at=utcnow()-timedelta(seconds=1)
        db.session.commit()
    response=shop.client.get('/agent/v1/me',headers=shop.bearer(delegation))
    assert response.status_code==401 and response.json['error']['code']=='token_expired'

def test_one_person_cannot_touch_anothers_delegation(shop):
    delegation=shop.delegate()
    other=shop.client.post('/user/manager/signin',json={'email':'manager@greenbasket.local','password':'demo123'}).json['token']
    response=shop.client.post(f"/me/delegations/{delegation['id']}/revoke",headers={'Authentication-Token':other})
    assert response.status_code in (401,403)


# ---------- audit ----------

def test_the_audit_log_records_allowed_denied_and_the_persons_decisions(shop):
    delegation=shop.delegate(scopes=['catalog:read','cart:read','cart:write','order:place'],per_order=100,total=1000)
    shop.client.get('/agent/v1/products?q=tomato',headers=shop.bearer(delegation))
    shop.client.get('/agent/v1/orders',headers=shop.bearer(delegation))      # not allowed: no order:read
    add(shop,delegation,'Tomato',5)
    approval_id=checkout(shop,delegation,'aud').json['approval_id']
    shop.client.post(f'/me/approvals/{approval_id}/reject',headers=shop.human)
    events=shop.client.get('/me/audit',headers=shop.human).json['events']
    seen={(e['action'],e['outcome'],e['actor']) for e in events}
    assert ('delegation.create','ok','user') in seen
    assert ('catalog.search','ok','agent') in seen
    assert ('orders.read','denied','agent') in seen
    assert ('checkout','approval_required','agent') in seen
    assert ('approval.reject','ok','user') in seen
    assert all(e['agent']=='TestBot' for e in events if e['actor']=='agent')


# ---------- the person's own checkout uses the same rules ----------

def test_the_persons_own_checkout_pays_from_the_wallet_and_checks_stock(shop):
    shop.client.post('/cart/add',headers=shop.human,json={'id':shop.product('Tomato'),'quantity':3})
    response=shop.client.delete('/cart/order',headers=shop.human)
    assert response.status_code==200 and response.json['orders'][0]['name']=='Tomato'
    assert shop.balance()==2000-120 and shop.stock('Tomato')==47

def test_wallet_topup_validates_and_credits(shop):
    assert shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':-5}).status_code==400
    assert shop.client.post('/me/wallet/topup',headers=shop.human,json={'amount_inr':500}).json['balance_inr']==2500


# ---------- errors the old frontend relied on ----------

def test_review_sentiment_now_needs_a_login(shop):
    response=shop.client.post('/review/sentiment',json={'user_id':'x','product_id':'y','like_count':1,'dislike_count':0})
    assert response.status_code==401
