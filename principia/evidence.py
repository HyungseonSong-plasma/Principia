"""Verify local source pins and exact JSON anchors; never certify interpretations."""
from dataclasses import dataclass
from pathlib import Path
from .identity import require, digest
from .provenance import pinned_bytes, loads, safe_member

@dataclass(frozen=True)
class EvidenceRef:
    id: str
    path: str
    source_sha256: str
    pointer: tuple[str | int, ...]
    value_sha256: str
    lineage: str
    limit: str

def pointer(obj, path):
    require(isinstance(path, (tuple, list)), "invalid pointer")
    for part in path:
        if isinstance(obj, list):
            require(type(part) is int and 0 <= part < len(obj), "invalid array pointer")
        else:
            require(isinstance(obj, dict) and isinstance(part, str) and part in obj, "invalid object pointer")
        obj = obj[part]
    return obj

def verify(ref, root):
    require(isinstance(ref, EvidenceRef), "evidence reference required")
    require(all(isinstance(v, str) and v.strip() for v in (ref.id, ref.path, ref.lineage, ref.limit)), "evidence metadata required")
    require(safe_member(ref.path), "unsafe source path")
    root = Path(root).resolve()
    path = (root / ref.path).resolve()
    require(path.is_relative_to(root) and path.is_file(), "source missing or out of scope")
    value = pointer(loads(pinned_bytes(path, ref.source_sha256)), ref.pointer)
    require(digest(value) == ref.value_sha256, "anchor digest mismatch")
    return {"id": ref.id, "source_sha256": ref.source_sha256, "value_sha256": ref.value_sha256,
            "pointer": list(ref.pointer), "lineage": ref.lineage, "limit": ref.limit,
            "value": value, "status": "ANCHOR_VERIFIED", "interpretation": "NOT_VALIDATED"}

def verify_all(refs, root):
    result = {}
    for ref in refs:
        require(ref.id not in result, "duplicate evidence ID")
        result[ref.id] = verify(ref, root)
    return result

def distinct_support(a, b):
    """Different *declared* lineage, source bytes and anchor values, not proof of independent corroboration."""
    require(a["status"] == b["status"] == "ANCHOR_VERIFIED", "verified anchors required")
    return all(a[k] != b[k] for k in ("lineage", "source_sha256", "value_sha256"))
