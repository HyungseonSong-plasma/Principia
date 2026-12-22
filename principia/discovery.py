"""Deterministic, evidence-demand-driven local discovery.

Catalog entries are explicitly interpreted and pinned by adapters. The engine
does not crawl arbitrary sources or pretend that a bounded search proves the
absence of a counterexample.
"""
from .identity import require, digest
from .evidence import verify_all
from .scope import match
from .synthesis import synthesize

def _record(row, roles, known_refs):
    require(isinstance(row,dict) and set(row)=={"id","role","polarity","requires","evidence_id","interpretation"},
            "invalid catalog record fields")
    require(isinstance(row["id"],str) and row["id"].strip(),"catalog record ID")
    require(row["role"] in roles and row["polarity"] in ("SUPPORT","CONTRADICT"),"catalog role/polarity")
    require(row["evidence_id"] in known_refs,"unknown evidence reference")
    require(isinstance(row["interpretation"],str) and row["interpretation"].strip(),"interpretation required")
    match(row,{})  # validate declared scope even for records never selected
    return row

def evidence_demands(roles, report, required=None):
    demands=[]
    def add(kind, roles, blocking, **details):
        item={"kind":kind,"roles":list(roles),"blocking":blocking,**details}
        demands.append({**item,"id":digest(item)})
    required=required or {}
    missing_refs={role:sorted(set(ids)-{f["evidence_id"] for f in report["support"][role]})
                  for role,ids in required.items()}
    if any(missing_refs.values()):
        add("REQUIRED_ANCHORS",[r for r,ids in missing_refs.items() if ids],True,evidence_ids=missing_refs)
    if report["missing_roles"]:
        add("MISSING_ROLE",report["missing_roles"],True)
    elif not report["distinct_support_sets"]:
        add("DISTINCT_SOURCE",roles,True)
    if report["unknown"]:
        add("SCOPE_CONTEXT",[],True,fields=sorted({f for r in report["unknown"] for f in r["fields"]}))
    if report["counterevidence"]:
        add("CONFLICT_REVIEW",roles,True,fact_ids=sorted(r["id"] for r in report["counterevidence"]))
    add("COUNTEREVIDENCE",roles,False)
    return demands

def discover(roles, initial, catalog, references, root, context, *, max_rounds=4,max_facts_per_round=32,required=None):
    """Fulfil evidence demands from a supplied finite local catalog.

    Prioritizes in-scope counterevidence and missing roles and then seeks
    distinct support. Nothing else is fetched. All supplied refs must verify;
    mismatched artifacts fail rather than silently being omitted.
    """
    roles=tuple(roles)
    require(2<=len(roles)<=32 and all(isinstance(r,str) and r.strip() for r in roles) and len(set(roles))==len(roles),"distinct roles required")
    require(isinstance(context,dict),"context contract required")
    require(type(max_rounds) is int and 0<=max_rounds<=32 and type(max_facts_per_round) is int and 1<=max_facts_per_round<=128,
            "invalid discovery budget")
    initial,catalog=list(initial),list(catalog)
    require(len(initial)+len(catalog)<=2048,"catalog budget exceeded")
    verified=verify_all(references,root)
    required={} if required is None else required
    require(isinstance(required,dict) and set(required)<=set(roles),"invalid required roles")
    require(all(isinstance(ids,(list,tuple,set)) and all(isinstance(i,str) for i in ids) for ids in required.values()),
            "invalid required anchor IDs")
    required={r:sorted(set(ids)) for r,ids in sorted(required.items())}
    records={}
    for row in initial+catalog:
        _record(row,roles,verified)
        require(row["id"] not in records,"duplicate catalog ID")
        records[row["id"]]=row
    selected={r["id"]:r for r in initial}
    def key(r):
        e=verified[r["evidence_id"]]
        return (r["role"],r["polarity"],e["source_sha256"],e["value_sha256"])
    def snapshot():
        report=synthesize(roles,[selected[x] for x in sorted(selected)],context,verified)
        # Unknown scope in a potentially relevant source must not disappear
        # just because the bounded search did not collect that source.
        unknown={x["id"]:x for x in report["unknown"]}
        for row in catalog:
            scope,fields=match(row,context)
            if scope=="UNKNOWN":
                unknown[row["id"]]={"id":row["id"],"fields":fields}
        report["unknown"]=list(sorted(unknown.values(),key=lambda x:x["id"]))
        if report["unknown"] and report["status"]!="CONTESTED":
            report["status"]="NEEDS_CONTEXT"
        return report

    trace=[]
    rejected={}
    for number in range(max_rounds):
        report=snapshot()
        demands=evidence_demands(roles,report,required)
        known={key(r) for r in selected.values()}
        proposals=[]
        missing=set(report["missing_roles"])
        required_missing={r:set(ids)-{f["evidence_id"] for f in report["support"][r]} for r,ids in required.items()}
        for row in sorted(catalog,key=lambda r:r["id"]):
            if row["id"] in selected:
                continue
            scope,fields=match(row,context)
            if scope!="MATCH":
                rejected[row["id"]]={"reason":scope,"fields":fields}
                continue
            if key(row) in known:
                rejected[row["id"]]={"reason":"DUPLICATE_ANCHOR"}
                continue
            # Always actively seek counterevidence, not just confirming sources.
            if row["polarity"]=="CONTRADICT":
                priority,reason=0,"COUNTEREVIDENCE"
            elif row["evidence_id"] in required_missing.get(row["role"],set()):
                priority,reason=1,"REQUIRED_ANCHOR"
            elif row["role"] in missing:
                priority,reason=2,"MISSING_ROLE"
            elif not report["distinct_support_sets"]:
                # Adds candidate sources so the join can find a distinct combination.
                priority,reason=3,"DISTINCT_SOURCE"
            else:
                continue
            proposals.append((priority,row["id"],reason,row))
        if not proposals:
            trace.append({"round":number+1,"demands":demands,"added":[],"status":"NO_PROGRESS"})
            break
        additions=[]
        for _,rid,reason,row in sorted(proposals,key=lambda p:(p[0],p[1])):
            if key(row) in known:
                rejected[rid]={"reason":"DUPLICATE_ANCHOR"}
                continue
            selected[rid]=row
            known.add(key(row))
            additions.append({"id":rid,"reason":reason,"evidence_id":row["evidence_id"]})
            if len(additions)>=max_facts_per_round:
                break
        trace.append({"round":number+1,"demands":demands,"added":additions,"status":"COLLECTED" if additions else "NO_PROGRESS"})
        if not additions:
            break
    report=snapshot()
    remaining_counter=[]
    seen={key(r) for r in selected.values()}
    for row in catalog:
        if row["polarity"]=="CONTRADICT" and row["id"] not in selected and match(row,context)[0]=="MATCH" and key(row) not in seen:
            remaining_counter.append(row["id"])
    # A bounded search may have left an in-scope counterexample unexamined.
    if remaining_counter and report["status"]=="PROVISIONAL":
        report["status"]="SEARCH_INCOMPLETE"
    demands=evidence_demands(roles,report,required)
    if report["status"]=="PROVISIONAL" and any(d["kind"]=="REQUIRED_ANCHORS" for d in demands):
        report["status"]="REQUIRED_EVIDENCE_MISSING"
    status=report["status"]
    return {"schema":"principia.evidence-discovery/0.3","status":status,"roles":list(roles),
            "context_sha256":digest(context),"collected":sorted(selected),"trace":trace,"report":report,
            "remaining_demands":demands,"uncollected_counterevidence":sorted(remaining_counter),
            "rejected":rejected,"evidence":verified,
            "search_boundary":"SUPPLIED_LOCAL_CATALOG_ONLY","interpretation":"NOT_VALIDATED",
            "counterevidence_absence":"NOT_CERTIFIED"}
