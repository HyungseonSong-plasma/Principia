"""Evidence-role synthesis without domain-specific roles or automatic promotion."""
from .identity import require
from .evidence import distinct_support
from .scope import match

def synthesize(roles, facts, context, evidence):
    """Join explicit scoped support roles. Preserve counterevidence and open contexts.

    Each fact supplies id, role, polarity, requires, evidence_id and interpretation.
    The role pattern is caller-owned. No pattern or fact is invented here.
    """
    roles = tuple(roles)
    require(2 <= len(roles) <= 32 and len(set(roles)) == len(roles), "distinct roles required")
    known, unknown, conflicts, support = set(), [], [], {r: [] for r in roles}
    for fact in facts:
        require(fact["id"] not in known, "duplicate fact ID")
        known.add(fact["id"])
        require(fact["role"] in roles and fact["polarity"] in ("SUPPORT", "CONTRADICT"), "fact role/polarity")
        require(fact["evidence_id"] in evidence and evidence[fact["evidence_id"]]["status"] == "ANCHOR_VERIFIED", "unverified fact evidence")
        require(isinstance(fact["interpretation"], str) and fact["interpretation"].strip(), "interpretation required")
        status, fields = match(fact, context)
        if status == "UNKNOWN":
            unknown.append({"id": fact["id"], "fields": fields})
        elif status == "MATCH":
            (conflicts if fact["polarity"] == "CONTRADICT" else support[fact["role"]]).append(fact)
    missing = [r for r in roles if not support[r]]
    # A bounded search for pairwise-distinct evidence across every required role.
    choices = []
    visits = 0
    def join(i, selected):
        nonlocal visits
        if i == len(roles):
            choices.append(selected)
            require(len(choices) <= 10000, "synthesis result budget exhausted")
            return
        for f in support[roles[i]]:
            visits += 1
            require(visits <= 100000, "synthesis search budget exhausted")
            if all(distinct_support(evidence[f["evidence_id"]], evidence[g["evidence_id"]]) for g in selected):
                join(i + 1, selected + (f,))
    if not missing:
        join(0, ())
    status = ("CONTESTED" if conflicts else "NEEDS_CONTEXT" if unknown else
              "INSUFFICIENT_EVIDENCE" if not choices else "PROVISIONAL")
    return {"status": status, "missing_roles": missing, "support": support, "counterevidence": conflicts,
            "unknown": unknown, "distinct_support_sets": [[f["id"] for f in c] for c in choices],
            "interpretation": "NOT_VALIDATED", "promotion": "NOT_EXECUTED"}
