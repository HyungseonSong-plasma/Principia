"""Versioned semantic packet for evidence-bounded, domain-neutral evaluation.

Text clauses account for the original request; mapping is explicit and still
unvalidated. Facts and observations are distinct records. Explicit constraints
are checked as declarations, never injected into forward-chaining facts.
"""
from dataclasses import asdict
from .contracts import triple
from .evidence import EvidenceRef, verify_all
from .identity import ContractError, canonical, digest, require
from .reasoning import audit, Rule
from .provenance import loads

SCHEMA = "principia.semantic-packet/0.2"
KINDS = {"goal", "constraint", "preference", "context", "unknown"}

def _fields(obj, expected, name):
    require(isinstance(obj, dict) and set(obj) == set(expected), f"invalid {name} fields")

def _string(value, label):
    require(isinstance(value, str) and bool(value.strip()), f"invalid {label}")

def _rows(items, name, max_len=1024):
    require(isinstance(items, list) and len(items) <= max_len, f"invalid {name} roster")
    result = {}
    for row in items:
        require(isinstance(row, dict), f"invalid {name} row")
        _string(row.get("id"), f"{name} ID")
        require(row["id"] not in result, f"duplicate {name} ID")
        result[row["id"]] = row
    return result

def _ids(values, allowed, name, *, nonempty=False):
    require(isinstance(values, list) and (not nonempty or bool(values)), f"invalid {name}")
    require(all(isinstance(v, str) and v in allowed for v in values), f"unknown {name}")
    require(len(set(values)) == len(values), f"duplicate {name}")

def validate_packet(packet):
    """Reject structurally invalid or silently incomplete request mappings.

    UNKNOWN clauses are valid inputs, but the execution gate refuses to audit
    unresolved requests. Complete coverage does not prove semantic correctness.
    """
    _fields(packet, {"schema","task","clauses","facts","observations","requirements","evidence"}, "packet")
    require(packet["schema"] == SCHEMA, "unsupported packet schema")
    task = packet["task"]
    _fields(task, {"id","request"}, "task")
    _string(task["id"], "task ID")
    _string(task["request"], "original request")
    require(len(task["request"]) <= 32768, "request budget exhausted")
    clauses = _rows(packet["clauses"], "clause", 512)
    facts = _rows(packet["facts"], "fact")
    observations = _rows(packet["observations"], "observation")
    requirements = _rows(packet["requirements"], "requirement")
    evidence = _rows(packet["evidence"], "evidence")
    require(not set(facts) & set(observations), "fact/observation ID collision")
    require(bool(clauses), "request clauses required")
    for e in evidence.values():
        _fields(e, {"id","path","source_sha256","pointer","value_sha256","lineage","limit"}, "evidence")
        for k in ("path","source_sha256","value_sha256","lineage","limit"):
            _string(e[k], f"evidence {k}")
        require(isinstance(e["pointer"], list) and all(type(x) in (int,str) for x in e["pointer"]), "invalid pointer")
    for name, rows in (("fact", facts), ("observation", observations)):
        for row in rows.values():
            _fields(row, {"id","triple","evidence_ids","interpretation"}, name)
            triple(row["triple"])
            _ids(row["evidence_ids"], evidence, "evidence ID", nonempty=True)
            _string(row["interpretation"], "interpretation")
            require(not row["triple"][1].startswith("requires:"), "requirement predicate not permitted in input assertions")
    for row in requirements.values():
        _fields(row, {"id","triple","strength","clause_ids","interpretation"}, "requirement")
        triple(row["triple"])
        require(not row["triple"][1].startswith("requires:"), "use observed property name")
        require(not row["id"].startswith("derived:"), "reserved requirement ID prefix")
        require(row["strength"] in ("hard","preference"), "invalid requirement strength")
        _ids(row["clause_ids"], clauses, "clause ID", nonempty=True)
        _string(row["interpretation"], "requirement interpretation")
    covered = set()
    for cid, clause in clauses.items():
        _fields(clause, {"id","kind","span","text","intent","fact_ids","requirement_ids"}, "clause")
        require(clause["kind"] in KINDS, "invalid clause kind")
        span = clause["span"]
        require(isinstance(span, list) and len(span) == 2 and all(type(x) is int for x in span), "invalid clause span")
        a,b = span
        require(0 <= a < b <= len(task["request"]), "clause span out of range")
        require(task["request"][a:b] == clause["text"] and clause["text"].strip(), "clause text differs from original request")
        area = set(range(a,b))
        require(not covered & area, "overlapping request clauses")
        covered |= area
        _string(clause["intent"], "clause interpretation")
        _ids(clause["fact_ids"], facts, "mapped fact")
        _ids(clause["requirement_ids"], requirements, "mapped requirement")
        kind = clause["kind"]
        if kind == "unknown":
            require(not clause["fact_ids"] and not clause["requirement_ids"], "unknown clause cannot be silently mapped")
        elif kind in ("constraint","preference"):
            require(bool(clause["requirement_ids"]), "constraint/preference missing requirement mapping")
        elif kind == "context":
            require(bool(clause["fact_ids"]), "context missing fact mapping")
        elif kind == "goal":
            require(bool(clause["requirement_ids"]), "goal missing acceptance mapping")
        for rid in clause["requirement_ids"]:
            row = requirements[rid]
            require(cid in row["clause_ids"], "asymmetric clause/requirement mapping")
            require(kind in ("goal","constraint","preference"), "invalid requirement origin")
            require(row["strength"] == ("preference" if kind == "preference" else "hard"), "clause strength mismatch")
    require(all(c.isspace() or i in covered for i,c in enumerate(task["request"])), "unmapped original request text")
    require(any(c["kind"] in ("goal","unknown") for c in clauses.values()), "missing goal or unresolved intent")
    for rid,row in requirements.items():
        require(all(rid in clauses[cid]["requirement_ids"] for cid in row["clause_ids"]), "asymmetric requirement/clause mapping")
    return packet

def read_packet(data):
    return validate_packet(loads(data))

def packet_digest(packet):
    return digest(validate_packet(packet))

def write_packet(packet):
    return canonical(validate_packet(packet)) + "\n"

def evaluate_packet(packet, rules, root, **limits):
    """Check explicit mapped requirements plus rule-derived obligations.

    The external caller selects the active rule roster, not the packet. No
    semantic identity/authorship/independence is certified by verified source
    bytes. A known-open clause prevents audit rather than weakening intent.
    """
    validate_packet(packet)
    packet_id = packet_digest(packet)
    unresolved = [c["id"] for c in packet["clauses"] if c["kind"] == "unknown"]
    if unresolved:
        return {"schema":"principia.packet-report/0.2","packet_sha256":packet_id,
                "status":"NEEDS_STRUCTURING","unresolved":unresolved,
                "requirements":[],"semantic_validity":"NOT_EVALUATED"}
    refs = [EvidenceRef(e["id"],e["path"],e["source_sha256"],tuple(e["pointer"]),e["value_sha256"],e["lineage"],e["limit"])
            for e in packet["evidence"]]
    verified = verify_all(refs, root)
    # Do not allow the exact same bytes to serve both as a declared fact and
    # an independent measurement. Distinct files alone do not prove independence.
    fact_sources = {verified[e]["source_sha256"] for f in packet["facts"] for e in f["evidence_ids"]}
    observation_sources = {verified[e]["source_sha256"] for f in packet["observations"] for e in f["evidence_ids"]}
    require(not fact_sources & observation_sources, "declared fact and observation reuse the same source bytes")
    facts = [triple(f["triple"]) for f in packet["facts"]]
    obs = [triple(f["triple"]) for f in packet["observations"]]
    rules = tuple(rules)
    require(all(isinstance(r, Rule) for r in rules), "active Rule required")
    rules_sha = digest([asdict(r) for r in sorted(rules,key=lambda r:r.id)])
    derived = audit(facts, obs, rules, **limits)
    rows = [{"id":r["id"],"subject":r["triple"][0],"property":r["triple"][1],
             "expected":r["triple"][2],"strength":r["strength"],
             "origin":"EXPLICIT_CLAUSE_MAPPING","clause_ids":list(r["clause_ids"]),
             "interpretation":r["interpretation"]} for r in packet["requirements"]]
    rows += [{**r,"id":"derived:"+digest([r["subject"],r["property"],r["expected"]]),
              "strength":"hard","origin":"RULE_DERIVED"} for r in derived["requirements"]]
    hard = {}
    for row in rows:
        if row["strength"] == "hard":
            hard.setdefault((row["subject"],row["property"]),set()).add(row["expected"])
    for row in rows:
        key = row["subject"],row["property"]
        actual = sorted({v for s,p,v in obs if (s,p)==key})
        observation_ids = [o["id"] for o in packet["observations"] if tuple(o["triple"][:2])==key]
        row["observed"] = actual
        row["observation_ids"] = observation_ids
        row["status"] = ("requirement_conflict" if row["strength"]=="hard" and len(hard.get(key,set()))>1 else
                         "observation_conflict" if len(actual)>1 else
                         "unobserved" if not actual else
                         "pass" if actual==[row["expected"]] else "mismatch")
    findings = [r for r in rows if r["status"]!="pass"]
    blockers = [r for r in findings if r["strength"]=="hard"]
    status = ("NO_ACCEPTANCE_REQUIREMENTS" if not hard else
              "HARD_REQUIREMENTS_UNRESOLVED" if blockers else "DECLARED_HARD_CHECKS_PASS")
    return {"schema":"principia.packet-report/0.2","packet_sha256":packet_id,
            "status":status,"rules_sha256":rules_sha,"requirements":rows,"findings":findings,
            "principles":derived["principles"],"evidence":verified,
            "facts":packet["facts"],"observations":packet["observations"],
            "clauses":packet["clauses"],"semantic_validity":"NOT_EVALUATED"}
