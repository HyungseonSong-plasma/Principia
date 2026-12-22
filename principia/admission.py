"""Regression and counterexample checks for authored candidate rules."""
from .reasoning import infer
from .identity import require
from .contracts import triple

def assess_candidate(active, candidate, cases):
    """Check expected entailments and preserved baseline on declared fixtures.

    A technical receipt never mutates the active roster or certifies semantic truth.
    """
    active, cases = tuple(active), tuple(cases)
    require(len({c["id"] for c in cases}) == len(cases), "duplicate case ID")
    require(all(c["kind"] in ("positive", "negative", "regression") for c in cases), "unknown case kind")
    require({c["kind"] for c in cases} == {"positive", "negative", "regression"}, "positive, negative and regression cases required")
    outcomes = []
    for c in cases:
        facts = tuple(triple(f) for f in c["facts"])
        expected = {triple(f) for f in c.get("expected", ())}
        forbidden = {triple(f) for f in c.get("forbidden", ())}
        require(not expected & forbidden, "contradictory fixture")
        before, _ = infer(facts, active)
        after, _ = infer(facts, active + (candidate,))
        ok = expected <= after and not (forbidden & after)
        if c["kind"] == "positive":
            require(bool(expected), "positive fixture must specify expected entailments")
        if c["kind"] == "negative":
            require(bool(forbidden), "negative fixture must specify forbidden entailments")
        if c["kind"] == "regression":
            ok = ok and after == before
        outcomes.append({"id": c["id"], "kind": c["kind"], "pass": ok,
                         "missing": sorted(expected - after), "forbidden": sorted(forbidden & after),
                         "new_facts": sorted(after - before)})
    return {"status": "TECHNICALLY_CHECKED" if all(c["pass"] for c in outcomes) else "REJECTED",
            "cases": outcomes, "activation": "NOT_EXECUTED", "semantic_validity": "NOT_EVALUATED"}
