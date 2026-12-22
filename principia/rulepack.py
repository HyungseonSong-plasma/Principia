"""Versioned, scoped principle/rule roster; explicitly selected by the caller."""
from dataclasses import asdict
from .identity import require, digest
from .scope import match
from .reasoning import Rule

RULEPACK_SCHEMA = "principia.rule-pack/0.2"

def prepare_rules(pack, context):
    require(isinstance(pack,dict) and set(pack)=={"schema","id","version","rules"}, "invalid rule pack")
    require(pack["schema"]==RULEPACK_SCHEMA, "unsupported rule pack schema")
    require(all(isinstance(pack[k],str) and pack[k].strip() for k in ("id","version")), "rule pack identity")
    require(isinstance(pack["rules"],list) and len(pack["rules"])<=1024, "invalid rule roster")
    active, decisions, seen = [], [], set()
    for row in pack["rules"]:
        require(isinstance(row,dict) and set(row)=={"id","premises","conclusion","rationale","state","requires","basis"}, "invalid rule record")
        rule = Rule(row["id"],row["premises"],row["conclusion"],row["rationale"])
        require(rule.id not in seen, "duplicate rule ID")
        seen.add(rule.id)
        require(row["state"] in ("active","candidate","retired"), "invalid rule state")
        require(isinstance(row["basis"],list) and row["basis"] and all(isinstance(v,str) and v.strip() for v in row["basis"]), "rule basis required")
        result, fields = match(row,context)
        if row["state"]=="active" and result=="MATCH":
            active.append(rule)
        decisions.append({"id":rule.id,"state":row["state"],"scope":result,"fields":fields,
                          "selected":row["state"]=="active" and result=="MATCH",
                          "basis":row["basis"],"basis_status":"DECLARED_NOT_VALIDATED"})
    active.sort(key=lambda r:r.id)
    return tuple(active), {"schema":"principia.rule-selection/0.2","pack_sha256":digest(pack),
                           "context_sha256":digest(context),"active_sha256":digest([asdict(r) for r in active]),
                           "decisions":sorted(decisions,key=lambda d:d["id"])}

def evaluate_scoped_packet(packet, pack, context, root, **limits):
    """Refuse silently skipped active rules whose applicability is unknown."""
    from .packet import evaluate_packet, packet_digest
    rules, selection = prepare_rules(pack,context)
    unknown = [d["id"] for d in selection["decisions"] if d["state"]=="active" and d["scope"]=="UNKNOWN"]
    if unknown:
        return {"schema":"principia.packet-report/0.2","packet_sha256":packet_digest(packet),
                "status":"NEEDS_SCOPE_CONTEXT","unknown_rules":unknown,"rule_selection":selection,
                "requirements":[],"semantic_validity":"NOT_EVALUATED"}
    return {**evaluate_packet(packet,rules,root,**limits),"rule_selection":selection}
