"""Common pinned reads and strict JSON.
Extracted from Trends Adaptive v0.9; no extraction or execution.
"""
import json
import re
from pathlib import Path, PurePosixPath
from .identity import canonical, require, sha_bytes, ContractError

def _no_duplicates(pairs):
    d={}
    for k,v in pairs:
        require(k not in d, "duplicate JSON key: "+k)
        d[k]=v
    return d

def _reject_constant(x):
    raise ContractError("invalid JSON constant: "+x)

def loads(data):
    obj=json.loads(data,object_pairs_hook=_no_duplicates,parse_constant=_reject_constant)
    canonical(obj) # Reject float overflow to infinity as well.
    return obj

def pinned_bytes(path, expected):
    require(isinstance(expected,str) and bool(re.fullmatch("[0-9a-f]{64}",expected)), "invalid SHA-256 pin")
    data=Path(path).read_bytes()
    require(sha_bytes(data)==expected, "file SHA-256 mismatch: "+Path(path).name)
    return data

def read(path):
    return loads(Path(path).read_bytes())

def write(path, obj):
    # IBR canonical output idea; CEL canonical encoding (strict, shared).
    Path(path).write_text(canonical(obj)+"\n",encoding="utf-8")

def safe_member(n):
    p=PurePosixPath(n)
    return bool(n) and not p.is_absolute() and ".." not in p.parts and "\\" not in n and ":" not in n and str(p)==n

