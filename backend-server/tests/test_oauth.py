'''The connector "Sign in" flow: the store as an OAuth 2.1 authorization server.'''
import base64
import hashlib
import json
import urllib.parse
from secrets import token_urlsafe
import pytest
from conftest import app
from application.configuration import Config
from agent import oauth

REDIRECT='https://claude.example/api/mcp/auth_callback'

def pkce():
    verifier=token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    return verifier,challenge

def register(shop,**extra):
    response=shop.client.post('/oauth/register',json={'client_name':'Claude','redirect_uris':[REDIRECT],**extra})
    assert response.status_code==201,response.json
    return response.json

def start(shop,client_id,challenge,scope='catalog:read cart:write order:place',resource=None,redirect_uri=REDIRECT):
    query={'response_type':'code','client_id':client_id,'redirect_uri':redirect_uri,'state':'xyz',
           'code_challenge':challenge,'code_challenge_method':'S256','scope':scope,'resource':resource or Config.MCP_URL}
    return shop.client.get('/oauth/authorize?'+urllib.parse.urlencode(query))

def request_id(response):
    assert response.status_code==302,response.get_data(as_text=True)
    return urllib.parse.parse_qs(urllib.parse.urlsplit(response.headers['Location']).query)['request'][0]

def consent(shop,rid,approve=True,scopes=('catalog:read','cart:read','cart:write','order:place'),per_order=300,total=600):
    body={'approve':approve,'scopes':list(scopes),'per_order_cap_inr':per_order,'total_cap_inr':total}
    response=shop.client.post(f'/me/oauth/requests/{rid}/decision',headers=shop.human,json=body)
    assert response.status_code==200,response.json
    return urllib.parse.parse_qs(urllib.parse.urlsplit(response.json['redirect_to']).query)

def exchange(shop,client_id,code,verifier,**extra):
    return shop.client.post('/oauth/token',data={'grant_type':'authorization_code','client_id':client_id,'code':code,
                                                 'code_verifier':verifier,'redirect_uri':REDIRECT,'resource':Config.MCP_URL,**extra})

def connect(shop,**consent_args):
    client=register(shop)
    verifier,challenge=pkce()
    answer=consent(shop,request_id(start(shop,client['client_id'],challenge)),**consent_args)
    tokens=exchange(shop,client['client_id'],answer['code'][0],verifier).json
    return client,tokens


def test_metadata_advertises_pkce_cimd_and_iss(shop):
    meta=shop.client.get('/.well-known/oauth-authorization-server').json
    assert meta['issuer']==Config.PUBLIC_URL
    assert meta['code_challenge_methods_supported']==['S256']
    assert meta['client_id_metadata_document_supported'] is True
    assert meta['authorization_response_iss_parameter_supported'] is True
    assert set(meta['grant_types_supported'])=={'authorization_code','refresh_token'}

def test_full_sign_in_gives_a_capped_audience_bound_delegation(shop):
    client=register(shop)
    verifier,challenge=pkce()
    response=start(shop,client['client_id'],challenge)
    assert response.headers['Location'].startswith(f'{Config.WEB_URL}/user/customer/oauth/consent?request=')
    rid=request_id(response)
    details=shop.client.get(f'/me/oauth/requests/{rid}',headers=shop.human).json
    assert details['client_name']=='Claude' and details['requested_scopes']==['catalog:read','cart:write','order:place']
    answer=consent(shop,rid)
    assert answer['state']==['xyz'] and answer['iss']==[Config.PUBLIC_URL]
    tokens=exchange(shop,client['client_id'],answer['code'][0],verifier)
    assert tokens.status_code==200 and tokens.headers['Cache-Control']=='no-store'
    body=tokens.json
    assert body['token_type']=='Bearer' and body['expires_in']>3000 and body['refresh_token'].startswith('gbr_')
    me=shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+body['access_token']}).json
    assert me['agent_name']=='Claude' and me['audience']==Config.MCP_URL
    assert me['per_order_cap_inr']==300 and me['total_cap_inr']==600
    listed=shop.client.get('/me/delegations',headers=shop.human).json['delegations'][0]
    assert listed['connected_by']=='oauth'

def test_the_person_can_narrow_scopes_and_the_token_obeys(shop):
    _,tokens=connect(shop,scopes=('catalog:read',))
    head={'Authorization':'Bearer '+tokens['access_token']}
    assert shop.client.get('/agent/v1/products?q=milk',headers=head).status_code==200
    assert shop.client.get('/agent/v1/cart',headers=head).status_code==403

def test_the_person_can_decline(shop):
    client=register(shop)
    _,challenge=pkce()
    answer=consent(shop,request_id(start(shop,client['client_id'],challenge)),approve=False)
    assert answer['error']==['access_denied'] and 'code' not in answer

def test_a_code_works_once_and_only_with_the_right_verifier(shop):
    client=register(shop)
    verifier,challenge=pkce()
    code=consent(shop,request_id(start(shop,client['client_id'],challenge)))['code'][0]
    wrong=exchange(shop,client['client_id'],code,'not-the-verifier')
    assert wrong.status_code==400 and wrong.json['error']=='invalid_grant'
    assert exchange(shop,client['client_id'],code,verifier).status_code==200
    again=exchange(shop,client['client_id'],code,verifier)
    assert again.status_code==400 and again.json['error']=='invalid_grant'

def test_another_client_cannot_redeem_the_code(shop):
    client=register(shop)
    thief=register(shop)
    verifier,challenge=pkce()
    code=consent(shop,request_id(start(shop,client['client_id'],challenge)))['code'][0]
    assert exchange(shop,thief['client_id'],code,verifier).json['error']=='invalid_grant'

def test_pkce_is_mandatory_and_unregistered_redirects_are_refused(shop):
    client=register(shop)
    no_pkce=shop.client.get('/oauth/authorize?'+urllib.parse.urlencode({
        'response_type':'code','client_id':client['client_id'],'redirect_uri':REDIRECT,'state':'s'}))
    assert 'error=invalid_request' in no_pkce.headers['Location']
    _,challenge=pkce()
    evil=start(shop,client['client_id'],challenge,redirect_uri='https://evil.example/cb')
    assert evil.status_code==400    # answered here, never redirected to the unregistered address

def test_tokens_for_another_resource_are_refused(shop):
    client=register(shop)
    _,challenge=pkce()
    response=start(shop,client['client_id'],challenge,resource='https://other-server.example/mcp')
    assert 'error=invalid_target' in response.headers['Location']

def test_refresh_rotates_and_the_old_refresh_token_dies(shop):
    client,tokens=connect(shop)
    renewed=shop.client.post('/oauth/token',data={'grant_type':'refresh_token','client_id':client['client_id'],
                                                  'refresh_token':tokens['refresh_token']}).json
    assert renewed['access_token']!=tokens['access_token']
    assert shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+tokens['access_token']}).status_code==401
    assert shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+renewed['access_token']}).status_code==200
    replay=shop.client.post('/oauth/token',data={'grant_type':'refresh_token','client_id':client['client_id'],
                                                 'refresh_token':tokens['refresh_token']})
    assert replay.json['error']=='invalid_grant'

def test_an_expired_access_token_is_refused_until_refreshed(shop):
    from application import db
    from agent.models import Delegation,utcnow
    _,tokens=connect(shop)
    with app.app_context():
        row=Delegation.query.filter_by(oauth_client_id=Delegation.oauth_client_id).first()
        row.access_expires_at=utcnow()
        db.session.commit()
    response=shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+tokens['access_token']})
    assert response.status_code==401 and response.json['error']['code']=='token_expired'

def test_revoking_in_the_store_kills_access_and_refresh(shop):
    client,tokens=connect(shop)
    delegation=shop.client.get('/me/delegations',headers=shop.human).json['delegations'][0]
    shop.client.post(f"/me/delegations/{delegation['id']}/revoke",headers=shop.human)
    assert shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+tokens['access_token']}).status_code==401
    refresh=shop.client.post('/oauth/token',data={'grant_type':'refresh_token','client_id':client['client_id'],
                                                  'refresh_token':tokens['refresh_token']})
    assert refresh.json['error']=='invalid_grant'

def test_the_client_can_revoke_its_own_access(shop):
    client,tokens=connect(shop)
    assert shop.client.post('/oauth/revoke',data={'client_id':client['client_id'],'token':tokens['refresh_token']}).status_code==200
    assert shop.client.get('/agent/v1/me',headers={'Authorization':'Bearer '+tokens['access_token']}).status_code==401

def test_confidential_clients_must_send_their_secret(shop):
    client=register(shop,token_endpoint_auth_method='client_secret_post')
    verifier,challenge=pkce()
    code=consent(shop,request_id(start(shop,client['client_id'],challenge)))['code'][0]
    assert exchange(shop,client['client_id'],code,verifier).status_code==401
    ok=exchange(shop,client['client_id'],code,verifier,client_secret=client['client_secret'])
    assert ok.status_code==200

def test_registration_rejects_unsafe_redirects(shop):
    for uri in ('http://evil.example/cb','javascript:alert(1)','https://x.example/cb#frag'):
        response=shop.client.post('/oauth/register',json={'client_name':'x','redirect_uris':[uri]})
        assert response.status_code==400,uri
    assert shop.client.post('/oauth/register',json={'client_name':'cli','redirect_uris':['http://127.0.0.1:3333/cb']}).status_code==201


# ---------- Client ID Metadata Documents ----------

CIMD_URL='https://claude.example/oauth/client-metadata.json'

@pytest.fixture()
def cimd(monkeypatch):
    documents={}
    monkeypatch.setattr(oauth,'_public_host',lambda host: host!='internal.example')
    monkeypatch.setattr(oauth,'fetch_client_metadata',lambda url: documents[url])
    return documents

def test_a_url_client_id_is_fetched_and_validated(shop,cimd):
    cimd[CIMD_URL]={'client_id':CIMD_URL,'client_name':'Claude','redirect_uris':[REDIRECT],'token_endpoint_auth_method':'none'}
    verifier,challenge=pkce()
    rid=request_id(start(shop,CIMD_URL,challenge))
    assert shop.client.get(f'/me/oauth/requests/{rid}',headers=shop.human).json['client_verified_by']=='metadata document'
    code=consent(shop,rid)['code'][0]
    assert exchange(shop,CIMD_URL,code,verifier).status_code==200

def test_a_metadata_document_must_name_itself_and_its_redirects(shop,cimd):
    _,challenge=pkce()
    cimd[CIMD_URL]={'client_id':'https://someone-else.example/c.json','client_name':'Claude','redirect_uris':[REDIRECT]}
    assert start(shop,CIMD_URL,challenge).status_code==400
    cimd[CIMD_URL]={'client_id':CIMD_URL,'client_name':'Claude','redirect_uris':['https://other.example/cb']}
    assert start(shop,CIMD_URL,challenge).status_code==400    # REDIRECT is not in the document

def test_metadata_urls_on_private_networks_are_not_fetched(shop,cimd):
    url='https://internal.example/client.json'
    cimd[url]={'client_id':url,'client_name':'x','redirect_uris':[REDIRECT]}
    _,challenge=pkce()
    assert start(shop,url,challenge).status_code==400
