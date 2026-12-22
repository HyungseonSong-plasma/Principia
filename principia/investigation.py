"""End-to-end guarded review transfer; no patch application or rule activation."""
from .discovery import discover
from .hypothesis import propose_review, validate_hypothesis, preview_findings

ROLES=("normative","applicability","measurement")

def investigate_review(review,initial,catalog,references,root,context,cases,*,active_rules=(),
                       target_facts=(),target_observations=(),max_rounds=4,max_facts_per_round=32):
    """Run search -> proposal -> technical checks -> new-finding preview.

    The adapter explicitly maps evidence to three causal roles: expectation,
    conditions of application, independent observed violation. A provisional
    role join is necessary, not sufficient. All cited review anchors must be
    in the appropriate collected role, and a distinct support set must actually
    include the cited normative/measurement sources and a cited condition.
    """
    references,active_rules=tuple(references),tuple(active_rules)
    expected={"normative":{review["normative_evidence_id"]},
              "applicability":set(review["fact_evidence_ids"]),
              "measurement":{review["observation_evidence_id"]}}
    search=discover(ROLES,initial,catalog,references,root,context,max_rounds=max_rounds,
                    max_facts_per_round=max_facts_per_round,required=expected)
    result={"schema":"principia.review-investigation/0.3","discovery":search,"proposal":None,
            "validation":None,"preview":None,"activation":"NOT_EXECUTED","semantic_validity":"NOT_EVALUATED"}
    if search["status"]!="PROVISIONAL":
        return {**result,"status":"EVIDENCE_REMEDIATION_REQUIRED"}
    support=search["report"]["support"]
    gaps={role:sorted(ids-{f["evidence_id"] for f in support[role]}) for role,ids in expected.items()}
    if any(gaps.values()):
        return {**result,"status":"REVIEW_BASIS_NOT_COLLECTED","missing_review_evidence":gaps}
    mapped={f["id"]:f for rows in support.values() for f in rows}
    relevant=any(all(mapped[fid]["evidence_id"] in expected[mapped[fid]["role"]] for fid in ids)
                 for ids in search["report"]["distinct_support_sets"])
    if not relevant:
        return {**result,"status":"REVIEW_BASIS_NOT_DISTINCT"}
    proposal=propose_review(review,references,root)
    result["proposal"]=proposal
    validation=validate_hypothesis(proposal,active_rules,cases)
    result["validation"]=validation
    if validation["status"]!="TECHNICALLY_CHECKED":
        return {**result,"status":"CANDIDATE_REJECTED"}
    result["preview"]=preview_findings(proposal,target_facts,target_observations,context,active_rules)
    return {**result,"status":"CANDIDATE_PREVIEW_READY" if result["preview"]["status"]=="CANDIDATE_PREVIEW" else result["preview"]["status"]}
