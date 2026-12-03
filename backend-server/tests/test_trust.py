'''Proof and memory: receipts and mandates a third party can verify, and preferences the person controls.'''
from conftest import app
from agent import signing


def add(shop,delegation,name,quantity):
    return shop.client.post('/agent/v1/cart/items',headers=shop.bearer(delegation),
                            json={'product_id':shop.product(name),'quantity':quantity})

def checkout(shop,delegation,key='k1'):
    return shop.client.post('/agent/v1/checkout',headers={**shop.bearer(delegation),'Idempotency-Key':key})

def public_keys(shop):
    response=shop.client.get('/.well-known/jwks.json')
    assert response.status_code==200
    return response.json


# ---------- receipts: Ed25519, checkable with the public key alone ----------

def test_public_key_is_published_without_a_login(shop):
    keys=public_keys(shop)['keys']
    assert len(keys)==1 and keys[0]['kty']=='OKP' and keys[0]['crv']=='Ed25519'
    assert 'd' not in keys[0]    # never the private half

def test_a_third_party_verifies_a_receipt_with_only_the_published_key(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',2)
    body=checkout(shop,delegation).json
    jwks=public_keys(shop)
    assert body['signature']['alg']=='EdDSA'
    assert body['signature']['kid']==jwks['keys'][0]['kid']
    assert signing.verify_with_jwks(body['receipt'],body['signature'],jwks)
    assert not signing.verify_with_jwks(dict(body['receipt'],total_paise=1),body['signature'],jwks)

def test_a_signature_from_another_key_is_refused(shop):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',1)
    body=checkout(shop,delegation).json
    forged=dict(body['signature'],value=signing.b64url(Ed25519PrivateKey.generate().sign(signing.canonical(body['receipt']))))
    assert not signing.verify_with_jwks(body['receipt'],forged,public_keys(shop))


# ---------- mandates: the person's consent, signed ----------

def test_giving_access_issues_a_signed_intent_mandate(shop):
    delegation=shop.delegate(per_order=300,total=900,name='MandateBot')
    mandate=delegation['intent_mandate']['mandate']
    assert mandate['type']=='intent_mandate' and mandate['agent']=='MandateBot'
    assert mandate['per_order_cap_paise']==30000 and mandate['total_cap_paise']==90000
    assert signing.verify_with_jwks(mandate,delegation['intent_mandate']['signature'],public_keys(shop))

def test_a_receipt_names_the_intent_mandate_it_was_bought_under(shop):
    delegation=shop.delegate()
    add(shop,delegation,'Tomato',1)
    receipt=checkout(shop,delegation).json['receipt']
    assert receipt['authorized_by']=={'mandate_id':delegation['intent_mandate']['mandate']['mandate_id'],'kind':'intent'}
    fetched=shop.client.get(f"/agent/v1/mandates/{receipt['authorized_by']['mandate_id']}",headers=shop.bearer(delegation))
    assert fetched.status_code==200 and fetched.json['mandate']['delegation_id']==delegation['id']

def test_an_approved_purchase_cites_a_cart_mandate_for_that_exact_cart(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)    # 200 > 100
    asked=checkout(shop,delegation,'big').json
    assert asked['status']=='approval_required'
    shop.client.post(f"/me/approvals/{asked['approval_id']}/approve",headers=shop.human)
    receipt=checkout(shop,delegation,'big').json['receipt']
    assert receipt['authorized_by']['kind']=='cart'
    mandate=shop.client.get(f"/agent/v1/mandates/{receipt['authorized_by']['mandate_id']}",headers=shop.bearer(delegation)).json
    assert mandate['mandate']['amount_paise']==receipt['total_paise']==20000
    assert mandate['mandate']['approval_id']==asked['approval_id']
    assert signing.verify_with_jwks(mandate['mandate'],mandate['signature'],public_keys(shop))

def test_an_agent_cannot_read_another_agents_mandate(shop):
    mine=shop.delegate(name='A')
    other=shop.delegate(name='B')
    response=shop.client.get(f"/agent/v1/mandates/{other['intent_mandate']['mandate']['mandate_id']}",headers=shop.bearer(mine))
    assert response.status_code==404

def test_the_person_sees_every_mandate(shop):
    shop.delegate(name='A')
    shop.delegate(name='B')
    listed=shop.client.get('/me/mandates',headers=shop.human).json['mandates']
    assert sorted(m['mandate']['agent'] for m in listed)==['A','B']


# ---------- approval link ----------

def test_over_cap_checkout_hands_the_agent_a_link_for_the_person(shop):
    delegation=shop.delegate(per_order=100,total=1000)
    add(shop,delegation,'Tomato',5)
    asked=checkout(shop,delegation).json
    assert asked['approval_url'].endswith(f"/user/customer/dashboard/agents?approval={asked['approval_id']}")


# ---------- memory ----------

MEMORY_SCOPES=['catalog:read','memory:read','memory:write']

def test_memory_needs_its_own_scopes(shop):
    delegation=shop.delegate(scopes=['catalog:read'])
    assert shop.client.get('/agent/v1/memory',headers=shop.bearer(delegation)).status_code==403
    response=shop.client.put('/agent/v1/memory/diet',headers=shop.bearer(delegation),json={'value':'vegetarian'})
    assert response.status_code==403 and response.json['error']['scope']=='memory:write'

def test_read_only_memory_cannot_write(shop):
    delegation=shop.delegate(scopes=['memory:read'])
    assert shop.client.get('/agent/v1/memory',headers=shop.bearer(delegation)).status_code==200
    assert shop.client.put('/agent/v1/memory/diet',headers=shop.bearer(delegation),json={'value':'x'}).status_code==403

def test_agent_saves_a_preference_and_the_person_sees_who_wrote_it(shop):
    delegation=shop.delegate(scopes=MEMORY_SCOPES,name='Chef')
    saved=shop.client.put('/agent/v1/memory/diet',headers=shop.bearer(delegation),json={'value':'vegetarian, no mushrooms'})
    assert saved.status_code==200 and saved.json['written_by']=='Chef'
    entries=shop.client.get('/me/memory',headers=shop.human).json['entries']
    assert entries==[{**saved.json}]
    events=shop.client.get('/me/audit',headers=shop.human).json['events']
    assert any(e['action']=='memory.write' and e['agent']=='Chef' for e in events)

def test_the_person_edits_and_deletes_memory(shop):
    delegation=shop.delegate(scopes=MEMORY_SCOPES)
    shop.client.put('/me/memory/usual_basket',headers=shop.human,json={'value':'milk 2, bread 1'})
    assert shop.client.get('/agent/v1/memory',headers=shop.bearer(delegation)).json['entries'][0]['written_by']=='user'
    assert shop.client.delete('/me/memory/usual_basket',headers=shop.human).status_code==200
    assert shop.client.get('/agent/v1/memory',headers=shop.bearer(delegation)).json['entries']==[]
    assert shop.client.delete('/me/memory/usual_basket',headers=shop.human).status_code==404

def test_memory_rejects_bad_keys_and_oversized_values(shop):
    delegation=shop.delegate(scopes=MEMORY_SCOPES)
    head=shop.bearer(delegation)
    assert shop.client.put('/agent/v1/memory/Bad Key!',headers=head,json={'value':'x'}).status_code==400
    assert shop.client.put('/agent/v1/memory/diet',headers=head,json={'value':''}).status_code==400
    assert shop.client.put('/agent/v1/memory/diet',headers=head,json={'value':'x'*501}).status_code==400

def test_memory_is_capped(shop):
    head=shop.human
    for i in range(50):
        assert shop.client.put(f'/me/memory/k{i}',headers=head,json={'value':'v'}).status_code==200
    full=shop.client.put('/me/memory/one-more',headers=head,json={'value':'v'})
    assert full.status_code==409 and full.json['error']['code']=='memory_full'

def test_revoked_agent_loses_memory_access(shop):
    delegation=shop.delegate(scopes=MEMORY_SCOPES)
    shop.client.post(f"/me/delegations/{delegation['id']}/revoke",headers=shop.human)
    assert shop.client.get('/agent/v1/memory',headers=shop.bearer(delegation)).status_code==401


# ---------- discovery ----------

def test_openapi_documents_every_agent_route(shop):
    spec=shop.client.get('/openapi.json').json
    assert spec['openapi'].startswith('3.1')
    documented={(path,method.upper()) for path,ops in spec['paths'].items() for method in ops}
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith('/agent/v1/'):
            path=rule.rule.replace('<','{').replace('>','}')
            for method in rule.methods-{'HEAD','OPTIONS'}:
                assert (path,method) in documented,(path,method)

def test_llms_txt_points_at_the_api_and_the_rules(shop):
    text=shop.client.get('/llms.txt').get_data(as_text=True)
    assert '/openapi.json' in text and 'approval_url' in text and 'Idempotency-Key' in text


# ---------- quantities by weight ----------

def test_weight_products_take_quarter_steps_and_price_exactly(shop):
    delegation=shop.delegate()
    head=shop.bearer(delegation)
    tomato=shop.client.get('/agent/v1/products?q=tomato',headers=head).json['products'][0]
    assert tomato['unit']=='Kg' and tomato['quantity_step']==0.25
    cart=add(shop,delegation,'Tomato',1.25).json
    assert cart['items'][0]['quantity']==1.25 and cart['total_inr']==50    # 40 INR/Kg
    receipt=checkout(shop,delegation).json['receipt']
    assert receipt['lines'][0]['quantity']==1.25 and receipt['total_paise']==5000
    assert shop.stock('Tomato')==48.75 and shop.balance()==2000-50

def test_weight_products_reject_odd_fractions(shop):
    delegation=shop.delegate()
    response=add(shop,delegation,'Tomato',0.3)
    assert response.status_code==400 and response.json['error']['quantity_step']==0.25
    assert add(shop,delegation,'Tomato',0.1).status_code==400

def test_unit_products_stay_whole(shop):
    delegation=shop.delegate()
    response=add(shop,delegation,'Butter',1.5)    # sold per 100 g pack
    assert response.status_code==400 and response.json['error']['quantity_step']==1
    assert add(shop,delegation,'Butter',2.0).json['items'][0]['quantity']==2
