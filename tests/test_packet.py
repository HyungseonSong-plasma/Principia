import unittest
import tempfile
from copy import deepcopy
from pathlib import Path
from principia import (SCHEMA, validate_packet, read_packet, write_packet, packet_digest,
                       evaluate_packet, rule, prepare_rules, RULEPACK_SCHEMA, evaluate_scoped_packet)
from principia.identity import digest, sha_bytes, ContractError

def make_packet(words, subject, property, expected):
    # Construct exact, independently authored synthetic fixtures for two domains.
    text = " ".join(words)
    start = len(words[0])+1
    return {"schema":SCHEMA, "task":{"id":"fixture","request":text},
            "clauses":[{"id":"g","kind":"goal","span":[0,len(words[0])],"text":words[0],
                        "intent":"requested outcome","fact_ids":[],"requirement_ids":["r"]},
                       {"id":"c","kind":"constraint","span":[start,len(text)],"text":words[1],
                        "intent":"explicit constraint","fact_ids":[],"requirement_ids":["r"]}],
            "facts":[],"observations":[],"evidence":[],
            "requirements":[{"id":"r","triple":[subject,property,expected],"strength":"hard",
                             "clause_ids":["g","c"],"interpretation":"caller verified mapping not implied"}]}

class PacketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.packet = make_packet(["보호된 편집 화면", "삭제 전 확인"], "delete","confirmation","present")

    def attach(self, packet, name, value, category="observations", id="obs", triple=None):
        raw = ('{"value":"%s"}' % value).encode()
        (self.root/name).write_bytes(raw)
        eid = "e-"+id
        packet["evidence"].append({"id":eid,"path":name,"source_sha256":sha_bytes(raw),
                                   "pointer":["value"],"value_sha256":digest(value),
                                   "lineage":name,"limit":"synthetic"})
        packet[category].append({"id":id,"triple":triple or ["delete","confirmation",value],
                                "evidence_ids":[eid],"interpretation":"interpreted from source"})
    def test_valid_roundtrip(self):
        data=write_packet(self.packet)
        self.assertEqual(read_packet(data),self.packet)
        self.assertEqual(packet_digest(read_packet(data)),packet_digest(self.packet))

    def test_missing_requirement(self):
        self.packet["clauses"][1]["requirement_ids"]=[]
        with self.assertRaisesRegex(ContractError,"missing requirement"):
            validate_packet(self.packet)

    def test_partial_text(self):
        self.packet["task"]["request"]+=" 금지"
        with self.assertRaisesRegex(ContractError,"unmapped original"):
            validate_packet(self.packet)

    def test_overlap(self):
        self.packet["clauses"][1]["span"]=[0,len(self.packet["task"]["request"])]
        self.packet["clauses"][1]["text"]=self.packet["task"]["request"]
        with self.assertRaisesRegex(ContractError,"overlapping"):
            validate_packet(self.packet)

    def test_span_mismatch(self):
        self.packet["clauses"][0]["text"]="changed"
        with self.assertRaisesRegex(ContractError,"differs"):
            validate_packet(self.packet)

    def test_constraint_downgrade(self):
        self.packet["requirements"][0]["strength"]="preference"
        with self.assertRaisesRegex(ContractError,"strength mismatch"):
            validate_packet(self.packet)

    def test_asymmetric_link(self):
        self.packet["requirements"][0]["clause_ids"]=["g"]
        with self.assertRaisesRegex(ContractError,"asymmetric"):
            validate_packet(self.packet)

    def test_unknown_gate(self):
        c=self.packet["clauses"][1]
        c.update(kind="unknown",intent="negation unclear",requirement_ids=[])
        self.packet["requirements"][0]["clause_ids"]=["g"]
        report=evaluate_packet(self.packet,[],self.root)
        self.assertEqual(report["status"],"NEEDS_STRUCTURING")
        self.assertEqual(report["unresolved"],["c"])
        self.assertEqual(report["requirements"],[])

    def test_unobserved(self):
        report=evaluate_packet(self.packet,[],self.root)
        self.assertEqual(report["status"],"HARD_REQUIREMENTS_UNRESOLVED")
        self.assertEqual(report["requirements"][0]["status"],"unobserved")

    def test_observed_mismatch(self):
        self.attach(self.packet,"actual.json","absent")
        report=evaluate_packet(self.packet,[],self.root)
        self.assertEqual(report["findings"][0]["status"],"mismatch")
        self.assertEqual(report["findings"][0]["observation_ids"],["obs"])

    def test_observed_pass(self):
        self.attach(self.packet,"actual.json","present")
        report=evaluate_packet(self.packet,[],self.root)
        self.assertEqual(report["status"],"DECLARED_HARD_CHECKS_PASS")
        self.assertEqual(report["semantic_validity"],"NOT_EVALUATED")

    def test_derived_explicit_conflict(self):
        self.attach(self.packet,"facts.json","yes",category="facts",id="f",
                    triple=["delete","configured","yes"])
        self.attach(self.packet,"actual.json","present")
        r=rule("conflict",[("configured","yes")],("requires:confirmation","absent"),"fixture")
        report=evaluate_packet(self.packet,[r],self.root)
        self.assertEqual({x["status"] for x in report["findings"]},{"requirement_conflict"})

    def test_observation_conflict(self):
        self.attach(self.packet,"actual1.json","present",id="x")
        self.attach(self.packet,"actual2.json","absent",id="y")
        self.assertEqual(evaluate_packet(self.packet,[],self.root)["findings"][0]["status"],"observation_conflict")

    def test_same_bytes_no_self_certification(self):
        self.attach(self.packet,"fact.json","present",category="facts",id="f")
        self.attach(self.packet,"actual.json","present")
        with self.assertRaisesRegex(ContractError,"same source bytes"):
            evaluate_packet(self.packet,[],self.root)

    def test_two_domains(self):
        p=make_packet(["Review technical report.","Cite quantitative claim."],"claim","citation","present")
        self.attach(p,"document.json","present",triple=["claim","citation","present"])
        self.assertEqual(evaluate_packet(p,[],self.root)["status"],"DECLARED_HARD_CHECKS_PASS")
        self.assertEqual(evaluate_packet(self.packet,[],self.root)["status"],"HARD_REQUIREMENTS_UNRESOLVED")

    def test_preference_distinct(self):
        p=self.packet
        p["task"]["request"]+=" 색상 선호"
        start=len(p["task"]["request"])-len("색상 선호")
        p["clauses"].append({"id":"p","kind":"preference","span":[start,len(p["task"]["request"])],"text":"색상 선호",
                             "intent":"preference","fact_ids":[],"requirement_ids":["pr"]})
        p["requirements"].append({"id":"pr","triple":["delete","color","blue"],"strength":"preference",
                                  "clause_ids":["p"],"interpretation":"preference mapping"})
        self.attach(p,"actual.json","present")
        report=evaluate_packet(p,[],self.root)
        self.assertEqual(report["status"],"DECLARED_HARD_CHECKS_PASS")
        self.assertEqual(report["findings"][0]["strength"],"preference")

class RulePackTests(unittest.TestCase):
    def test_scope_and_activation(self):
        r={"id":"active","premises":[["?subject","operation","irreversible"]],
           "conclusion":["?subject","requires:confirmation","present"],"rationale":"declared",
           "state":"active","requires":{"kind":["interface"]},"basis":["declared contract"]}
        other={**deepcopy(r),"id":"candidate","state":"candidate"}
        pack={"schema":RULEPACK_SCHEMA,"id":"pack","version":"1","rules":[r,other]}
        active,report=prepare_rules(pack,{"kind":"interface"})
        self.assertEqual([x.id for x in active],["active"])
        self.assertEqual(len(prepare_rules(pack,{})[0]),0)
        self.assertEqual(len(prepare_rules(pack,{"kind":"document"})[0]),0)
        self.assertEqual(report["decisions"][1]["selected"],False)
    def test_unknown_active_scope_blocks_audit(self):
        p=make_packet(["Review document.","Cite claims."],"claim","citation","present")
        r={"id":"active","premises":[["?subject","claim","external"]],
           "conclusion":["?subject","requires:citation","present"],"rationale":"declared",
           "state":"active","requires":{"kind":["document"]},"basis":["declared contract"]}
        pack={"schema":RULEPACK_SCHEMA,"id":"pack","version":"1","rules":[r]}
        self.assertEqual(evaluate_scoped_packet(p,pack,{},Path("."))["status"],"NEEDS_SCOPE_CONTEXT")
        report=evaluate_scoped_packet(p,pack,{"kind":"document"},Path("."))
        self.assertEqual(report["status"],"HARD_REQUIREMENTS_UNRESOLVED")
        self.assertEqual(report["rule_selection"]["active_sha256"],report["rules_sha256"])

    def test_rulepack_invalid_state(self):
        p={"schema":RULEPACK_SCHEMA,"id":"x","version":"1","rules":[{"id":"r","premises":[["s","p","v"]],
            "conclusion":["s","q","v"],"rationale":"r","state":"unrecognized","requires":{},"basis":["test"]}]}
        with self.assertRaises(ContractError):
            prepare_rules(p,{})

if __name__=="__main__":
    unittest.main()
