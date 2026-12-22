"""Bounded multi-step exact composition of positive rules.

These are logical shortcuts under caller-selected premises. They do not
produce previously non-entailed domain facts, and are never activated.
"""
from dataclasses import asdict
from .identity import require,digest
from .reasoning import Rule

def derive_implications(rules,*,max_steps=4,max_candidates=256,max_comparisons=200000):
    require(type(max_steps) is int and 2<=max_steps<=16 and type(max_candidates) is int and 1<=max_candidates<=4096
            and type(max_comparisons) is int and max_comparisons>0,"invalid composition budget")
    rules=tuple(rules)
    require(all(isinstance(r,Rule) for r in rules),"Rule required")
    require(len({r.id for r in rules})==len(rules),"duplicate rule IDs")
    # The single subject variable limitation is conservative; alpha-renaming
    # and arbitrary unification must not be imitated by string replacement.
    seen={(frozenset(r.premises),r.conclusion) for r in rules}
    entries=[(r,1,{"rule":r.id}) for r in sorted(rules,key=lambda r:r.id)]
    candidates=[]
    compared=set()
    comparisons=0
    truncated=False
    while True:
        additions=[]
        snapshot=tuple(entries)
        for a,da,pa in snapshot:
            for b,db,pb in snapshot:
                if da+db>max_steps or a.id==b.id or (a.id,b.id) in compared:
                    continue
                compared.add((a.id,b.id)); comparisons+=1
                if comparisons>max_comparisons:
                    truncated=True;break
                if a.conclusion not in b.premises:
                    continue
                premises=tuple(dict.fromkeys(a.premises+tuple(p for p in b.premises if p!=a.conclusion)))
                variables={x for t in premises+(b.conclusion,) for x in t if x.startswith("?")}
                signature=(frozenset(premises),b.conclusion)
                if variables-{"?subject"} or b.conclusion in premises or signature in seen:
                    continue
                if len(candidates)>=max_candidates:
                    truncated=True;break
                seen.add(signature)
                proof={"compose":[pa,pb],"shared":a.conclusion}
                identity="composition:"+digest({"premises":premises,"conclusion":b.conclusion})[:24]
                require(identity not in {r.id for r,_,_ in entries+additions},"candidate ID collision")
                r=Rule(identity,premises,b.conclusion,"Exact composition of "+a.id+" and "+b.id)
                additions.append((r,da+db,proof))
                candidates.append({"rule":asdict(r),"state":"candidate","steps":da+db,
                                   "proof":proof,"semantic_novelty":"NOT_CLAIMED"})
            if truncated:break
        if truncated or not additions:break
        entries.extend(additions)
    return {"schema":"principia.implications/0.3","status":"BUDGET_REACHED" if truncated else "BOUNDED_CLOSURE",
            "candidates":candidates,"max_steps":max_steps,"comparisons":min(comparisons,max_comparisons),
            "activation":"NOT_EXECUTED","scope":"CALLER_SELECTED_RULES_ONLY"}
