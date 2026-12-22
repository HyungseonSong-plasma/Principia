"""Finite positive forward chaining and proof-producing audit.

Extracted and generalized from FrontReviewer reasoning.py. The caller owns
the domain rules. Missing observations are not affirmative contradictions.
"""
from dataclasses import dataclass, asdict
from .contracts import triple, Triple
from .identity import require, digest

@dataclass(frozen=True)
class Rule:
    id: str
    premises: tuple[Triple, ...]
    conclusion: Triple
    rationale: str
    def __post_init__(self):
        require(isinstance(self.id, str) and self.id.strip(), "rule ID required")
        require(isinstance(self.rationale, str) and self.rationale.strip(), "rule rationale required")
        require(isinstance(self.premises, (tuple, list)) and bool(self.premises), "nonempty antecedent required")
        premises = tuple(triple(p, pattern=True) for p in self.premises)
        conclusion = triple(self.conclusion, pattern=True)
        bound = {x for p in premises for x in p if x.startswith("?")}
        require(all(not x.startswith("?") or x in bound for x in conclusion), "unbound conclusion variable")
        object.__setattr__(self, "premises", premises)
        object.__setattr__(self, "conclusion", conclusion)

def rule(id, conditions, result, rationale):
    return Rule(id, tuple(("?subject", *p) for p in conditions), ("?subject", *result), rationale)

def _rules(rules, rule_order="sorted"):
    rules = tuple(rules)
    require(all(isinstance(r, Rule) for r in rules), "Rule required")
    require(len({r.id for r in rules}) == len(rules), "duplicate rule ID")
    require(rule_order in ("sorted", "declared"), "invalid rule order")
    return rules if rule_order=="declared" else tuple(sorted(rules, key=lambda r: r.id))

def rule_roster_digest(rules, *, rule_order="sorted"):
    """Bind the exact precedence when the adapter selects declared ordering."""
    return digest([asdict(r) for r in _rules(rules,rule_order)])

def _match(pattern, fact, env):
    env = dict(env)
    for p, f in zip(pattern, fact):
        if p.startswith("?"):
            if p in env and env[p] != f:
                return None
            env[p] = f
        elif p != f:
            return None
    return env

def infer(facts, rules, *, max_facts=10000, max_matches=1000000, rule_order="sorted"):
    """Finite closure with deterministic first proof and explicit resource bounds."""
    require(type(max_facts) is int and max_facts > 0 and type(max_matches) is int and max_matches > 0, "invalid limits")
    known = {triple(f) for f in facts}
    require(not any(p.startswith("requires:") for _, p, _ in known), "requirements must be derived")
    require(len(known) <= max_facts, "fact budget exhausted")
    rules = _rules(rules, rule_order)
    proofs, examined = {}, 0
    while True:
        additions = {}
        snapshot = sorted(known)
        for r in rules:
            matches = [({}, ())]
            for pattern in r.premises:
                next_matches = []
                for env, used in matches:
                    for fact in snapshot:
                        examined += 1
                        require(examined <= max_matches, "match budget exhausted")
                        bound = _match(pattern, fact, env)
                        if bound is not None:
                            next_matches.append((bound, used + (fact,)))
                matches = next_matches
                if not matches:
                    break
            for env, used in matches:
                conclusion = tuple(env.get(x, x) if x.startswith("?") else x for x in r.conclusion)
                if conclusion not in known and conclusion not in additions:
                    additions[conclusion] = {"rule": r.id, "rationale": r.rationale, "premises": used}
                    require(len(known) + len(additions) <= max_facts, "fact budget exhausted")
        if not additions:
            break
        known.update(additions)
        proofs.update(additions)
    return known, proofs

def audit(facts, observations, rules, **limits):
    known, proofs = infer(facts, rules, **limits)
    seen = {triple(o) for o in observations}
    def trace(fact):
        proof = proofs.get(fact)
        if not proof:
            return {"fact": fact, "source": "declared_fact"}
        return {"fact": fact, "rule": proof["rule"], "rationale": proof["rationale"],
                "premises": [trace(p) for p in proof["premises"]]}
    requirements = []
    for subject, pred, expected in sorted(known):
        if not pred.startswith("requires:"):
            continue
        prop = pred.removeprefix("requires:")
        actual = sorted(v for s, p, v in seen if s == subject and p == prop)
        alternatives = {v for s, p, v in known if s == subject and p == pred}
        status = ("requirement_conflict" if len(alternatives) > 1 else
                  "unobserved" if not actual else "observation_conflict" if len(actual) > 1 else
                  "pass" if actual == [expected] else "mismatch")
        requirements.append({"subject": subject, "property": prop, "expected": expected,
                             "observed": actual, "status": status, "proof": trace((subject, pred, expected))})
    return {"principles": [trace(f) for f in sorted(known) if f[1] == "principle" and f in proofs],
            "requirements": requirements, "findings": [r for r in requirements if r["status"] != "pass"]}

def compose_rules(rules, *, rule_order="sorted"):
    """Conservative exact composition for a shared subject variable; candidates never activate."""
    rules = _rules(rules, rule_order)
    seen = {(frozenset(r.premises), r.conclusion) for r in rules}
    candidates = []
    for a in rules:
        for b in rules:
            if a.id == b.id or a.conclusion not in b.premises:
                continue
            premises = tuple(dict.fromkeys(a.premises + tuple(p for p in b.premises if p != a.conclusion)))
            signature = (frozenset(premises), b.conclusion)
            variables = {x for p in premises + (b.conclusion,) for x in p if x.startswith("?")}
            if signature in seen or b.conclusion in premises or variables - {"?subject"}:
                continue
            seen.add(signature)
            candidates.append({"id": f"{a.id}+{b.id}", "premises": premises, "conclusion": b.conclusion,
                               "derived_from": [a.id, b.id], "status": "candidate",
                               "rationale": [a.rationale, b.rationale]})
    return candidates
