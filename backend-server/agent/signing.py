'''Ed25519 signatures for receipts and mandates.

The store signs with a private key and publishes the public key at /.well-known/jwks.json, so an
agent, a bank or an auditor can check a receipt or a mandate without asking the store (and without
a shared secret, which is what the earlier HMAC needed).

A signature is {"alg": "EdDSA", "kid": <key id>, "value": <base64url>} over the canonical JSON of
the payload: keys sorted, no spaces, ASCII only.
'''
import base64
import hashlib
import json
from os import makedirs,path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from application.configuration import Config,temp_folder

JWKS_PATH='/.well-known/jwks.json'

def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()

def unb64url(text):
    return base64.urlsafe_b64decode(text+'='*(-len(text)%4))

def canonical(payload):
    return json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()

def _load_private_key():
    '''GB_SIGNING_KEY is the base64url 32-byte seed. In sandbox mode a key is made once and kept in
    temp/, so receipts stay verifiable across restarts.'''
    seed=Config.SIGNING_KEY
    if seed is None:
        key_file=path.join(temp_folder,'signing-key.b64')
        if not path.exists(key_file):
            makedirs(temp_folder,exist_ok=True)
            with open(key_file,'w') as f:
                f.write(b64url(Ed25519PrivateKey.generate().private_bytes_raw()))
        with open(key_file) as f:
            seed=f.read().strip()
    return Ed25519PrivateKey.from_private_bytes(unb64url(seed))

_private=_load_private_key()
_public_raw=_private.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)

def public_jwk():
    x=b64url(_public_raw)
    # RFC 7638 thumbprint: the required members, sorted, no spaces.
    thumbprint=b64url(hashlib.sha256(json.dumps({'crv':'Ed25519','kty':'OKP','x':x},sort_keys=True,separators=(',',':')).encode()).digest())
    return {'kty':'OKP','crv':'Ed25519','x':x,'kid':thumbprint,'use':'sig','alg':'EdDSA'}

KEY_ID=public_jwk()['kid']

def jwks():
    return {'keys':[public_jwk()]}

def sign(payload):
    return {'alg':'EdDSA','kid':KEY_ID,'value':b64url(_private.sign(canonical(payload))),'key_url':JWKS_PATH}

def verify_with_jwks(payload,signature,jwks_document):
    '''Check a signature using only a published JWKS: what a third party does.'''
    if not isinstance(signature,dict) or signature.get('alg')!='EdDSA':
        return False
    for key in jwks_document.get('keys',[]):
        if key.get('kid')==signature.get('kid') and key.get('crv')=='Ed25519':
            try:
                Ed25519PublicKey.from_public_bytes(unb64url(key['x'])).verify(unb64url(signature['value']),canonical(payload))
                return True
            except (InvalidSignature,ValueError,KeyError,TypeError):
                return False
    return False

def verify(payload,signature):
    return verify_with_jwks(payload,signature,jwks())
