"""Construct scoped, explicitly conditional rule hypotheses.

No statistical fitting, automatic knowledge promotion, or inference from
unlabelled examples. A caller provides the semantic mapping of an explicit
normative review and an independently observed violation.
"""
from dataclasses import asdict
from .contracts import triple
from .identity import require, digest
from .evidence import verify_all, distinct_support
from .reasoning import Rule, infer, audit, rule_roster_digest
from .scope import match

def propose_review(review, references, root):
    """Abstract only the reviewed subject, preserving every specified premise.

    The source observation and normative requirement are separate. Neither
    proves a universal rule; the result is an explicit *candidate* with scope
    and evidence, to be evaluated on independently authored cases.
    """
    require(isinstance(review,dict) and set(review)=={"id","subject","facts","expected","observed","scope",
                 "normative_evidence_id","observation_evidence_id","fact_evidence_ids","rationale"},"review contract")
    for k in ("id","subject","rationale"):
        require(isinstance(review[k],str) and review[k].strip(),"review identity/rationale")
    require(isinstance(review["scope"],dict) and review["scope"],"review scope required")
    match({"requires":review["scope"]},{})
    facts=tuple(triple(x) for x in review["facts"])
    expected,observed=triple(review["expected"]),triple(review["observed"])
    subject=review["subject"]
    require(bool(facts) and len(facts)<=64 and len(set(facts))==len(facts),"nonempty distinct premises required")
    require(all(f[0]==subject and not f[1].startswith("requires:") for f in facts),"same-subject factual premises required")
    require(expected[:2]==observed[:2] and expected[0]==subject and expected[2]!=observed[2],"actual mismatch required")
    require(not expected[1].startswith("requires:"),"expected property must be observable")
    require(not any(f[:2]==expected[:2] for f in facts),"target property must not be a premise")
    require(isinstance(review["fact_evidence_ids"],list) and len(review["fact_evidence_ids"])==len(facts),"one source reference per premise")
    verified=verify_all(references,root)
    ids=[review["normative_evidence_id"],review["observation_evidence_id"],*review["fact_evidence_ids"]]
    require(all(isinstance(i,str) and i in verified for i in ids),"review evidence missing")
    norm,obs=verified[ids[0]],verified[ids[1]]
    require(distinct_support(norm,obs),"normative and observed evidence must be distinct")
    require(all(verified[i]["source_sha256"]!=obs["source_sha256"] for i in review["fact_evidence_ids"]),
            "do not derive premises from the measurement under review")
    premises=tuple(("?subject",p,v) for _,p,v in facts)
    conclusion=("?subject","requires:"+expected[1],expected[2])
    candidate=Rule("review:"+digest({"review":review["id"],"premises":premises,"conclusion":conclusion,
                                      "scope":review["scope"]})[:24],premises,conclusion,review["rationale"])
    return {"schema":"principia.hypothesis/0.3","id":candidate.id,"kind":"REVIEW_SUBJECT_ABSTRACTION",
            "state":"candidate","scope":review["scope"],"rule":asdict(candidate),"review_id":review["id"],
            "origin_subject":subject,"review_sha256":digest(review),
            "basis":[{"id":i,"source_sha256":verified[i]["source_sha256"],"value_sha256":verified[i]["value_sha256"],
                      "lineage":verified[i]["lineage"],"limit":verified[i]["limit"]} for i in sorted(set(ids))],
            "generalization":"SUBJECT_ONLY_CONDITIONS_PRESERVED",
            "semantic_validity":"NOT_EVALUATED","activation":"NOT_EXECUTED"}

def validate_hypothesis(proposal, active_rules, cases, **limits):
    """Test a candidate on explicitly authored transfer, counterexample and regression cases.

    Compare exact *new requirement* roster with independently supplied expectation.
    Validate scope and preserve existing requirements. Fixture success is technical
    evidence only; never an automatic activation or a guarantee of general truth.
    """
    require(proposal["schema"]=="principia.hypothesis/0.3" and proposal["state"]=="candidate","candidate proposal required")
    candidate=Rule(**proposal["rule"])
    active_rules=tuple(active_rules)
    cases=list(cases)
    require(4<=len(cases)<=256 and len({c["id"] for c in cases})==len(cases),"case roster")
    required={"origin","transfer","counterexample","regression"}
    require(required<={c["kind"] for c in cases} and all(c["kind"] in required|{"scope_negative"} for c in cases),"fixture groups missing")
    results=[]
    fingerprints=set()
    for case in cases:
        require(set(case)=={"id","kind","context","facts","expected_new_requirements"},"invalid fixture fields")
        require(isinstance(case["id"],str) and case["id"].strip(),"fixture identity")
        facts=[triple(x) for x in case["facts"]]
        expected={triple(x) for x in case["expected_new_requirements"]}
        require(all(f[1].startswith("requires:") for f in expected),"expected requirement predicate")
        fp=digest({"context":case["context"],"facts":sorted(set(facts))})
        require(fp not in fingerprints,"duplicate fixture input")
        fingerprints.add(fp)
        applicability,fields=match({"requires":proposal["scope"]},case["context"])
        kind=case["kind"]
        if kind in ("origin","transfer","counterexample"):
            require(applicability=="MATCH","origin, transfer and counterexample must be in scope")
        if kind=="scope_negative":
            require(applicability=="NO_MATCH","scope-negative case must be excluded")
        if kind in ("origin","transfer"):
            require(bool(expected),"positive fixture requires novel expected requirement")
            if kind=="origin":
                require(all(f[0]==proposal["origin_subject"] for f in expected),"origin target mismatch")
            else:
                require(all(f[0]!=proposal["origin_subject"] for f in expected),"transfer target must be new")
        else:
            require(not expected,"negative/regression case must expect no new requirements")
        baseline,_=infer(facts,active_rules,**limits)
        after,_=infer(facts,active_rules+(candidate,) if applicability=="MATCH" else active_rules,**limits)
        before_req={f for f in baseline if f[1].startswith("requires:")}
        after_req={f for f in after if f[1].startswith("requires:")}
        added=after_req-before_req
        # Hard requirement conflict on same subject/property is never admitted.
        grouped={}
        for s,p,v in after_req:
            grouped.setdefault((s,p),set()).add(v)
        introduced_conflicts=[(s,p) for (s,p),vs in grouped.items() if len(vs)>1 and
                              len({v for x,y,v in before_req if (x,y)==(s,p)})<=1]
        success=(added==expected and before_req<=after_req and not introduced_conflicts and applicability!="UNKNOWN")
        if kind=="regression":
            success=success and after==baseline
        results.append({"id":case["id"],"kind":kind,"scope":applicability,"scope_fields":fields,"pass":success,
                        "missing":sorted(expected-added),"unexpected":sorted(added-expected),
                        "introduced_conflicts":sorted(introduced_conflicts),"actual_new_requirements":sorted(added)})
    return {"schema":"principia.hypothesis-validation/0.3","proposal_sha256":digest(proposal),
            "active_rules_sha256":rule_roster_digest(active_rules,rule_order=limits.get("rule_order","sorted")),
            "inference_options":dict(limits),
            "status":"TECHNICALLY_CHECKED" if all(r["pass"] for r in results) else "REJECTED",
            "cases":results,"activation":"NOT_EXECUTED","semantic_validity":"NOT_EVALUATED"}

def preview_findings(proposal, facts, observations, context, active_rules=(), **limits):
    """Compare baseline vs candidate findings without changing active rules."""
    require(proposal["state"]=="candidate","candidate required")
    scope,fields=match({"requires":proposal["scope"]},context)
    if scope!="MATCH":
        return {"status":"NEEDS_SCOPE_CONTEXT" if scope=="UNKNOWN" else "OUT_OF_SCOPE",
                "scope_fields":fields,"new_findings":[],"activation":"NOT_EXECUTED"}
    facts,observations,active_rules=tuple(facts),tuple(observations),tuple(active_rules)
    baseline=audit(facts,observations,active_rules,**limits)
    after=audit(facts,observations,active_rules+(Rule(**proposal["rule"]),),**limits)
    def key(row):return (row["subject"],row["property"],row["expected"],row["status"])
    seen={key(r) for r in baseline["findings"]}
    return {"status":"CANDIDATE_PREVIEW","baseline_findings":baseline["findings"],
            "new_findings":[r for r in after["findings"] if key(r) not in seen],
            "activation":"NOT_EXECUTED","semantic_validity":"NOT_EVALUATED"}
