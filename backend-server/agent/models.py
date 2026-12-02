from datetime import datetime
from uuid import uuid4
from application import db
from user.models import User

# Money is stored as integer paise (1 rupee = 100 paise) so totals never drift.

SCOPES={
    'catalog:read':'Search and read products',
    'cart:read':'View the cart',
    'cart:write':'Add to and remove from the cart',
    'order:place':'Check out the cart and pay from the wallet',
    'order:read':'Read past orders and receipts',
}

def utcnow():
    return datetime.utcnow()

class Delegation(db.Model):
    '''A person lets one agent act for them, with limits. The agent holds a token; only its hash is stored.'''
    id=db.Column(db.String,primary_key=True,default=lambda: str(uuid4()))
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    agent_name=db.Column(db.String,nullable=False)
    scopes=db.Column(db.String,nullable=False)
    per_order_cap_paise=db.Column(db.Integer,nullable=False)
    total_cap_paise=db.Column(db.Integer,nullable=False)
    spent_paise=db.Column(db.Integer,nullable=False,default=0)
    token_hash=db.Column(db.String,nullable=False,unique=True)
    token_prefix=db.Column(db.String,nullable=False)
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    expires_at=db.Column(db.DateTime,nullable=False)
    revoked_at=db.Column(db.DateTime,nullable=True)
    last_used_at=db.Column(db.DateTime,nullable=True)
    user=db.relationship(User,backref='delegations',lazy=True)

    @property
    def scope_list(self):
        return [s for s in self.scopes.split(' ') if s]

    @property
    def status(self):
        if self.revoked_at is not None:
            return 'revoked'
        if self.expires_at<=utcnow():
            return 'expired'
        return 'active'

class Approval(db.Model):
    '''A purchase an agent could not make on its own, waiting for the person to decide.'''
    id=db.Column(db.String,primary_key=True,default=lambda: str(uuid4()))
    delegation_id=db.Column(db.String,db.ForeignKey(Delegation.id),nullable=False)
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    status=db.Column(db.String,nullable=False,default='pending')  # pending, approved, rejected, failed
    amount_paise=db.Column(db.Integer,nullable=False)
    cart_fingerprint=db.Column(db.String,nullable=False)
    cart_summary=db.Column(db.Text,nullable=False)   # JSON list of the lines, shown to the person
    reason=db.Column(db.String,nullable=False)
    idempotency_key=db.Column(db.String,nullable=True)
    receipt_id=db.Column(db.String,nullable=True)
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    decided_at=db.Column(db.DateTime,nullable=True)
    delegation=db.relationship(Delegation,backref='approvals',lazy=True)

class AuditLog(db.Model):
    '''Append-only record of what a person or an agent did.'''
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    ts=db.Column(db.DateTime,nullable=False,default=utcnow)
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    delegation_id=db.Column(db.String,nullable=True)
    actor=db.Column(db.String,nullable=False)         # 'agent' or 'user'
    agent_name=db.Column(db.String,nullable=True)
    action=db.Column(db.String,nullable=False)
    outcome=db.Column(db.String,nullable=False)       # ok, denied, error, approval_required
    amount_paise=db.Column(db.Integer,nullable=True)
    detail=db.Column(db.Text,nullable=True)           # JSON

class Wallet(db.Model):
    user_id=db.Column(db.String,db.ForeignKey(User.id),primary_key=True)
    balance_paise=db.Column(db.Integer,nullable=False,default=0)

class WalletTransaction(db.Model):
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    delta_paise=db.Column(db.Integer,nullable=False)
    kind=db.Column(db.String,nullable=False)          # topup, purchase
    ref=db.Column(db.String,nullable=True)            # receipt id for a purchase
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)

class CheckoutRecord(db.Model):
    '''One finished checkout. Keyed by an idempotency key so a retry returns the same receipt.'''
    id=db.Column(db.String,primary_key=True,default=lambda: str(uuid4()))
    scope=db.Column(db.String,nullable=False)         # delegation id, or 'user' for the person's own checkout
    idempotency_key=db.Column(db.String,nullable=True)
    receipt_id=db.Column(db.String,nullable=False,unique=True)
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    receipt=db.Column(db.Text,nullable=False)         # JSON, signed
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    __table_args__=(db.UniqueConstraint('scope','idempotency_key',name='uq_checkout_scope_key'),)
