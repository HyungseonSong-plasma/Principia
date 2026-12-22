import unittest
import tempfile
from pathlib import Path
from principia import *
from principia.identity import ContractError, digest, sha_bytes
from principia.provenance import loads
from principia.scope import match
from principia.workflow import order, execute
from principia.evidence import distinct_support

class ReasoningTests(unittest.TestCase):
    def setUp(self):
        self.a = rule("a", [("x", "yes")], ("principle", "p"), "a")
        self.b = rule("b", [("principle", "p")], ("requires:y", "yes"), "b")
        self.facts = [("s", "x", "yes")]
        self.rules = [self.a, self.b]

    def test_closure_and_proof(self):
        facts, trace = infer(self.facts, self.rules)
        self.assertIn(("s", "requires:y", "yes"), facts)
        self.assertEqual(trace[("s", "requires:y", "yes")]["premises"], (("s", "principle", "p"),))

    def test_determinism(self):
        self.assertEqual(infer(self.facts, self.rules), infer(reversed(self.facts), reversed(self.rules)))

    def test_audit_statuses(self):
        for obs, expected in [([], "unobserved"), ([("s", "y", "yes")], "pass"),
                              ([("s", "y", "no")], "mismatch"), ([("s", "y", "yes"), ("s", "y", "no")], "observation_conflict")]:
            with self.subTest(expected=expected):
                self.assertEqual(audit(self.facts, obs, self.rules)["requirements"][0]["status"], expected)

    def test_requirement_conflict(self):
        c = rule("c", [("x", "yes")], ("requires:y", "no"), "c")
        result = audit(self.facts, [], self.rules + [c])
        self.assertEqual({x["status"] for x in result["requirements"]}, {"requirement_conflict"})

    def test_candidate_composition(self):
        c, = compose_rules(self.rules)
        self.assertEqual(c["derived_from"], ["a", "b"])
        self.assertEqual(c["status"], "candidate")
        self.assertEqual(c["premises"], self.a.premises)
        self.assertEqual(c["conclusion"], self.b.conclusion)

    def test_cross_subject_no_join(self):
        c = rule("c", [("x", "yes"), ("other", "yes")], ("requires:y", "yes"), "c")
        self.assertEqual(audit(self.facts + [("t", "other", "yes")], [], [c])["requirements"], [])

    def test_unbound_variable(self):
        with self.assertRaises(ContractError):
            Rule("x", (("?s", "p", "v"),), ("?t", "q", "v"), "bad")

    def test_injected_requirement(self):
        with self.assertRaises(ContractError):
            infer([("s", "requires:y", "yes")], [])

    def test_duplicate_rule(self):
        with self.assertRaises(ContractError):
            infer(self.facts, [self.a, self.a])

    def test_budget(self):
        with self.assertRaises(ContractError):
            infer(self.facts, self.rules, max_facts=2)
        with self.assertRaises(ContractError):
            infer(self.facts, self.rules, max_matches=1)

    def test_admission(self):
        proposal = rule("new", [("x", "yes")], ("requires:y", "yes"), "candidate")
        cases = [{"id":"p","kind":"positive","facts":self.facts,"expected":[("s","requires:y","yes")]},
                 {"id":"n","kind":"negative","facts":[("s","x","no")],"forbidden":[("s","requires:y","yes")]},
                 {"id":"r","kind":"regression","facts":[("t","x","no")]}]
        result = assess_candidate([], proposal, cases)
        self.assertEqual(result["status"], "TECHNICALLY_CHECKED")
        self.assertEqual(result["activation"], "NOT_EXECUTED")
        cases[1]["facts"] = self.facts
        self.assertEqual(assess_candidate([], proposal, cases)["status"], "REJECTED")

    def test_admission_requires_negative(self):
        with self.assertRaises(ContractError):
            assess_candidate([], self.a, [{"id":"p","kind":"positive","facts":self.facts}])

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.refs = []
        for i in (1,2):
            raw = ('{"value":%d}' % i).encode()
            name = "%d.json" % i
            (self.root / name).write_bytes(raw)
            self.refs.append(EvidenceRef(str(i),name,sha_bytes(raw),("value",),digest(i),"lineage"+str(i),"synthetic"))
        self.verified = verify_all(self.refs, self.root)

    def test_pins_and_distinctness(self):
        self.assertTrue(distinct_support(self.verified["1"], self.verified["2"]))
        self.assertFalse(distinct_support(self.verified["1"], self.verified["1"]))
        self.assertEqual(self.verified["1"]["interpretation"], "NOT_VALIDATED")

    def test_tamper(self):
        (self.root / "1.json").write_text('{"value":99}')
        with self.assertRaises(ContractError):
            verify(self.refs[0], self.root)

    def test_anchor_mismatch(self):
        from dataclasses import replace
        with self.assertRaises(ContractError):
            verify(replace(self.refs[0], value_sha256=digest(2)), self.root)

    def test_unsafe_path(self):
        from dataclasses import replace
        with self.assertRaises(ContractError):
            verify(replace(self.refs[0], path="../1.json"), self.root)

    def test_duplicate_evidence(self):
        with self.assertRaises(ContractError):
            verify_all([self.refs[0], self.refs[0]], self.root)

    def test_strict_json(self):
        for bad in ['{"x":1,"x":2}', '{"x":NaN}']:
            with self.assertRaises(ContractError):
                loads(bad)

    def test_evidence_roles(self):
        facts = [dict(id="f1",role="a",polarity="SUPPORT",requires={"domain":["d"]},evidence_id="1",interpretation="a"),
                 dict(id="f2",role="b",polarity="SUPPORT",requires={"domain":["d"]},evidence_id="2",interpretation="b")]
        self.assertEqual(synthesize(["a","b"],facts,{"domain":"d"},self.verified)["status"], "PROVISIONAL")
        self.assertEqual(synthesize(["a","b"],facts,{},self.verified)["status"], "NEEDS_CONTEXT")
        self.assertEqual(synthesize(["a","b"],facts[:1],{"domain":"d"},self.verified)["missing_roles"], ["b"])
        facts[1]["evidence_id"] = "1"
        self.assertEqual(synthesize(["a","b"],facts,{"domain":"d"},self.verified)["status"], "INSUFFICIENT_EVIDENCE")
        facts[1]["polarity"] = "CONTRADICT"
        self.assertEqual(synthesize(["a","b"],facts,{"domain":"d"},self.verified)["status"], "CONTESTED")

    def test_evaluate(self):
        task = Task("t", "Example request", "audit")
        assertion = Assertion(("s","x","yes"),("1",),"mapped from source")
        observation = Assertion(("s","y","no"),("2",),"mapped observation")
        r = rule("r", [("x","yes")],("requires:y","yes"),"r")
        report = evaluate(task,[assertion],[observation],[r],self.refs,self.root)
        self.assertEqual(report["audit"]["findings"][0]["status"],"mismatch")
        self.assertEqual(report["semantic_validity"],"NOT_EVALUATED")

    def test_unknown_ref(self):
        a = Assertion(("s","x","yes"),("missing",),"a")
        with self.assertRaises(ContractError):
            evaluate(Task("t","request","audit"),[a],[],[],self.refs,self.root)

    def test_unresolved_task(self):
        report = evaluate(Task("t","request","audit",unresolved=("scope",)),[],[],[],[],self.root)
        self.assertEqual(report["status"],"NEEDS_STRUCTURING")

class ScopeWorkflowTests(unittest.TestCase):
    def test_scope(self):
        r = {"requires":{"x":[True]}}
        self.assertEqual(match(r,{"x":True}), ("MATCH",[]))
        self.assertEqual(match(r,{"x":1}), ("NO_MATCH",["x"]))
        self.assertEqual(match(r,{}), ("UNKNOWN",["x"]))

    def test_workflow(self):
        stages = [{"id":"b","requires":["a"],"handler":"b"},{"id":"a","requires":[],"handler":"a"}]
        trace = execute(stages,{"x":1},{"a":lambda i:i["inputs"]["x"],"b":lambda i:2*i["dependencies"]["a"]})
        self.assertEqual([x["stage"] for x in trace], ["a","b"])
        self.assertEqual(trace[1]["output"], 2)

    def test_cycle(self):
        with self.assertRaises(ContractError):
            order([{"id":"a","requires":["a"],"handler":"a"}])

if __name__ == "__main__":
    unittest.main()
