"""Author deterministic synthetic benchmark files BEFORE prediction.

All cases here are authored examples, not blind real-world evidence. This file
defines both the inputs and independent expected outcomes; the prediction
runner only reads manifest+inputs, never labels. Do not edit labels after run.
"""
from pathlib import Path
import json
from principia import seal_manifest
from principia.identity import canonical

ROOT=Path(__file__).parent/"fixtures"
DOMAINS=[
 ("interface","action","meaningful_symbol","glyph","present","absent"),
 ("document","claim","externally_sourced","citation","present","absent"),
 ("data","conversion","lossless","source_value","preserved","changed"),
 ("workflow","commit","irreversible","confirmation","present","absent"),
]
def author():
    inputs=[];checks=[];labels=[]
    for domain,operation,condition,prop,good,bad in DOMAINS:
        scope={"domain":domain}
        facts=lambda s,cond:[[s,"operation",operation],[s,"condition",cond]]
        review={"id":domain+"-review","subject":"origin","facts":facts("origin",condition),
                "expected":["origin",prop,good],"observed":["origin",prop,bad],"scope":{"domain":[domain]},
                "rationale":"Preserve the explicitly required invariant under its stated condition."}
        # These cases are separate from the held-back targets; they test the
        # candidate rule, and are not included in reported benchmark metrics.
        validation=[]
        for id,kind,sub,cond,wanted in [
            ("o","origin","origin",condition,True),("t","transfer","verification",condition,True),
            ("n","counterexample","negative","not_applicable",False),("r","regression","historical","other",False)]:
            validation.append({"id":id,"kind":kind,"context":scope,"facts":facts(sub,cond),
                               "expected_new_requirements":[[sub,"requires:"+prop,good]] if wanted else []})
        targets=[]
        # Truth is set in advance independently of engine outputs, including
        # unknowns and clean near-misses that must NOT become defects.
        for name,cond,observed,target_truth,existing,existing_truth in [
            ("missing",condition,[bad],"defect","present","clean"),
            ("conforming",condition,[good],"clean","present","clean"),
            ("unmeasured",condition,[],"unknown","present","clean"),
            ("near_miss","not_applicable",[bad],"clean","present","clean"),
            ("contradiction",condition,[bad,good],"unknown","present","clean"),
            ("mixed_defect",condition,[bad],"defect","absent","defect")]:
            sub="held_"+name
            observations=[[sub,prop,v] for v in observed]+[[sub,"record_id",existing]]
            targets.append({"id":name,"subject":sub,"facts":facts(sub,cond),"observations":observations,
                            "context":scope})
            for field,value,truth in [(prop,good,target_truth),("record_id","present",existing_truth)]:
                k=":".join([domain,name,field])
                checks.append({"id":k,"domain":domain,"case":name,"subject":sub,"property":field,"expected":value})
                labels.append({"id":k,"truth":truth})
        inputs.append({"domain":domain,"review":review,"validation":validation,"targets":targets})
    manifest=seal_manifest("synthetic-heldback-four-domains",checks,labels,
        "Designer-authored synthetic transfer fixtures; not independently blinded or production evidence.")
    ROOT.mkdir(exist_ok=True)
    for name,data in [("manifest",manifest),("inputs",inputs),("labels",labels)]:
        (ROOT/(name+".json")).write_text(canonical(data)+"\n")
if __name__=="__main__":author()
