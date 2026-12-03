'''The store as an OAuth 2.1 authorization server, so an MCP connector's "Sign in" works.

What the person sees: the connector sends them to Green Basket, they sign in, choose what the agent
may do and its spend caps, and approve. What the connector gets: an access token that is an ordinary
delegation (same scopes, caps, audit log, revocation), bound to the MCP server as its audience, plus
a refresh token that is rotated on every use.

Implements: RFC 8414 metadata, PKCE (S256 only), RFC 8707 resource indicators, RFC 9207 iss in the
authorization response, Client ID Metadata Documents (preferred) and RFC 7591 dynamic registration
(deprecated in MCP 2026-07-28, kept for older clients).
'''
import base64
import hashlib
import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta
from secrets import token_urlsafe
from flask import Blueprint,request,jsonify,redirect,g
from application import db
from application.configuration import Config
from agent import services
from agent.errors import ApiError
from agent.models import Delegation,OAuthClient,OAuthRequest,OAuthGrant,SCOPES,utcnow
from agent.routes import customer,body_json

oauth_api=Blueprint('oauth_api',__name__)

ACCESS_TOKEN_TTL=timedelta(hours=1)
CODE_TTL=timedelta(minutes=5)
REQUEST_TTL=timedelta(minutes=15)
CIMD_CACHE=timedelta(hours=24)
CIMD_MAX_BYTES=16_384
DEFAULT_SCOPES=['catalog:read','cart:read','cart:write','order:place']

def issuer():
    return Config.PUBLIC_URL

def _hash(value):
    return hashlib.sha256(value.encode()).hexdigest()

def _oauth_error(error,description,status=400,headers=None):
    response=jsonify({'error':error,'error_description':description})
    response.status_code=status
    response.headers['Cache-Control']='no-store'
    for name,value in (headers or {}).items():
        response.headers[name]=value
    return response

# ---------- discovery ----------

@oauth_api.get('/.well-known/oauth-authorization-server')
def metadata():
    base=issuer()
    return jsonify({
        'issuer':base,
        'authorization_endpoint':f'{base}/oauth/authorize',
        'token_endpoint':f'{base}/oauth/token',
        'registration_endpoint':f'{base}/oauth/register',
        'revocation_endpoint':f'{base}/oauth/revoke',
        'response_types_supported':['code'],
        'grant_types_supported':['authorization_code','refresh_token'],
        'code_challenge_methods_supported':['S256'],
        'token_endpoint_auth_methods_supported':['none','client_secret_post','client_secret_basic'],
        'scopes_supported':list(SCOPES),
        'client_id_metadata_document_supported':True,
        'authorization_response_iss_parameter_supported':True,
        'service_documentation':f'{base}/llms.txt',
    })

# ---------- clients ----------

def _redirect_uri_allowed(uri):
    '''https anywhere, or http only on the loopback interface (native and CLI clients).'''
    try:
        parts=urllib.parse.urlsplit(uri)
    except ValueError:
        return False
    if parts.fragment or not parts.netloc:
        return False
    if parts.scheme=='https':
        return True
    return parts.scheme=='http' and parts.hostname in ('localhost','127.0.0.1','::1')

def _public_host(hostname):
    '''Refuse metadata URLs that resolve to private, loopback or link-local addresses (SSRF).'''
    try:
        addresses={info[4][0] for info in socket.getaddrinfo(hostname,443)}
    except socket.gaierror:
        return False
    return all(ipaddress.ip_address(a).is_global for a in addresses)

def fetch_client_metadata(url):
    '''GET a Client ID Metadata Document. Separate so tests can replace it.'''
    request_=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'GreenBasket-OAuth'})
    with urllib.request.urlopen(request_,timeout=5) as response:
        return json.loads(response.read(CIMD_MAX_BYTES+1)[:CIMD_MAX_BYTES])

def _is_metadata_url(client_id):
    parts=urllib.parse.urlsplit(client_id)
    return parts.scheme=='https' and parts.netloc and parts.path not in ('','/')

def resolve_client(client_id):
    '''The client for this id, fetching (and caching) a metadata document for URL ids.'''
    if not client_id:
        return None
    client=db.session.get(OAuthClient,client_id)
    if client is not None and (client.kind=='dcr' or utcnow()-client.fetched_at<CIMD_CACHE):
        return client
    if not _is_metadata_url(client_id):
        return None
    if not _public_host(urllib.parse.urlsplit(client_id).hostname):
        return None
    try:
        document=fetch_client_metadata(client_id)
    except (urllib.error.URLError,TimeoutError,ValueError):
        return client    # keep a stale cached copy if the client's site is briefly down
    uris=document.get('redirect_uris') if isinstance(document,dict) else None
    if (document.get('client_id')!=client_id or not isinstance(document.get('client_name'),str)
            or not isinstance(uris,list) or not uris or not all(isinstance(u,str) and _redirect_uri_allowed(u) for u in uris)):
        return None
    if client is None:
        client=OAuthClient(client_id=client_id,kind='cimd')
        db.session.add(client)
    client.client_name=document['client_name'][:80]
    client.redirect_uris=json.dumps(uris)
    client.fetched_at=utcnow()
    db.session.commit()
    return client

@oauth_api.post('/oauth/register')
def register():
    '''RFC 7591 dynamic registration (deprecated in MCP 2026-07-28; kept for clients without CIMD).'''
    data=request.get_json(silent=True) or {}
    uris=data.get('redirect_uris')
    if not isinstance(uris,list) or not uris or not all(isinstance(u,str) and _redirect_uri_allowed(u) for u in uris):
        return _oauth_error('invalid_redirect_uri','redirect_uris must be https URLs, or http on localhost.')
    method=data.get('token_endpoint_auth_method','none')
    if method not in ('none','client_secret_post','client_secret_basic'):
        return _oauth_error('invalid_client_metadata','Unsupported token_endpoint_auth_method.')
    name=data.get('client_name') if isinstance(data.get('client_name'),str) and data.get('client_name').strip() else 'MCP client'
    client=OAuthClient(client_id='gbc_'+token_urlsafe(16),kind='dcr',client_name=name.strip()[:80],redirect_uris=json.dumps(uris))
    body={'client_id':client.client_id,'client_name':client.client_name,'redirect_uris':uris,
          'grant_types':['authorization_code','refresh_token'],'response_types':['code'],
          'token_endpoint_auth_method':method,'client_id_issued_at':int(utcnow().timestamp())}
    if method!='none':
        secret=token_urlsafe(32)
        client.secret_hash=_hash(secret)
        body['client_secret']=secret
        body['client_secret_expires_at']=0
    db.session.add(client)
    db.session.commit()
    response=jsonify(body)
    response.status_code=201
    response.headers['Cache-Control']='no-store'
    return response

# ---------- authorization ----------

def canonical_resource(resource):
    '''The MCP server the token is for. Accepts the /mcp URL or its origin, case-insensitive host.'''
    target=urllib.parse.urlsplit(Config.MCP_URL)
    if not resource:
        return None
    parts=urllib.parse.urlsplit(resource)
    if parts.fragment or parts.scheme.lower()!=target.scheme or (parts.netloc or '').lower()!=target.netloc.lower():
        return None
    if parts.path.rstrip('/') not in ('',target.path.rstrip('/')):
        return None
    return Config.MCP_URL

def _redirect_with(uri,**params):
    params={k:v for k,v in params.items() if v is not None}
    joiner='&' if urllib.parse.urlsplit(uri).query else '?'
    return uri+joiner+urllib.parse.urlencode(params)

@oauth_api.get('/oauth/authorize')
def authorize():
    args=request.args
    client=resolve_client(args.get('client_id'))
    if client is None:
        return _oauth_error('invalid_client','Unknown client_id, or its metadata document could not be validated.')
    redirect_uri=args.get('redirect_uri')
    if redirect_uri not in json.loads(client.redirect_uris):
        # Never redirect to an unregistered address: answer here instead.
        return _oauth_error('invalid_request','redirect_uri is not registered for this client.')
    state=args.get('state')
    def fail(error,description):
        return redirect(_redirect_with(redirect_uri,error=error,error_description=description,state=state,iss=issuer()))
    if args.get('response_type')!='code':
        return fail('unsupported_response_type','Only response_type=code is supported.')
    if args.get('code_challenge_method')!='S256' or not args.get('code_challenge'):
        return fail('invalid_request','PKCE with code_challenge_method=S256 is required.')
    resource=canonical_resource(args.get('resource') or Config.MCP_URL)
    if resource is None:
        return fail('invalid_target','resource must be this store\'s MCP server.')
    asked=[s for s in (args.get('scope') or '').split() if s in SCOPES]
    pending=OAuthRequest(client_id=client.client_id,redirect_uri=redirect_uri,state=state,
                         code_challenge=args['code_challenge'],scope=' '.join(asked),resource=resource)
    db.session.add(pending)
    db.session.commit()
    # The person decides on the store's own page, signed in as themselves.
    return redirect(f'{Config.WEB_URL}/user/customer/oauth/consent?request={pending.id}')

def _pending_request(request_id):
    pending=db.session.get(OAuthRequest,request_id or '')
    if pending is None or pending.status!='pending' or utcnow()-pending.created_at>REQUEST_TTL:
        raise ApiError(404,'authorization_request_not_found','This sign-in request has expired or was already answered.',
                       hint='Start the connection again from the AI app.')
    return pending

@oauth_api.get('/me/oauth/requests/<request_id>')
@customer
def consent_details(request_id):
    pending=_pending_request(request_id)
    client=db.session.get(OAuthClient,pending.client_id)
    asked=pending.scope.split() if pending.scope else DEFAULT_SCOPES
    return jsonify({'id':pending.id,'client_name':client.client_name,'client_id':client.client_id,
                    'client_verified_by':'metadata document' if client.kind=='cimd' else 'self-registered',
                    'redirect_host':urllib.parse.urlsplit(pending.redirect_uri).netloc,'resource':pending.resource,
                    'requested_scopes':asked,
                    'scopes':[{'name':n,'description':d} for n,d in SCOPES.items()]})

@oauth_api.post('/me/oauth/requests/<request_id>/decision')
@customer
def consent_decision(request_id):
    pending=_pending_request(request_id)
    data=body_json()
    if not data.get('approve'):
        pending.status='denied'
        pending.user_id=g.user.id
        services.audit(g.user.id,'oauth.deny','ok',detail={'client_id':pending.client_id},actor='user')
        db.session.commit()
        return jsonify({'redirect_to':_redirect_with(pending.redirect_uri,error='access_denied',
                                                     error_description='The person declined.',state=pending.state,iss=issuer())})
    scopes=services.validate_scopes(data.get('scopes'))
    try:
        per_order=services.to_paise(data.get('per_order_cap_inr'))
        total=services.to_paise(data.get('total_cap_inr'))
        hours=float(data.get('expires_in_hours',24*7))
    except (TypeError,ValueError):
        raise ApiError(400,'invalid_limits','per_order_cap_inr, total_cap_inr and expires_in_hours must be numbers.')
    if per_order<=0 or total<=0 or per_order>total or total>100_000_000 or not 0<hours<=24*90:
        raise ApiError(400,'invalid_limits','Caps must be positive with per-order at most total; expiry up to 90 days.')
    client=db.session.get(OAuthClient,pending.client_id)
    delegation=Delegation(user_id=g.user.id,agent_name=client.client_name,scopes=' '.join(scopes),
                          per_order_cap_paise=per_order,total_cap_paise=total,
                          # No usable token until the code is exchanged.
                          token_hash='pending:'+token_urlsafe(24),token_prefix='oauth',
                          expires_at=utcnow()+timedelta(hours=hours),oauth_client_id=client.client_id,
                          audience=pending.resource)
    db.session.add(delegation)
    db.session.flush()
    mandate=services.issue_intent_mandate(delegation)
    code=token_urlsafe(32)
    pending.status='approved'
    pending.user_id=g.user.id
    pending.delegation_id=delegation.id
    pending.code_hash=_hash(code)
    pending.code_expires_at=utcnow()+CODE_TTL
    services.audit(g.user.id,'oauth.authorize','ok',delegation,
                   detail={'client_id':client.client_id,'scopes':scopes,'mandate_id':mandate.id},actor='user')
    db.session.commit()
    return jsonify({'redirect_to':_redirect_with(pending.redirect_uri,code=code,state=pending.state,iss=issuer())})

# ---------- tokens ----------

def _client_from_token_request(form):
    '''(client, error_response). Public clients send only client_id; confidential ones a secret too.'''
    client_id,secret=form.get('client_id'),form.get('client_secret')
    header=request.headers.get('Authorization','')
    if header.lower().startswith('basic '):
        try:
            raw=base64.b64decode(header[6:]).decode()
            client_id,secret=(urllib.parse.unquote(p) for p in raw.split(':',1))
        except ValueError:
            return None,_oauth_error('invalid_client','Malformed Basic credentials.',401)
    client=resolve_client(client_id)
    if client is None:
        return None,_oauth_error('invalid_client','Unknown client.',401)
    if client.secret_hash and _hash(secret or '')!=client.secret_hash:
        return None,_oauth_error('invalid_client','Client authentication failed.',401)
    return client,None

def _issue_tokens(delegation,client):
    access=services.new_token()
    refresh='gbr_'+token_urlsafe(32)
    delegation.token_hash=services.hash_token(access)
    delegation.token_prefix=access[:8]
    delegation.access_expires_at=min(utcnow()+ACCESS_TOKEN_TTL,delegation.expires_at)
    grant=OAuthGrant.query.filter_by(delegation_id=delegation.id).first()
    if grant is None:
        grant=OAuthGrant(delegation_id=delegation.id,client_id=client.client_id,refresh_hash=_hash(refresh))
        db.session.add(grant)
    else:
        grant.refresh_hash=_hash(refresh)
    expires_in=int((delegation.access_expires_at-utcnow()).total_seconds())
    response=jsonify({'access_token':access,'token_type':'Bearer','expires_in':expires_in,
                      'refresh_token':refresh,'scope':' '.join(delegation.scope_list)})
    response.headers['Cache-Control']='no-store'
    return response

@oauth_api.post('/oauth/token')
def token():
    form=request.form
    client,error=_client_from_token_request(form)
    if error:
        return error
    grant_type=form.get('grant_type')
    if grant_type=='authorization_code':
        pending=OAuthRequest.query.filter_by(code_hash=_hash(form.get('code') or '')).first()
        if (pending is None or pending.status!='approved' or pending.client_id!=client.client_id
                or utcnow()>pending.code_expires_at):
            return _oauth_error('invalid_grant','The code is invalid, expired, used, or for another client.')
        if form.get('redirect_uri') and form.get('redirect_uri')!=pending.redirect_uri:
            return _oauth_error('invalid_grant','redirect_uri does not match the authorization request.')
        verifier=form.get('code_verifier') or ''
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
        if challenge!=pending.code_challenge:
            return _oauth_error('invalid_grant','PKCE verification failed.')
        if form.get('resource') and canonical_resource(form.get('resource'))!=pending.resource:
            return _oauth_error('invalid_target','resource does not match the authorization request.')
        pending.status='used'    # a code works once
        delegation=db.session.get(Delegation,pending.delegation_id)
        if delegation.status!='active':
            db.session.commit()
            return _oauth_error('invalid_grant','The person has already revoked this access.')
        response=_issue_tokens(delegation,client)
        services.audit(delegation.user_id,'oauth.token','ok',delegation,detail={'grant':'authorization_code'})
        db.session.commit()
        return response
    if grant_type=='refresh_token':
        grant=OAuthGrant.query.filter_by(refresh_hash=_hash(form.get('refresh_token') or '')).first()
        if grant is None or grant.client_id!=client.client_id:
            return _oauth_error('invalid_grant','Unknown or already-used refresh token.')
        delegation=db.session.get(Delegation,grant.delegation_id)
        if delegation.status!='active':
            return _oauth_error('invalid_grant',f'This access is {delegation.status}; the person must connect again.')
        if form.get('scope') and not set(form['scope'].split())<=set(delegation.scope_list):
            return _oauth_error('invalid_scope','A refresh cannot add scopes.')
        response=_issue_tokens(delegation,client)
        services.audit(delegation.user_id,'oauth.token','ok',delegation,detail={'grant':'refresh_token'})
        db.session.commit()
        return response
    return _oauth_error('unsupported_grant_type','Use authorization_code or refresh_token.')

@oauth_api.post('/oauth/revoke')
def revoke():
    '''RFC 7009: the client gives up its access. Revokes the whole delegation.'''
    client,error=_client_from_token_request(request.form)
    if error:
        return error
    value=request.form.get('token') or ''
    grant=OAuthGrant.query.filter_by(refresh_hash=_hash(value)).first()
    delegation=(db.session.get(Delegation,grant.delegation_id) if grant
                else Delegation.query.filter_by(token_hash=services.hash_token(value)).first())
    if delegation is not None and delegation.oauth_client_id==client.client_id and delegation.revoked_at is None:
        delegation.revoked_at=utcnow()
        services.audit(delegation.user_id,'delegation.revoke','ok',delegation,detail={'by':'client'},actor='agent')
        db.session.commit()
    return '',200
