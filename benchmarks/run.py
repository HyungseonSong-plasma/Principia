"""Two-step benchmark runner: predict without labels, then score sealed receipts."""
import argparse,json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from principia import (EvidenceRef,SCHEMA,rule,propose_review,validate_hypothesis,evaluate_packet,preview_packet,
                       project_audit,prediction_receipt,compare,__version__)
from principia.identity import canonical,digest,sha_bytes,require
from principia.provenance import read

ROOT=Path(__file__).parent/"fixtures"

def source(root,id,value):
    raw=canonical({"v":value}).encode()
    basename=id+".json"
    (root/basename).write_bytes(raw)
    return EvidenceRef(id,basename,sha_bytes(raw),("v",),digest(value),id,"designer-authored synthetic input")

def prepare_packet(root,domain,tgt):
    f=source(root,"facts",tgt["facts"])
    o=source(root,"observations",tgt["observations"])
    def rows(values,prefix,e):
        return [{"id":prefix+str(i),"triple":v,"evidence_ids":[e.id],"interpretation":"fixture mapping"} for i,v in enumerate(values)]
    return {"schema":SCHEMA,"task":{"id":domain+":"+tgt["id"],"request":"Check record."},
            "clauses":[{"id":"g","kind":"goal","span":[0,13],"text":"Check record.","intent":"explicit existing record check",
                        "fact_ids":[],"requirement_ids":["r"]}],
            "facts":rows(tgt["facts"],"f",f),"observations":rows(tgt["observations"],"o",o),
            "requirements":[{"id":"r","triple":[tgt["subject"],"record_id","present"],"strength":"hard",
                             "clause_ids":["g"],"interpretation":"existing baseline requirement"}],
            "evidence":[{**asdict(x),"pointer":list(x.pointer)} for x in (f,o)]}

def predict(out):
    # No label file opened here. Inputs and manifest pre-exist prediction.
    manifest=read(ROOT/"manifest.json")
    inputs=read(ROOT/"inputs.json")
    baseline=[];candidate=[];unscored_a=[];unscored_b=[];validations=[]
    for d in inputs:
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            review=dict(d["review"])
            norm=source(root,"normative",{"required":review["expected"]})
            observed=source(root,"review_observed",{"actual":review["observed"]})
            facts=source(root,"review_facts",review["facts"])
            review.update(normative_evidence_id=norm.id,observation_evidence_id=observed.id,
                          fact_evidence_ids=[facts.id]*len(review["facts"]))
            p=propose_review(review,[norm,observed,facts],root)
            receipt=validate_hypothesis(p,[],d["validation"])
            require(receipt["status"]=="TECHNICALLY_CHECKED","candidate failed validation")
            validations.append({"domain":d["domain"],"receipt":receipt})
            # Candidates constructed/validated once, before held-back inputs.
            for tgt in d["targets"]:
                packet=prepare_packet(root,d["domain"],tgt)
                a=evaluate_packet(packet,[],root)
                b=preview_packet(packet,p,receipt,[],tgt["context"],root)
                require(b["status"]=="VERIFIED_CANDIDATE_PREVIEW","preview blocked")
                aa=project_audit(manifest,d["domain"],tgt["id"],a)
                bb=project_audit(manifest,d["domain"],tgt["id"],b["candidate"])
                baseline.extend(aa["predictions"]);candidate.extend(bb["predictions"])
                unscored_a.extend(aa["unscored_requirements"]);unscored_b.extend(bb["unscored_requirements"])
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for name,data in [("baseline",prediction_receipt(manifest,"explicit-baseline-"+__version__,baseline,unscored_requirements=unscored_a)),
                      ("candidate",prediction_receipt(manifest,"validated-transfer-"+__version__,candidate,unscored_requirements=unscored_b)),
                      ("validations",validations)]:
        (out/(name+".json")).write_text(canonical(data)+"\n")
    print("Sealed predictions:",len(baseline),len(candidate))

def measure(out):
    out=Path(out)
    manifest=read(ROOT/"manifest.json")
    labels=read(ROOT/"labels.json") # only scoring reads labels
    result=compare(manifest,labels,read(out/"baseline.json"),read(out/"candidate.json"))
    path=out/"comparison.json"
    require(not path.exists(),"comparison already exists")
    path.write_text(canonical(result)+"\n")
    print(json.dumps({k:result[k]["overall"] for k in ("baseline","candidate")},indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=["predict","score"]);ap.add_argument("out");args=ap.parse_args()
    (predict if args.mode=="predict" else measure)(args.out)
