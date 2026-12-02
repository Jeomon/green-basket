from datetime import timedelta
from functools import wraps
from flask import Blueprint,request,jsonify,g
from flask_security import auth_token_required,roles_required,current_user
from application import db
from order.models import Order
from product.models import Product
from agent import services
from agent.errors import ApiError
from agent.models import Delegation,Approval,AuditLog,CheckoutRecord,SCOPES,utcnow
import json

agent_api=Blueprint('agent_api',__name__,url_prefix='/agent/v1')
human_api=Blueprint('human_api',__name__,url_prefix='/me')

@agent_api.app_errorhandler(ApiError)
def handle_api_error(error):
    return error.response()

def body_json():
    data=request.get_json(silent=True)
    if data is None:
        data={}
    if not isinstance(data,dict):
        raise ApiError(400,'invalid_body','The request body must be a JSON object.')
    return data

# ---------- agent authentication ----------

def _challenge(error=None,scope=None):
    '''WWW-Authenticate value. Add resource_metadata here when the OAuth discovery document exists.'''
    parts=[]
    if error:
        parts.append(f'error="{error}"')
    if scope:
        parts.append(f'scope="{scope}"')
    return 'Bearer '+', '.join(parts) if parts else 'Bearer'

def _presented_token():
    header=request.headers.get('Authorization','')
    if header.lower().startswith('bearer '):
        return header[7:].strip()
    return request.headers.get('x-api-key','').strip() or None

def authenticate():
    token=_presented_token()
    if not token:
        raise ApiError(401,'missing_token','Send the agent token as "Authorization: Bearer <token>" or "x-api-key".',
                       headers={'WWW-Authenticate':_challenge()})
    delegation=Delegation.query.filter_by(token_hash=services.hash_token(token)).first()
    if delegation is None:
        raise ApiError(401,'invalid_token','This token is not recognised.',headers={'WWW-Authenticate':_challenge('invalid_token')})
    if delegation.status!='active':
        services.audit(delegation.user_id,'auth','denied',delegation,detail={'why':delegation.status})
        db.session.commit()
        raise ApiError(401,f'token_{delegation.status}',f'This agent\'s access is {delegation.status}.',
                       hint='Ask the person to create a new delegation.',
                       headers={'WWW-Authenticate':_challenge('invalid_token')})
    delegation.last_used_at=utcnow()
    return delegation

def agent_endpoint(action,scope=None,audit_ok=True):
    '''Authenticate the agent, check the scope, run the handler, and record the outcome in the audit log.'''
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            delegation=authenticate()
            g.delegation=delegation
            g.user=delegation.user
            g.audit_detail=None
            if scope and scope not in delegation.scope_list:
                services.audit(delegation.user_id,action,'denied',delegation,detail={'missing_scope':scope})
                db.session.commit()
                raise ApiError(403,'insufficient_scope',f'This agent is not allowed to use {scope}.',
                               scope=scope,hint='Ask the person for a delegation that includes this scope.',
                               headers={'WWW-Authenticate':_challenge('insufficient_scope',scope)})
            try:
                result=fn(*args,**kwargs)
            except ApiError as error:
                db.session.rollback()
                services.audit(delegation.user_id,action,'error',delegation,detail={'code':error.code,**(g.audit_detail or {})})
                db.session.commit()
                raise
            if audit_ok:
                services.audit(delegation.user_id,action,'ok',delegation,detail=g.audit_detail)
            db.session.commit()
            return result
        return wrapper
    return decorator

# ---------- agent API ----------

@agent_api.get('/me')
@agent_endpoint('session.read',audit_ok=False)   # the MCP server calls this on every request to check the token
def agent_me():
    delegation=g.delegation
    wallet=services.get_wallet(g.user.id)
    return jsonify({'agent_name':delegation.agent_name,'acting_for':f'{g.user.first_name} {g.user.last_name}'.strip(),
                    'scopes':delegation.scope_list,'expires_at':delegation.expires_at.isoformat()+'Z',
                    'wallet_balance_inr':services.inr(wallet.balance_paise),'currency':services.CURRENCY,
                    **services._limits(delegation)})

@agent_api.get('/categories')
@agent_endpoint('catalog.categories','catalog:read')
def agent_categories():
    return jsonify({'categories':services.categories()})

@agent_api.get('/products')
@agent_endpoint('catalog.search','catalog:read')
def agent_products():
    args=request.args
    def number(name):
        raw=args.get(name)
        if raw in (None,''):
            return None
        try:
            return float(raw)
        except ValueError:
            raise ApiError(400,'invalid_parameter',f'{name} must be a number.')
    vegetarian=args.get('vegetarian')
    if vegetarian not in (None,'','true','false'):
        raise ApiError(400,'invalid_parameter','vegetarian must be true or false.')
    g.audit_detail={k:v for k,v in args.items()}
    result=services.search_products(q=args.get('q'),category=args.get('category'),max_price=number('max_price'),
                                    vegetarian=None if vegetarian in (None,'') else vegetarian=='true',
                                    in_stock_only=args.get('in_stock_only','true')!='false',
                                    limit=args.get('limit',20),cursor=args.get('cursor'))
    return jsonify(result)

@agent_api.get('/products/<product_id>')
@agent_endpoint('catalog.get','catalog:read')
def agent_product(product_id):
    g.audit_detail={'product_id':product_id}
    product=db.session.get(Product,product_id)
    if product is None:
        raise ApiError(404,'product_not_found','No product with that id.',hint='Use the products search to find valid ids.')
    return jsonify(services.product_view(product))

@agent_api.get('/cart')
@agent_endpoint('cart.read','cart:read',audit_ok=False)
def agent_cart():
    return jsonify(services.cart_view(g.user))

@agent_api.post('/cart/items')
@agent_endpoint('cart.add','cart:write')
def agent_cart_add():
    data=body_json()
    product_id=data.get('product_id')
    if not isinstance(product_id,str) or not product_id:
        raise ApiError(400,'invalid_parameter','product_id is required.')
    g.audit_detail={'product_id':product_id,'quantity':data.get('quantity')}
    services.set_cart_item(g.user,product_id,data.get('quantity'))
    db.session.flush()
    return jsonify(services.cart_view(g.user))

@agent_api.delete('/cart/items/<product_id>')
@agent_endpoint('cart.remove','cart:write')
def agent_cart_remove(product_id):
    g.audit_detail={'product_id':product_id}
    services.remove_cart_item(g.user,product_id)
    db.session.flush()
    return jsonify(services.cart_view(g.user))

@agent_api.post('/checkout')
@agent_endpoint('checkout','order:place',audit_ok=False)
def agent_checkout():
    key=request.headers.get('Idempotency-Key','').strip()
    if not key or len(key)>128:
        raise ApiError(400,'idempotency_key_required','Send an Idempotency-Key header (1 to 128 characters).',
                       hint='Reuse the same key when retrying the same checkout, so you are never charged twice.')
    status,body=services.checkout(g.user,delegation=g.delegation,idempotency_key=key)
    return jsonify(body),status

@agent_api.get('/approvals/<approval_id>')
@agent_endpoint('approval.read','order:place',audit_ok=False)
def agent_approval(approval_id):
    approval=db.session.get(Approval,approval_id)
    if approval is None or approval.delegation_id!=g.delegation.id:
        raise ApiError(404,'approval_not_found','No such approval for this agent.')
    view=services.approval_view(approval)
    if approval.status=='approved':
        record=CheckoutRecord.query.filter_by(receipt_id=approval.receipt_id).first()
        view['receipt']=json.loads(record.receipt)
    return jsonify(view)

@agent_api.get('/orders')
@agent_endpoint('orders.read','order:read',audit_ok=False)
def agent_orders():
    records=CheckoutRecord.query.filter_by(user_id=g.user.id).order_by(CheckoutRecord.created_at.desc()).limit(50).all()
    return jsonify({'receipts':[json.loads(r.receipt) for r in records]})

@agent_api.get('/receipts/<receipt_id>')
@agent_endpoint('receipt.read','order:read',audit_ok=False)
def agent_receipt(receipt_id):
    record=CheckoutRecord.query.filter_by(receipt_id=receipt_id,user_id=g.user.id).first()
    if record is None:
        raise ApiError(404,'receipt_not_found','No such receipt.')
    stored=json.loads(record.receipt)
    stored['signature_valid']=services.verify_receipt(stored['receipt'],stored['signature'])
    return jsonify(stored)

# ---------- the person's own API ----------

def customer(fn):
    @wraps(fn)
    @auth_token_required
    @roles_required('Customer')
    def wrapper(*args,**kwargs):
        g.user=current_user._get_current_object()
        return fn(*args,**kwargs)
    return wrapper

@human_api.get('/wallet')
@customer
def wallet():
    balance=services.get_wallet(g.user.id).balance_paise
    db.session.commit()
    txns=WalletTransactionQuery(g.user.id)
    return jsonify({'balance_inr':services.inr(balance),'currency':services.CURRENCY,'transactions':txns})

def WalletTransactionQuery(user_id):
    from agent.models import WalletTransaction
    rows=WalletTransaction.query.filter_by(user_id=user_id).order_by(WalletTransaction.id.desc()).limit(20).all()
    return [{'time':r.created_at.isoformat()+'Z','kind':r.kind,'amount_inr':services.inr(r.delta_paise),'receipt_id':r.ref} for r in rows]

@human_api.post('/wallet/topup')
@customer
def wallet_topup():
    data=body_json()
    try:
        amount=services.to_paise(data.get('amount_inr'))
    except (TypeError,ValueError):
        raise ApiError(400,'invalid_amount','amount_inr must be a number.')
    balance=services.top_up(g.user,amount)
    return jsonify({'balance_inr':services.inr(balance),'currency':services.CURRENCY})

@human_api.get('/scopes')
@customer
def scopes():
    return jsonify({'scopes':[{'name':name,'description':text} for name,text in SCOPES.items()]})

@human_api.get('/delegations')
@customer
def delegations():
    rows=Delegation.query.filter_by(user_id=g.user.id).order_by(Delegation.created_at.desc()).all()
    return jsonify({'delegations':[services.delegation_view(d) for d in rows]})

@human_api.post('/delegations')
@customer
def delegation_create():
    data=body_json()
    name=data.get('agent_name')
    if not isinstance(name,str) or not name.strip() or len(name)>60:
        raise ApiError(400,'invalid_agent_name','agent_name is required (up to 60 characters).')
    scopes=services.validate_scopes(data.get('scopes'))
    try:
        per_order=services.to_paise(data.get('per_order_cap_inr'))
        total=services.to_paise(data.get('total_cap_inr'))
        hours=float(data.get('expires_in_hours',24))
    except (TypeError,ValueError):
        raise ApiError(400,'invalid_limits','per_order_cap_inr, total_cap_inr and expires_in_hours must be numbers.')
    if per_order<=0 or total<=0 or per_order>total or total>100_000_000:
        raise ApiError(400,'invalid_limits','Caps must be positive, and the per-order cap cannot exceed the total cap.')
    if not 0<hours<=24*30:
        raise ApiError(400,'invalid_limits','expires_in_hours must be between 0 and 720.')
    token=services.new_token()
    delegation=Delegation(user_id=g.user.id,agent_name=name.strip(),scopes=' '.join(scopes),
                          per_order_cap_paise=per_order,total_cap_paise=total,token_hash=services.hash_token(token),
                          token_prefix=token[:8],expires_at=utcnow()+timedelta(hours=hours))
    db.session.add(delegation)
    services.audit(g.user.id,'delegation.create','ok',delegation,detail={'scopes':scopes},actor='user')
    db.session.commit()
    # The token is shown once; only its hash is kept.
    return jsonify({**services.delegation_view(delegation),'token':token}),201

@human_api.post('/delegations/<delegation_id>/revoke')
@customer
def delegation_revoke(delegation_id):
    delegation=db.session.get(Delegation,delegation_id)
    if delegation is None or delegation.user_id!=g.user.id:
        raise ApiError(404,'delegation_not_found','No such delegation.')
    if delegation.revoked_at is None:
        delegation.revoked_at=utcnow()
        for approval in Approval.query.filter_by(delegation_id=delegation.id,status='pending').all():
            approval.status='rejected'
            approval.decided_at=utcnow()
        services.audit(g.user.id,'delegation.revoke','ok',delegation,actor='user')
        db.session.commit()
    return jsonify(services.delegation_view(delegation))

@human_api.get('/approvals')
@customer
def approvals():
    rows=Approval.query.filter_by(user_id=g.user.id).order_by(Approval.created_at.desc()).limit(50).all()
    rows.sort(key=lambda a:a.status!='pending')
    return jsonify({'approvals':[services.approval_view(a) for a in rows]})

@human_api.post('/approvals/<approval_id>/approve')
@customer
def approval_approve(approval_id):
    return jsonify(services.approval_view(services.decide_approval(g.user,approval_id,True)))

@human_api.post('/approvals/<approval_id>/reject')
@customer
def approval_reject(approval_id):
    return jsonify(services.approval_view(services.decide_approval(g.user,approval_id,False)))

@human_api.get('/audit')
@customer
def audit_log():
    try:
        limit=max(1,min(int(request.args.get('limit',100)),500))
    except ValueError:
        raise ApiError(400,'invalid_parameter','limit must be a number.')
    query=AuditLog.query.filter_by(user_id=g.user.id)
    if request.args.get('delegation_id'):
        query=query.filter_by(delegation_id=request.args['delegation_id'])
    rows=query.order_by(AuditLog.id.desc()).limit(limit).all()
    return jsonify({'events':[services.audit_row(r) for r in rows]})
