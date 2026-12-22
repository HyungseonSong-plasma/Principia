import unittest
from principia import rule,infer,compose_rules
from principia.scope import match

class CompatibilityTests(unittest.TestCase):
    def test_caller_rule_order_preserves_first_proof(self):
        z=rule("z",[("x","yes")],("principle","p"),"first")
        a=rule("a",[("x","yes")],("principle","p"),"second")
        facts=[("s","x","yes")]
        self.assertEqual(infer(facts,[z,a])[1][("s","principle","p")]["rule"],"a")
        self.assertEqual(infer(facts,[z,a],rule_order="declared")[1][("s","principle","p")]["rule"],"z")
    def test_scope_preserves_legacy_order_explicitly(self):
        r={"requires":{"z":[1],"a":[2]}}
        self.assertEqual(match(r,{}),("UNKNOWN",["a","z"]))
        self.assertEqual(match(r,{},field_order="declared"),("UNKNOWN",["z","a"]))
    def test_composition_order(self):
        z=rule("z",[("x","yes")],("principle","p"),"z")
        a=rule("a",[("y","yes")],("principle","p"),"a")
        c=rule("c",[("principle","p")],("requires:w","yes"),"c")
        self.assertEqual(compose_rules([z,a,c],rule_order="declared")[0]["id"],"z+c")
