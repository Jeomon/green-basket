from datetime import datetime,timezone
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
    'memory:read':'Read your saved preferences (diet, dislikes, usual basket)',
    'memory:write':'Save and change your preferences',
}

def utcnow():
    '''Naive UTC, matching the naive DateTime columns.'''
    return datetime.now(timezone.utc).replace(tzinfo=None)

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
    # Set for delegations made through OAuth (a connector's "Sign in"): the client, the resource the
    # token is for (RFC 8707 audience) and when the current access token expires (refresh renews it).
    oauth_client_id=db.Column(db.String,nullable=True)
    audience=db.Column(db.String,nullable=True)
    access_expires_at=db.Column(db.DateTime,nullable=True)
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
    ref=db.Column(db.String,nullable=True)            # receipt id for a purchase, provider order id for a top-up
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)

class TopUp(db.Model):
    '''A wallet top-up paid through a payment provider. The wallet is credited once, when the
    provider confirms payment, for the amount recorded here (never an amount sent by the browser).'''
    id=db.Column(db.String,primary_key=True,default=lambda: 'top_'+uuid4().hex[:16])
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    provider=db.Column(db.String,nullable=False)      # razorpay
    provider_order_id=db.Column(db.String,nullable=False,unique=True)
    provider_payment_id=db.Column(db.String,nullable=True)
    amount_paise=db.Column(db.Integer,nullable=False)
    status=db.Column(db.String,nullable=False,default='created')   # created, paid
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    paid_at=db.Column(db.DateTime,nullable=True)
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

class Mandate(db.Model):
    '''A signed record of what the person authorised, in the style of AP2 mandates.

    kind "intent": made when the person creates a delegation (who, what scopes, caps, expiry).
    kind "cart": made when the person approves a specific cart that was over the caps.
    A receipt names the mandate that authorised it, so a purchase can be traced to a consent.'''
    id=db.Column(db.String,primary_key=True,default=lambda: 'mdt_'+uuid4().hex[:16])
    kind=db.Column(db.String,nullable=False)          # intent, cart
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    delegation_id=db.Column(db.String,db.ForeignKey(Delegation.id),nullable=False)
    approval_id=db.Column(db.String,nullable=True)
    payload=db.Column(db.Text,nullable=False)         # JSON, exactly what was signed
    signature=db.Column(db.Text,nullable=False)       # JSON
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)

class MemoryEntry(db.Model):
    '''One thing the person (or an agent with memory:write) saved about the person's preferences.'''
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    user_id=db.Column(db.String,db.ForeignKey(User.id),nullable=False)
    key=db.Column(db.String,nullable=False)
    value=db.Column(db.Text,nullable=False)
    written_by=db.Column(db.String,nullable=False)    # 'user' or the agent's name
    delegation_id=db.Column(db.String,nullable=True)
    updated_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    __table_args__=(db.UniqueConstraint('user_id','key',name='uq_memory_user_key'),)

# ---------- OAuth (the store as authorization server for MCP connectors) ----------

class OAuthClient(db.Model):
    '''A client that may ask the person for access: registered (DCR) or identified by the URL of its
    metadata document (CIMD), which is fetched and cached.'''
    client_id=db.Column(db.String,primary_key=True)
    kind=db.Column(db.String,nullable=False)          # dcr, cimd
    client_name=db.Column(db.String,nullable=False)
    redirect_uris=db.Column(db.Text,nullable=False)   # JSON list
    secret_hash=db.Column(db.String,nullable=True)    # confidential DCR clients only
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    fetched_at=db.Column(db.DateTime,nullable=True)

class OAuthRequest(db.Model):
    '''One authorization request, from /oauth/authorize until its code is exchanged.'''
    id=db.Column(db.String,primary_key=True,default=lambda: 'areq_'+uuid4().hex)
    client_id=db.Column(db.String,nullable=False)
    redirect_uri=db.Column(db.String,nullable=False)
    state=db.Column(db.String,nullable=True)
    code_challenge=db.Column(db.String,nullable=False)
    scope=db.Column(db.String,nullable=True)
    resource=db.Column(db.String,nullable=False)
    status=db.Column(db.String,nullable=False,default='pending')   # pending, approved, denied, used
    user_id=db.Column(db.String,nullable=True)
    delegation_id=db.Column(db.String,nullable=True)
    code_hash=db.Column(db.String,nullable=True,unique=True)
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
    code_expires_at=db.Column(db.DateTime,nullable=True)

class OAuthGrant(db.Model):
    '''The refresh token of a delegation made through OAuth. Rotated on every use.'''
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    delegation_id=db.Column(db.String,db.ForeignKey(Delegation.id),nullable=False,unique=True)
    client_id=db.Column(db.String,nullable=False)
    refresh_hash=db.Column(db.String,nullable=False,unique=True)
    created_at=db.Column(db.DateTime,nullable=False,default=utcnow)
