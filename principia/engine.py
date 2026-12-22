"""Evidence-bound task audit entry point. Low-level inference remains available."""
from .contracts import Task, Assertion
from .identity import require
from .evidence import verify_all
from .reasoning import audit

def evaluate(task, assertions, observations, rules, references, root, **limits):
    """Validate references and preserve the distinction between inputs and observations."""
    require(isinstance(task, Task), "structured Task required")
    if task.unresolved:
        return {"task_id": task.id, "status": "NEEDS_STRUCTURING", "unresolved": list(task.unresolved),
                "audit": None}
    evidence = verify_all(references, root)
    assertions, observations = tuple(assertions), tuple(observations)
    for item in assertions + observations:
        require(isinstance(item, Assertion), "Assertion required")
        require(set(item.evidence_ids) <= set(evidence), "unknown evidence reference")
    def trace(items):
        return [{"fact": a.value, "evidence_ids": list(a.evidence_ids),
                 "interpretation": a.interpretation, "interpretation_status": "NOT_VALIDATED"}
                for a in items]
    return {"task_id": task.id, "status": "AUDITED",
            "declared": trace(assertions), "observed": trace(observations),
            "evidence": evidence,
            "audit": audit((a.value for a in assertions), (a.value for a in observations), rules, **limits),
            "semantic_validity": "NOT_EVALUATED"}
