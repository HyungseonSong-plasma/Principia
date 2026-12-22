import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from dataclasses import replace
from principia import (EvidenceRef, discover, propose_review, validate_hypothesis, preview_findings,
                       derive_implications, rule, Rule, infer, investigate_review)
from principia.identity import sha_bytes,digest,ContractError
from principia.provenance import canonical

class FixtureSources:
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.refs=[]
    def source(self,id,value,lineage=None):
        raw=canonical({"v":value}).encode()
        path=id+".json"
        (self.root/path).write_bytes(raw)
        ref=EvidenceRef(id,path,sha_bytes(raw),("v",),digest(value),lineage or id,"synthetic test source")
        self.refs.append(ref)
        return id
    def row(self,id,role,polarity="SUPPORT",scope=None,source=None):
        return {"id":id,"role":role,"polarity":polarity,"requires":scope or {"domain":["test"]},
                "evidence_id":source or self.source(id,id+" value"),"interpretation":id+" mapping"}

class DiscoveryTests(FixtureSources, unittest.TestCase):
    def test_fill_missing_role(self):
        a=self.row("a","invariant")
        b=self.row("b","hazard")
        report=discover(["invariant","hazard"],[a],[b],self.refs,self.root,{"domain":"test"})
        self.assertEqual(report["status"],"PROVISIONAL")
        self.assertEqual(report["collected"],["a","b"])
        self.assertEqual(report["trace"][0]["added"][0]["reason"],"MISSING_ROLE")
        self.assertEqual(report["counterevidence_absence"],"NOT_CERTIFIED")
    def test_counterevidence_even_if_support_complete(self):
        a,b,c=self.row("a","invariant"),self.row("b","hazard"),self.row("c","hazard","CONTRADICT")
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"})
        self.assertEqual(r["status"],"CONTESTED")
        self.assertEqual(r["trace"][0]["added"][0]["reason"],"COUNTEREVIDENCE")
        self.assertIn("CONFLICT_REVIEW",{x["kind"] for x in r["remaining_demands"]})
    def test_budget_does_not_claim_clean_countersearch(self):
        a,b,c=self.row("a","invariant"),self.row("b","hazard"),self.row("c","hazard","CONTRADICT")
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"},max_rounds=0)
        self.assertEqual(r["status"],"SEARCH_INCOMPLETE")
        self.assertEqual(r["uncollected_counterevidence"],["c"])
    def test_distinct_lineage_join(self):
        a=self.row("a","invariant")
        duplicate=self.source("b","another","a")
        b=self.row("b","hazard",source=duplicate)
        c=self.row("c","hazard")
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"})
        self.assertEqual(r["status"],"PROVISIONAL")
        self.assertEqual(r["trace"][0]["added"][0]["reason"],"DISTINCT_SOURCE")
        self.assertEqual(r["report"]["distinct_support_sets"],[["a","c"]])
    def test_unresolved_context_not_silently_discarded(self):
        a,b=self.row("a","invariant"),self.row("b","hazard")
        c=self.row("c","hazard",scope={"domain":["test"],"mode":["special"]})
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"})
        self.assertEqual(r["status"],"NEEDS_CONTEXT")
        self.assertEqual(r["report"]["unknown"],[{"id":"c","fields":["mode"]}])
    def test_duplicate_anchor(self):
        a=self.row("a","invariant")
        dup=self.row("dup","invariant",source=a["evidence_id"])
        r=discover(["invariant","hazard"],[a],[dup],self.refs,self.root,{"domain":"test"})
        self.assertEqual(r["status"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(r["rejected"]["dup"]["reason"],"DUPLICATE_ANCHOR")
    def test_out_of_scope_counterevidence(self):
        a,b=self.row("a","invariant"),self.row("b","hazard")
        c=self.row("c","hazard","CONTRADICT",scope={"domain":["other"]})
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"})
        self.assertEqual(r["status"],"PROVISIONAL")
        self.assertEqual(r["rejected"]["c"]["reason"],"NO_MATCH")
    def test_required_anchor_collected_after_roles_satisfied(self):
        a,b,c=self.row("a","invariant"),self.row("b","hazard"),self.row("c","hazard")
        r=discover(["invariant","hazard"],[a,b],[c],self.refs,self.root,{"domain":"test"},
                   required={"hazard":[c["evidence_id"]]})
        self.assertEqual(r["status"],"PROVISIONAL")
        self.assertEqual(r["trace"][0]["added"][0]["reason"],"REQUIRED_ANCHOR")

    def test_corrupt_source_blocks(self):
        a,b=self.row("a","invariant"),self.row("b","hazard")
        (self.root/"b.json").write_text('{"v":"tampered"}')
        with self.assertRaises(ContractError):
            discover(["invariant","hazard"],[a],[b],self.refs,self.root,{"domain":"test"})
    def test_determinism(self):
        a,b,c=self.row("a","invariant"),self.row("b","hazard"),self.row("c","hazard")
        x=discover(["invariant","hazard"],[a],[b,c],self.refs,self.root,{"domain":"test"})
        y=discover(["invariant","hazard"],[a],[c,b],reversed(self.refs),self.root,{"domain":"test"})
        self.assertEqual(x,y)

class HypothesisTests(FixtureSources, unittest.TestCase):
    def review(self):
        norm=self.source("norm","Preserve meaningful action symbol")
        obs=self.source("obs","The activation control has lost its symbol")
        fact=self.source("fact","Activation is an action with a meaningful symbol")
        return {"id":"review1","subject":"activate","facts":[["activate","kind","action"],["activate","symbol","meaningful"]],
                "expected":["activate","icon","present"],"observed":["activate","icon","absent"],
                "scope":{"domain":["interface"]},"normative_evidence_id":norm,"observation_evidence_id":obs,
                "fact_evidence_ids":[fact,fact],"rationale":"Explicitly mapped preservation requirement"}
    def cases(self):
        def case(id,kind,subject,symbol,context="interface",expect=False):
            return {"id":id,"kind":kind,"context":{"domain":context},
                    "facts":[[subject,"kind","action"],[subject,"symbol",symbol]],
                    "expected_new_requirements":[[subject,"requires:icon","present"]] if expect else []}
        return [case("o","origin","activate","meaningful",expect=True),
                case("t","transfer","save","meaningful",expect=True),
                case("n","counterexample","help","decorative"),
                case("r","regression","old","none"),case("s","scope_negative","claim","meaningful","document")]
    def test_review_abstraction_and_transfer(self):
        p=propose_review(self.review(),self.refs,self.root)
        self.assertEqual(p["rule"]["premises"],(("?subject","kind","action"),("?subject","symbol","meaningful")))
        self.assertEqual(p["activation"],"NOT_EXECUTED")
        v=validate_hypothesis(p,[],self.cases())
        self.assertEqual(v["status"],"TECHNICALLY_CHECKED")
        self.assertEqual(v["activation"],"NOT_EXECUTED")
        preview=preview_findings(p,[("save","kind","action"),("save","symbol","meaningful"),("help","kind","action"),("help","symbol","decorative")],
                                 [("save","icon","absent")],{"domain":"interface"})
        self.assertEqual([x["subject"] for x in preview["new_findings"]],["save"])
        self.assertEqual(preview["new_findings"][0]["status"],"mismatch")
    def test_no_observed_mismatch(self):
        r=self.review();r["observed"]=r["expected"]
        with self.assertRaises(ContractError):
            propose_review(r,self.refs,self.root)
    def test_no_target_in_premises(self):
        r=self.review();r["facts"][0]=r["observed"]
        with self.assertRaises(ContractError):
            propose_review(r,self.refs,self.root)
    def test_same_source_cannot_certify_review(self):
        r=self.review();r["observation_evidence_id"]=r["normative_evidence_id"]
        with self.assertRaises(ContractError):
            propose_review(r,self.refs,self.root)
    def test_false_positive_rejected(self):
        p=propose_review(self.review(),self.refs,self.root)
        # Broad candidate would wrongly flag a decorative symbol.
        p["rule"]["premises"]=(("?subject","kind","action"),)
        v=validate_hypothesis(p,[],self.cases())
        self.assertEqual(v["status"],"REJECTED")
        self.assertFalse(next(c for c in v["cases"] if c["id"]=="n")["pass"])
    def test_duplicate_case(self):
        p=propose_review(self.review(),self.refs,self.root)
        cases=self.cases()
        cases[1]["facts"]=cases[0]["facts"]
        with self.assertRaises(ContractError):
            validate_hypothesis(p,[],cases)
    def test_scope_excludes_preview(self):
        p=propose_review(self.review(),self.refs,self.root)
        self.assertEqual(preview_findings(p,[],[],{})["status"],"NEEDS_SCOPE_CONTEXT")
        self.assertEqual(preview_findings(p,[],[],{"domain":"document"})["status"],"OUT_OF_SCOPE")
    def test_new_requirement_conflict_rejected(self):
        p=propose_review(self.review(),self.refs,self.root)
        active=rule("existing",[("kind","action")],("requires:icon","absent"),"test contract")
        self.assertEqual(validate_hypothesis(p,[active],self.cases())["status"],"REJECTED")
    def test_unobserved_not_mismatch(self):
        p=propose_review(self.review(),self.refs,self.root)
        r=preview_findings(p,[("save","kind","action"),("save","symbol","meaningful")],[],{"domain":"interface"})
        self.assertEqual(r["new_findings"][0]["status"],"unobserved")

class PipelineTests(FixtureSources, unittest.TestCase):
    def document_review(self):
        norm=self.source("n","quantitative sourced claims require citations")
        obs=self.source("o","claim-one lacks a citation")
        fact=self.source("f","claim-one is quantitative and externally sourced")
        review={"id":"doc-review","subject":"claim-one","facts":[["claim-one","kind","quantitative"],["claim-one","source","external"]],
                "expected":["claim-one","citation","present"],"observed":["claim-one","citation","absent"],
                "scope":{"domain":["document"]},"normative_evidence_id":norm,"observation_evidence_id":obs,
                "fact_evidence_ids":[fact,fact],"rationale":"Preserve claim traceability"}
        scope={"domain":["document"]}
        catalog=[self.row("n-row","normative",scope=scope,source=norm),
                 self.row("f-row","applicability",scope=scope,source=fact),
                 self.row("o-row","measurement",scope=scope,source=obs)]
        def case(id,kind,subject,src,expected=False):
            return {"id":id,"kind":kind,"context":{"domain":"document"},
                    "facts":[[subject,"kind","quantitative"],[subject,"source",src]],
                    "expected_new_requirements":[[subject,"requires:citation","present"]] if expected else []}
        cases=[case("origin","origin","claim-one","external",True),case("transfer","transfer","claim-two","external",True),
               case("negative","counterexample","claim-internal","internal"),case("regression","regression","claim-old","none")]
        return review,catalog,cases
    def test_complete_pipeline_different_domain(self):
        review,catalog,cases=self.document_review()
        r=investigate_review(review,catalog[:1],catalog[1:],self.refs,self.root,{"domain":"document"},cases,
                             target_facts=[("claim-three","kind","quantitative"),("claim-three","source","external")],
                             target_observations=[("claim-three","citation","absent")])
        self.assertEqual(r["status"],"CANDIDATE_PREVIEW_READY")
        self.assertEqual(r["preview"]["new_findings"][0]["subject"],"claim-three")
        self.assertEqual(r["activation"],"NOT_EXECUTED")
    def test_pipeline_missing_evidence_blocks(self):
        review,catalog,cases=self.document_review()
        r=investigate_review(review,catalog[:1],catalog[1:2],self.refs,self.root,{"domain":"document"},cases)
        self.assertEqual(r["status"],"EVIDENCE_REMEDIATION_REQUIRED")
        self.assertIsNone(r["proposal"])
    def test_pipeline_counterevidence_blocks(self):
        review,catalog,cases=self.document_review()
        counter=self.row("counter","normative","CONTRADICT",scope={"domain":["document"]})
        r=investigate_review(review,catalog[:1],catalog[1:]+[counter],self.refs,self.root,{"domain":"document"},cases)
        self.assertEqual(r["status"],"EVIDENCE_REMEDIATION_REQUIRED")
        self.assertEqual(r["discovery"]["status"],"CONTESTED")
    def test_pipeline_unrelated_anchors_block(self):
        review,catalog,cases=self.document_review()
        unrelated=self.row("other","measurement",scope={"domain":["document"]})
        r=investigate_review(review,catalog[:1],catalog[1:2]+[unrelated],self.refs,self.root,{"domain":"document"},cases)
        self.assertEqual(r["status"],"EVIDENCE_REMEDIATION_REQUIRED")
        self.assertEqual(r["discovery"]["status"],"REQUIRED_EVIDENCE_MISSING")
        self.assertIsNone(r["proposal"])

class ImplicationTests(unittest.TestCase):
    def test_multistep_exact_composition(self):
        rules=[rule("a",[("x","yes")],("principle","p"),"a"),
               rule("b",[("principle","p"),("z","yes")],("principle","q"),"b"),
               rule("c",[("principle","q")],("requires:w","yes"),"c")]
        r=derive_implications(rules)
        c=next(x for x in r["candidates"] if x["steps"]==3 and x["rule"]["conclusion"]==("?subject","requires:w","yes"))
        self.assertEqual(set(c["rule"]["premises"]),{("?subject","x","yes"),("?subject","z","yes")})
        self.assertEqual(c["state"],"candidate")
        facts=[("s","x","yes"),("s","z","yes")]
        baseline,_=infer(facts,rules)
        extended,_=infer(facts,rules+[Rule(**c["rule"])])
        self.assertEqual(baseline,extended)
        self.assertEqual(derive_implications(reversed(rules)),r)
    def test_candidate_budget(self):
        rules=[rule("a",[("x","yes")],("principle","p"),"a"),
               rule("b",[("principle","p")],("requires:w","yes"),"b"),
               rule("c",[("principle","p")],("requires:z","yes"),"c")]
        r=derive_implications(rules,max_candidates=1)
        self.assertEqual(r["status"],"BUDGET_REACHED")
        self.assertEqual(len(r["candidates"]),1)

if __name__=="__main__":
    unittest.main()
