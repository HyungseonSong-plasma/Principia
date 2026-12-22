"""Versioned, denominator-explicit evaluation of problem discovery.

The evaluator does not select or modify rules. Inputs and expected labels are
separate; predictions can be sealed before labels are revealed. Unknown truth
and unresolved predictions remain different. Hashes support reproducibility,
not independence of authorship or protection against someone who has seen labels.
"""
from .identity import require,digest
from .contracts import triple

SCHEMA="principia.benchmark/0.5"
TRUTH={"defect","clean","unknown"}
STATES={"mismatch","pass","unobserved","not_checked","requirement_conflict",
        "observation_conflict","blocked","out_of_scope"}

def _text(x):
    return isinstance(x,str) and bool(x.strip())

def _index(rows,fields,name):
    require(isinstance(rows,list) and len(rows)<=100000,f"invalid {name} roster")
    result={}
    for row in rows:
        require(isinstance(row,dict) and set(row)==fields,f"invalid {name} fields")
        require(_text(row["id"]) and row["id"] not in result,f"duplicate/invalid {name} ID")
        result[row["id"]]=row
    return result

def validate_manifest(manifest):
    require(isinstance(manifest,dict) and set(manifest)=={"schema","id","checks","labels_sha256","boundary"},"manifest fields")
    require(manifest["schema"]==SCHEMA and _text(manifest["id"]) and _text(manifest["boundary"]),"manifest identity")
    h=manifest["labels_sha256"]
    require(isinstance(h,str) and len(h)==64 and all(c in "0123456789abcdef" for c in h),"label pin")
    rows=_index(manifest["checks"],{"id","domain","case","subject","property","expected"},"check")
    require(bool(rows),"empty benchmark")
    for row in rows.values():
        require(_text(row["domain"]) and _text(row["case"]),"check context")
        triple((row["subject"],row["property"],row["expected"]))
    require(len({(r["domain"],r["case"],r["subject"],r["property"],r["expected"]) for r in rows.values()})==len(rows),
            "duplicate check slot")
    return rows

def seal_manifest(id,checks,labels,boundary):
    """Author a manifest before execution. Labels never go to the runner."""
    rows=_index(labels,{"id","truth"},"label")
    require(all(r["truth"] in TRUTH for r in rows.values()),"invalid truth")
    manifest={"schema":SCHEMA,"id":id,"checks":checks,"labels_sha256":digest(labels),"boundary":boundary}
    require(set(validate_manifest(manifest))==set(rows),"label/check roster mismatch")
    return manifest

def project_audit(manifest,domain,case,report):
    """Project audit output onto predeclared check IDs, not ground truth labels.

    Cases that emitted a blocked structured-task/audit result are abstentions.
    Extra emitted requirements are reported separately. Duplicate compatible
    rows collapse; conflicting per-slot statuses are marked unresolved.
    """
    rows=[r for r in validate_manifest(manifest).values() if r["domain"]==domain and r["case"]==case]
    require(bool(rows),"unknown case")
    index={}
    for r in report.get("requirements",[]):
        k=triple((r["subject"],r["property"],r["expected"]))
        require(r["status"] in STATES,"unsupported requirement status")
        index.setdefault(k,set()).add(r["status"])
    expected={(r["subject"],r["property"],r["expected"]) for r in rows}
    invalid=report.get("status") in {"NEEDS_STRUCTURING","NEEDS_SCOPE_CONTEXT","EVIDENCE_REMEDIATION_REQUIRED"}
    predictions=[]
    for r in rows:
        k=(r["subject"],r["property"],r["expected"])
        states=index.get(k,set())
        status=("blocked" if invalid else "out_of_scope" if report.get("status")=="OUT_OF_SCOPE" else
                next(iter(states)) if len(states)==1 else "requirement_conflict" if states else "not_checked")
        predictions.append({"id":r["id"],"status":status})
    return {"predictions":predictions,"unscored_requirements":[list(k) for k in sorted(set(index)-expected)]}

def prediction_receipt(manifest,engine,rows,*,unscored_requirements=()):
    require(_text(engine),"engine identity required")
    checks=validate_manifest(manifest)
    indexed=_index(rows,{"id","status"},"prediction")
    require(set(indexed)<=set(checks),"unknown prediction ID")
    require(all(r["status"] in STATES for r in indexed.values()),"unknown prediction status")
    bare={"schema":"principia.predictions/0.5","manifest_sha256":digest(manifest),
          "engine":engine,"predictions":[indexed[i] for i in sorted(indexed)],
          "unscored_requirements":list(unscored_requirements)}
    return {**bare,"receipt_sha256":digest(bare)}

def _ratio(a,b):
    return a/b if b else None

def _metrics(ids,labels,predictions):
    counts={k:0 for k in ("true_positive","false_positive","true_negative","false_clear",
             "defect_unresolved","clean_unresolved","unknown_truth","unknown_flagged",
             "unknown_cleared","unknown_unresolved","not_checked","unobserved","blocked","out_of_scope","conflict")}
    for i in ids:
        truth=labels[i]["truth"]
        p=predictions.get(i,{}).get("status","not_checked")
        if p in ("not_checked","unobserved","blocked","out_of_scope"):
            counts[p]+=1
        elif p in ("requirement_conflict","observation_conflict"):
            counts["conflict"]+=1
        if truth=="unknown":
            counts["unknown_truth"]+=1
            counts["unknown_flagged" if p=="mismatch" else "unknown_cleared" if p=="pass" else "unknown_unresolved"]+=1
        elif truth=="defect":
            counts["true_positive" if p=="mismatch" else "false_clear" if p=="pass" else "defect_unresolved"]+=1
        else:
            counts["false_positive" if p=="mismatch" else "true_negative" if p=="pass" else "clean_unresolved"]+=1
    c=counts
    defects=c["true_positive"]+c["false_clear"]+c["defect_unresolved"]
    clean=c["false_positive"]+c["true_negative"]+c["clean_unresolved"]
    return {**counts,"checks":len(ids),"known_truth":defects+clean,"known_defects":defects,"known_clean":clean,
            "missed_defects":c["false_clear"]+c["defect_unresolved"],
            "recall":_ratio(c["true_positive"],defects),
            "precision":_ratio(c["true_positive"],c["true_positive"]+c["false_positive"]),
            "false_positive_rate":_ratio(c["false_positive"],clean),
            "known_coverage":_ratio(c["true_positive"]+c["false_positive"]+c["true_negative"]+c["false_clear"],defects+clean),
            "known_abstentions":c["defect_unresolved"]+c["clean_unresolved"]}

def score(manifest,labels,receipt):
    checks=validate_manifest(manifest)
    truth=_index(labels,{"id","truth"},"label")
    require(set(truth)==set(checks) and all(r["truth"] in TRUTH for r in truth.values()),"label roster/truth")
    require(digest(labels)==manifest["labels_sha256"],"held-back label pin mismatch")
    require(isinstance(receipt,dict) and set(receipt)=={"schema","manifest_sha256","engine","predictions","unscored_requirements","receipt_sha256"},"prediction receipt fields")
    require(receipt["schema"]=="principia.predictions/0.5" and receipt["manifest_sha256"]==digest(manifest),"prediction manifest mismatch")
    require(receipt["receipt_sha256"]==digest({k:v for k,v in receipt.items() if k!="receipt_sha256"}),"prediction receipt changed")
    p=_index(receipt["predictions"],{"id","status"},"prediction")
    require(set(p)<=set(checks) and all(r["status"] in STATES for r in p.values()),"prediction roster/status")
    grouped={}
    for i,r in checks.items():
        grouped.setdefault(r["domain"],[]).append(i)
    return {"schema":"principia.benchmark-score/0.5","engine":receipt["engine"],
            "manifest_sha256":digest(manifest),"prediction_sha256":receipt["receipt_sha256"],
            "boundary":manifest["boundary"],"overall":_metrics(list(checks),truth,p),
            "by_domain":{k:_metrics(v,truth,p) for k,v in sorted(grouped.items())},
            "unscored_requirements":receipt["unscored_requirements"],
            "user_review_reduction":"NOT_MEASURED","semantic_validity":"NOT_EVALUATED"}

def compare(manifest,labels,baseline,candidate):
    a,b=score(manifest,labels,baseline),score(manifest,labels,candidate)
    keys=("true_positive","false_positive","missed_defects","known_abstentions","recall","precision","known_coverage")
    delta={k:b["overall"][k]-a["overall"][k] if a["overall"][k] is not None and b["overall"][k] is not None else None for k in keys}
    return {"schema":"principia.benchmark-comparison/0.5","baseline":a,"candidate":b,"delta":delta,
            "causal_effect":"NOT_ESTABLISHED","user_review_reduction":"NOT_MEASURED"}
