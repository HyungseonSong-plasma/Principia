"""Three-valued applicability, generalized from Trends Adaptive v0.9."""
from .identity import require

def match(rule, context, *, field_order="sorted"):
    require(isinstance(context, dict) and isinstance(rule.get("requires"), dict), "scope contract required")
    missing, conflicts = [], []
    require(field_order in ("sorted","declared"), "invalid field order")
    entries = rule["requires"].items()
    for field, allowed in (entries if field_order=="declared" else sorted(entries)):
        require(isinstance(field, str) and field and isinstance(allowed, (list, tuple)) and allowed, "invalid scope criteria")
        require(all(type(x) in (str, bool, int, float) for x in allowed), "scalar scope required")
        v = context.get(field)
        if v is None:
            missing.append(field)
        elif not any(type(v) is type(a) and v == a for a in allowed):
            conflicts.append(field)
    if conflicts:
        return "NO_MATCH", conflicts
    if missing:
        return "UNKNOWN", missing
    return "MATCH", []
