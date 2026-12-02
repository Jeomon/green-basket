'''Money, cart and checkout rules shared by the agent API, the person's own API and the MCP server.

Every limit is enforced here, not in the routes, so no entry point can skip one.
'''
import hashlib
import hmac
import json
from datetime import date,datetime
from secrets import token_urlsafe
from uuid import uuid4
from sqlalchemy import update,func
from sqlalchemy.exc import IntegrityError
from application import db
from application.configuration import Config
from product.models import Product
from category.models import Category
from review.models import Review
from cart.models import Cart
from order.models import Order
from agent.models import Delegation,Approval,AuditLog,Wallet,WalletTransaction,CheckoutRecord,SCOPES,utcnow
from agent.errors import ApiError

CURRENCY='INR'
MAX_LINE_QUANTITY=100

# ---------- money ----------

def inr(paise):
    return round(paise/100,2)

def to_paise(rupees):
    return int(round(float(rupees)*100))

def unit_price_paise(product):
    '''Price of one unit after the product's discount, in paise.'''
    list_price=to_paise(product.price)
    discount=product.discount or 0
    return int(round(list_price*(1-discount/100)))

# ---------- audit ----------

def audit(user_id,action,outcome,delegation=None,amount_paise=None,detail=None,actor=None):
    '''Add an audit row to the current transaction. The caller commits.'''
    if actor is None:
        actor='agent' if delegation is not None else 'user'
    db.session.add(AuditLog(user_id=user_id,delegation_id=delegation.id if delegation else None,
                            actor=actor,agent_name=delegation.agent_name if delegation else None,
                            action=action,outcome=outcome,amount_paise=amount_paise,
                            detail=json.dumps(detail) if detail is not None else None))

def audit_row(row):
    return {'id':row.id,'time':row.ts.isoformat()+'Z','actor':row.actor,'agent':row.agent_name,
            'delegation_id':row.delegation_id,'action':row.action,'outcome':row.outcome,
            'amount_inr':inr(row.amount_paise) if row.amount_paise is not None else None,
            'detail':json.loads(row.detail) if row.detail else None}

# ---------- wallet ----------

def get_wallet(user_id):
    wallet=db.session.get(Wallet,user_id)
    if wallet is None:
        wallet=Wallet(user_id=user_id,balance_paise=0)
        db.session.add(wallet)
        db.session.flush()
    return wallet

def top_up(user,amount_paise):
    if amount_paise<=0 or amount_paise>10_000_000:
        raise ApiError(400,'invalid_amount','Top-up must be between 0.01 and 100000 INR.')
    wallet=get_wallet(user.id)
    wallet.balance_paise+=amount_paise
    db.session.add(WalletTransaction(user_id=user.id,delta_paise=amount_paise,kind='topup'))
    audit(user.id,'wallet.topup','ok',amount_paise=amount_paise)
    db.session.commit()
    return wallet.balance_paise

# ---------- catalog ----------

def _ratings(product_ids):
    if not product_ids:
        return {}
    rows=db.session.query(Review.product_id,func.avg(Review.rating),func.count(Review.rating)).filter(
        Review.product_id.in_(product_ids)).group_by(Review.product_id).all()
    return {pid:(round(float(avg),2),count) for pid,avg,count in rows}

def product_view(product,ratings=None):
    ratings=ratings if ratings is not None else _ratings([product.id])
    rating,count=ratings.get(product.id,(None,0))
    return {'id':product.id,'name':product.name,'category':product.category.name,
            'vegetarian':product.category.vegetarian,
            'unit':product.unit,'price_inr':inr(unit_price_paise(product)),
            'list_price_inr':product.price,'discount_percent':product.discount or 0,
            'in_stock':product.inventory,'origin':product.origin,'supplier':product.supplier,
            'expiry_date':product.expiry_date.strftime('%Y-%m-%d'),
            'description':product.description,'rating':rating,'review_count':count}

def search_products(q=None,category=None,max_price=None,vegetarian=None,in_stock_only=True,limit=20,cursor=None):
    limit=max(1,min(int(limit or 20),50))
    try:
        offset=int(cursor) if cursor else 0
    except ValueError:
        raise ApiError(400,'invalid_cursor','cursor must be the value returned as next_cursor.')
    query=Product.query.join(Category,Product.category_id==Category.id).filter(Product.expiry_date>=date.today())
    if q:
        like=f'%{q}%'
        query=query.filter(db.or_(Product.name.ilike(like),Product.description.ilike(like),Product.supplier.ilike(like)))
    if category:
        query=query.filter(Category.name.ilike(category))
    if vegetarian is not None:
        query=query.filter(Category.vegetarian=='yes') if vegetarian else query.filter(Category.vegetarian!='yes')
    if in_stock_only:
        query=query.filter(Product.inventory>0)
    products=query.order_by(Product.name).all()
    if max_price is not None:
        ceiling=to_paise(max_price)
        products=[p for p in products if unit_price_paise(p)<=ceiling]
    page=products[offset:offset+limit]
    ratings=_ratings([p.id for p in page])
    return {'products':[product_view(p,ratings) for p in page],'total':len(products),
            'next_cursor':str(offset+limit) if offset+limit<len(products) else None}

def categories():
    return [{'name':c.name,'consumable':c.consumable,'vegetarian':c.vegetarian} for c in Category.query.order_by(Category.name).all()]

# ---------- cart ----------

def cart_lines(user):
    lines=[]
    for item in Cart.query.filter_by(user_id=user.id).all():
        product=item.product
        unit=unit_price_paise(product)
        lines.append({'product_id':product.id,'name':product.name,'unit':product.unit,'quantity':item.quantity,
                      'unit_price_paise':unit,'line_total_paise':unit*item.quantity,'in_stock':product.inventory})
    lines.sort(key=lambda l:l['name'])
    return lines

def line_view(line):
    return {'product_id':line['product_id'],'name':line['name'],'quantity':line['quantity'],'unit':line['unit'],
            'unit_price_inr':inr(line['unit_price_paise']),'line_total_inr':inr(line['line_total_paise'])}

def cart_view(user):
    lines=cart_lines(user)
    total=sum(l['line_total_paise'] for l in lines)
    return {'items':[line_view(l) for l in lines],'total_inr':inr(total),'currency':CURRENCY}

def cart_fingerprint(lines):
    canon=json.dumps([(l['product_id'],l['quantity'],l['unit_price_paise']) for l in lines],sort_keys=True)
    return hashlib.sha256(canon.encode()).hexdigest()

def set_cart_item(user,product_id,quantity):
    if not isinstance(quantity,int) or isinstance(quantity,bool) or quantity<1 or quantity>MAX_LINE_QUANTITY:
        raise ApiError(400,'invalid_quantity',f'quantity must be a whole number from 1 to {MAX_LINE_QUANTITY}.')
    product=db.session.get(Product,product_id)
    if product is None:
        raise ApiError(404,'product_not_found','No product with that id.',hint='Use search_products to find valid ids.')
    if product.expiry_date<date.today():
        raise ApiError(409,'product_expired',f'{product.name} is past its expiry date.')
    if quantity>product.inventory:
        raise ApiError(409,'insufficient_stock',f'Only {product.inventory:g} {product.unit} of {product.name} in stock.',
                       product_id=product.id,available=product.inventory)
    item=Cart.query.filter_by(user_id=user.id,product_id=product_id).first()
    if item:
        item.quantity=quantity
    else:
        db.session.add(Cart(quantity=quantity,product=product,user=user))
    return product

def remove_cart_item(user,product_id):
    removed=Cart.query.filter_by(user_id=user.id,product_id=product_id).delete()
    if not removed:
        raise ApiError(404,'not_in_cart','That product is not in the cart.')

# ---------- receipts ----------

def _canonical(payload):
    return json.dumps(payload,sort_keys=True,separators=(',',':')).encode()

def sign_receipt(payload):
    return hmac.new(Config.RECEIPT_SIGNING_KEY.encode(),_canonical(payload),hashlib.sha256).hexdigest()

def verify_receipt(payload,signature):
    return hmac.compare_digest(sign_receipt(payload),str(signature))

# ---------- checkout ----------

def _record_response(record,replayed):
    stored=json.loads(record.receipt)
    return 200,{'status':'completed','replayed':replayed,'receipt':stored['receipt'],'signature':stored['signature']}

def _existing(scope,key):
    if not key:
        return None
    return CheckoutRecord.query.filter_by(scope=scope,idempotency_key=key).first()

def _approval_body(approval,delegation):
    return {'status':'approval_required','approval_id':approval.id,'amount_inr':inr(approval.amount_paise),
            'reason':approval.reason,
            'message':'This purchase is over the limits the person set for this agent. They have been asked to approve it.',
            'poll':f'GET /agent/v1/approvals/{approval.id}',
            'limits':_limits(delegation)}

def _limits(delegation):
    return {'per_order_cap_inr':inr(delegation.per_order_cap_paise),'total_cap_inr':inr(delegation.total_cap_paise),
            'spent_inr':inr(delegation.spent_paise),
            'remaining_inr':inr(max(delegation.total_cap_paise-delegation.spent_paise,0))}

def checkout(user,delegation=None,idempotency_key=None,skip_cap=False):
    '''Pay for the whole cart from the wallet. Returns (http_status, body).

    Order of checks: replay, stock, funds, then the delegation's caps. Past the checks the stock
    decrement, the wallet debit, the order rows, the cart clear and the receipt are written in one
    transaction, each guarded in SQL so a concurrent request cannot take stock or money twice.
    '''
    scope=delegation.id if delegation else 'user'
    record=_existing(scope,idempotency_key)
    if record:
        return _record_response(record,replayed=True)

    if idempotency_key and not skip_cap:
        pending=Approval.query.filter_by(delegation_id=scope,idempotency_key=idempotency_key).first()
        if pending is not None and pending.status=='pending':
            return 202,_approval_body(pending,delegation)
        if pending is not None and pending.status=='rejected':
            raise ApiError(403,'approval_rejected','The person rejected this purchase.')

    lines=cart_lines(user)
    if not lines:
        raise ApiError(409,'cart_empty','The cart is empty.',hint='Add products with add_to_cart first.')
    total=sum(l['line_total_paise'] for l in lines)

    for line in lines:
        product=db.session.get(Product,line['product_id'])
        if product.expiry_date<date.today():
            raise ApiError(409,'product_expired',f'{product.name} is past its expiry date.',product_id=product.id)
        if line['quantity']>product.inventory:
            raise ApiError(409,'insufficient_stock',f'Only {product.inventory:g} {product.unit} of {product.name} in stock.',
                           product_id=product.id,available=product.inventory)

    wallet=get_wallet(user.id)
    if wallet.balance_paise<total:
        raise ApiError(402,'insufficient_funds',
                       f'The wallet holds {inr(wallet.balance_paise)} INR but the cart costs {inr(total)} INR.',
                       balance_inr=inr(wallet.balance_paise),required_inr=inr(total),
                       hint='The person has to top up the wallet.')

    if delegation is not None and not skip_cap:
        remaining=delegation.total_cap_paise-delegation.spent_paise
        reason=None
        if total>delegation.per_order_cap_paise:
            reason='over_per_order_cap'
        elif total>remaining:
            reason='over_total_cap'
        if reason:
            approval=Approval(delegation_id=delegation.id,user_id=user.id,amount_paise=total,
                              cart_fingerprint=cart_fingerprint(lines),
                              cart_summary=json.dumps([line_view(l) for l in lines]),
                              reason=reason,idempotency_key=idempotency_key)
            db.session.add(approval)
            audit(user.id,'checkout','approval_required',delegation,total,{'approval_id':approval.id,'reason':reason})
            db.session.commit()
            return 202,_approval_body(approval,delegation)

    receipt_id='rcpt_'+uuid4().hex[:16]
    try:
        for line in lines:
            taken=db.session.execute(update(Product).where(
                Product.id==line['product_id'],Product.inventory>=line['quantity']
            ).values(inventory=Product.inventory-line['quantity'])).rowcount
            if taken!=1:
                raise ApiError(409,'insufficient_stock',f"{line['name']} just ran out.",retryable=True,product_id=line['product_id'])
        paid=db.session.execute(update(Wallet).where(
            Wallet.user_id==user.id,Wallet.balance_paise>=total
        ).values(balance_paise=Wallet.balance_paise-total)).rowcount
        if paid!=1:
            raise ApiError(402,'insufficient_funds','The wallet no longer covers this cart.',retryable=True)
        if delegation is not None:
            db.session.execute(update(Delegation).where(Delegation.id==delegation.id).values(
                spent_paise=Delegation.spent_paise+total))
        today=date.today()
        for line in lines:
            product=db.session.get(Product,line['product_id'])
            order=Order(user=user,order_date=today,name=product.name,category=product.category.name,
                        supplier=product.supplier,quantity=line['quantity'],unit=product.unit,
                        price=inr(line['line_total_paise']))
            order.receipt_id=receipt_id
            db.session.add(order)
        db.session.add(WalletTransaction(user_id=user.id,delta_paise=-total,kind='purchase',ref=receipt_id))
        Cart.query.filter_by(user_id=user.id).delete()
        db.session.flush()
        db.session.refresh(wallet)
        payload={'receipt_id':receipt_id,'issued_at':utcnow().isoformat()+'Z','currency':CURRENCY,
                 'user_id':user.id,'agent':delegation.agent_name if delegation else None,
                 'delegation_id':delegation.id if delegation else None,
                 'lines':[{'product_id':l['product_id'],'name':l['name'],'quantity':l['quantity'],'unit':l['unit'],
                           'unit_price_paise':l['unit_price_paise'],'line_total_paise':l['line_total_paise']} for l in lines],
                 'total_paise':total,'wallet_balance_after_paise':wallet.balance_paise}
        signature=sign_receipt(payload)
        record=CheckoutRecord(scope=scope,idempotency_key=idempotency_key,receipt_id=receipt_id,user_id=user.id,
                              receipt=json.dumps({'receipt':payload,'signature':signature}))
        db.session.add(record)
        audit(user.id,'checkout','ok',delegation,total,{'receipt_id':receipt_id,'approved_by_user':skip_cap},
              actor='user' if skip_cap else None)
        db.session.commit()
    except ApiError:
        db.session.rollback()
        raise
    except IntegrityError:
        # Two requests with the same idempotency key raced; the other one won.
        db.session.rollback()
        record=_existing(scope,idempotency_key)
        if record is None:
            raise
        return _record_response(record,replayed=True)
    return _record_response(record,replayed=False)

# ---------- approvals ----------

def approval_view(approval):
    return {'id':approval.id,'status':approval.status,'agent':approval.delegation.agent_name,
            'delegation_id':approval.delegation_id,'amount_inr':inr(approval.amount_paise),'reason':approval.reason,
            'items':json.loads(approval.cart_summary),'created_at':approval.created_at.isoformat()+'Z',
            'decided_at':approval.decided_at.isoformat()+'Z' if approval.decided_at else None,
            'receipt_id':approval.receipt_id}

def decide_approval(user,approval_id,approve):
    approval=db.session.get(Approval,approval_id)
    if approval is None or approval.user_id!=user.id:
        raise ApiError(404,'approval_not_found','No such approval.')
    if approval.status!='pending':
        raise ApiError(409,'approval_already_decided',f'This approval is already {approval.status}.')
    delegation=approval.delegation
    if not approve:
        approval.status='rejected'
        approval.decided_at=utcnow()
        audit(user.id,'approval.reject','ok',delegation,approval.amount_paise,{'approval_id':approval.id},actor='user')
        db.session.commit()
        return approval
    if delegation.status!='active':
        raise ApiError(409,'delegation_not_active',f'This agent\'s access is {delegation.status}.')
    if cart_fingerprint(cart_lines(user))!=approval.cart_fingerprint:
        approval.status='failed'
        approval.decided_at=utcnow()
        audit(user.id,'approval.approve','error',delegation,approval.amount_paise,{'approval_id':approval.id,'why':'cart_changed'},actor='user')
        db.session.commit()
        raise ApiError(409,'cart_changed','The cart changed after the agent asked. Approve nothing; ask the agent to check out again.')
    key=approval.idempotency_key or f'approval:{approval.id}'
    try:
        status,body=checkout(user,delegation=delegation,idempotency_key=key,skip_cap=True)
    except ApiError:
        approval.status='failed'
        approval.decided_at=utcnow()
        db.session.commit()
        raise
    approval=db.session.get(Approval,approval_id)
    approval.status='approved'
    approval.decided_at=utcnow()
    approval.receipt_id=body['receipt']['receipt_id']
    audit(user.id,'approval.approve','ok',delegation,approval.amount_paise,{'approval_id':approval.id,'receipt_id':approval.receipt_id},actor='user')
    db.session.commit()
    return approval

# ---------- delegations ----------

def new_token():
    return 'gb_'+token_urlsafe(32)

def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()

def delegation_view(delegation):
    return {'id':delegation.id,'agent_name':delegation.agent_name,'scopes':delegation.scope_list,
            'status':delegation.status,'created_at':delegation.created_at.isoformat()+'Z',
            'expires_at':delegation.expires_at.isoformat()+'Z',
            'revoked_at':delegation.revoked_at.isoformat()+'Z' if delegation.revoked_at else None,
            'last_used_at':delegation.last_used_at.isoformat()+'Z' if delegation.last_used_at else None,
            'token_prefix':delegation.token_prefix,**_limits(delegation)}

def validate_scopes(scopes):
    if not isinstance(scopes,list) or not scopes:
        raise ApiError(400,'invalid_scopes','scopes must be a non-empty list.',allowed=sorted(SCOPES))
    unknown=[s for s in scopes if s not in SCOPES]
    if unknown:
        raise ApiError(400,'invalid_scopes',f'Unknown scopes: {", ".join(unknown)}.',allowed=sorted(SCOPES))
    return sorted(set(scopes))
