"""Evidence-bound preview for client integration with candidate validation."""
from .identity import require,digest
from .reasoning import Rule, rule_roster_digest
from .scope import match
from .packet import evaluate_packet,packet_digest

def preview_packet(packet,proposal,validation,active_rules,context,root,**limits):
    """Audit a packet with and without an explicitly validated candidate.

    Validation receipt is a reproducibility binding, not authentication or
    approval. All target assertions and observations are independently pinned
    through packet evaluation. Active rule roster is unchanged.
    """
    active_rules=tuple(active_rules)
    require(proposal.get("schema")=="principia.hypothesis/0.3" and proposal.get("state")=="candidate","candidate proposal required")
    require(validation.get("schema")=="principia.hypothesis-validation/0.3" and validation.get("status")=="TECHNICALLY_CHECKED",
            "technical validation required")
    require(validation.get("proposal_sha256")==digest(proposal),"candidate/receipt mismatch")
    require(bool(validation.get("cases")) and all(c.get("pass") is True for c in validation["cases"]),"validation contains failed checks")
    require(validation.get("active_rules_sha256")==rule_roster_digest(active_rules,rule_order=limits.get("rule_order","sorted")),
            "active rule roster differs from validation")
    require(validation.get("inference_options")==dict(limits),"inference policy differs from validation")
    scope,fields=match({"requires":proposal["scope"]},context)
    result={"schema":"principia.verified-preview/0.4","packet_sha256":packet_digest(packet),
            "proposal_sha256":digest(proposal),"validation_sha256":digest(validation),"context_sha256":digest(context),
            "activation":"NOT_EXECUTED","semantic_validity":"NOT_EVALUATED","new_findings":[]}
    if scope!="MATCH":
        return {**result,"status":"NEEDS_SCOPE_CONTEXT" if scope=="UNKNOWN" else "OUT_OF_SCOPE","scope_fields":fields}
    before=evaluate_packet(packet,active_rules,root,**limits)
    if before["status"]=="NEEDS_STRUCTURING":
        return {**result,"status":"NEEDS_STRUCTURING","unresolved":before["unresolved"]}
    after=evaluate_packet(packet,active_rules+(Rule(**proposal["rule"]),),root,**limits)
    def key(row):return (row["subject"],row["property"],row["expected"],row["status"])
    seen={key(r) for r in before["findings"]}
    return {**result,"status":"VERIFIED_CANDIDATE_PREVIEW","baseline":before,"candidate":after,
            "new_findings":[r for r in after["findings"] if key(r) not in seen]}
