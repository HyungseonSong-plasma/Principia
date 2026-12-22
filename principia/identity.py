"""Shared JSON identity; extracted from CEL CCI contracts.py."""
import hashlib,json

class ContractError(ValueError): pass

def require(ok,msg):
    if not ok: raise ContractError(msg)

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()
