"""Deterministic dependency scheduling adapted from CEL Graph.validate_graph.
No equation ownership semantics, model calls, or automatic shell execution.
"""
from copy import deepcopy
from .identity import require,digest

def order(stages):
    require(isinstance(stages,list) and len(stages)>0,"empty stages")
    pending={}
    for row in stages:
        require(isinstance(row,dict) and set(row)=={"id","requires","handler"},"invalid stage fields")
        i=row["id"]; deps=row["requires"]
        require(isinstance(i,str) and bool(i) and i not in pending,"invalid/duplicate stage ID")
        require(isinstance(row["handler"],str) and bool(row["handler"]),"invalid handler")
        require(isinstance(deps,list) and all(isinstance(x,str) and bool(x) for x in deps) and len(deps)==len(set(deps)),"invalid dependency roster")
        pending[i]=row
    result=[]; resolved=set()
    while pending:
        ready=sorted(i for i,n in pending.items() if set(n["requires"])<=resolved)
        require(ready,"missing or cyclic stage dependency")
        for i in ready:
            result.append(pending.pop(i)); resolved.add(i)
    return result

def execute(stages, inputs, handlers):
    outputs={}; trace=[]
    for row in order(stages):
        i=row["id"]; h=row["handler"]; deps=sorted(row["requires"])
        require(h in handlers,"unknown handler: "+h)
        dependencies={d:outputs[d] for d in deps}
        incoming={"inputs":inputs,"dependencies":dependencies}
        inp_hash=digest(incoming)
        # Keep prior stages/inputs immutable even if handler mutates received data.
        value=handlers[h](deepcopy(incoming))
        node={"stage":i,"handler":h,"requires":deps,"input_sha256":inp_hash,
              "output_sha256":digest(value),"output":deepcopy(value)}
        outputs[i]=node["output"]; trace.append(node)
    return trace
