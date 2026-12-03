from os import path, environ

# The backend-server folder, independent of the directory the process is started from.
root_path=path.dirname(path.dirname(path.abspath(__file__)))
temp_folder=path.join(root_path,'temp')

# Sandbox mode runs with no Redis, Celery worker or mail server: an in-process cache,
# tasks run inline, and mail is not sent. Set GB_SANDBOX=0 for the full stack.
SANDBOX=environ.get('GB_SANDBOX','1')=='1'

def _secret(name,sandbox_default):
    value=environ.get(name)
    if value:
        return value
    if SANDBOX:
        return sandbox_default
    raise RuntimeError(f'{name} must be set when GB_SANDBOX=0')

class Config(object):
    SANDBOX=SANDBOX
    TEMPLATES_AUTO_RELOAD=True
    MAIL_SERVER='localhost'
    MAIL_PORT=1025
    MAIL_USERNAME='no-reply@greenbasket.local'
    MAIL_PASSWORD=environ.get('GB_MAIL_PASSWORD','')
    MAIL_DEFAULT_SENDER='no-reply@greenbasket.local'
    MAIL_SUPPRESS_SEND=SANDBOX
    MAIL_MAX_EMAILS=None
    MAIL_ASCII_ATTACHMENTS=False
    SESSION_COOKIE_ENABLED= False
    CACHE_TYPE='SimpleCache' if SANDBOX else 'RedisCache'
    CACHE_DEFAULT_TIMEOUT=300
    CACHE_REDIS_HOST='localhost'
    CACHE_REDIS_PORT=6379
    CACHE_REDIS_DB='3'
    SECRET_KEY=_secret('GB_SECRET_KEY','sandbox-only-secret-key')
    SECURITY_PASSWORD_SALT=_secret('GB_PASSWORD_SALT','sandbox-only-password-salt')
    SECURITY_PASSWORD_HASH="bcrypt"
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    SECURITY_TOKEN_AUTHENTICATION_HEADER="Authentication-Token"
    SQLALCHEMY_DATABASE_URI=environ.get('GB_DATABASE_URL') or "sqlite:///" + path.join(root_path,'database','greenbasket.sqlite3')
    ADMIN_PASSWORD=_secret('GB_ADMIN_PASSWORD','123')
    # Ed25519 seed (base64url, 32 bytes) that signs receipts and mandates. The public half is served
    # at /.well-known/jwks.json. In sandbox mode, if unset, a key is generated once into temp/.
    SIGNING_KEY=environ.get('GB_SIGNING_KEY') if SANDBOX else _secret('GB_SIGNING_KEY',None)
    # Where the person's web app runs, for approval links an agent hands to the person.
    WEB_URL=environ.get('GB_WEB_URL','http://127.0.0.1:8080').rstrip('/')
    # Celery: in sandbox mode tasks run inline instead of through Redis.
    task_always_eager=SANDBOX
    task_eager_propagates=False
