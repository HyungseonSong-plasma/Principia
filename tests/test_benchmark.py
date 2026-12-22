import unittest
from copy import deepcopy
from principia import seal_manifest,project_audit,prediction_receipt,score,compare
from principia.identity import ContractError

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        checks=[{"id":str(i),"domain":"one" if i<4 else "two","case":"test","subject":"s"+str(i),"property":"p","expected":"v"} for i in range(7)]
        self.labels=[{"id":str(i),"truth":t} for i,t in enumerate(["defect","defect","defect","clean","clean","unknown","unknown"])]
        self.manifest=seal_manifest("test",checks,self.labels,"synthetic evaluation")
    def receipt(self,states):
        return prediction_receipt(self.manifest,"test engine",[{"id":str(i),"status":s} for i,s in enumerate(states)])
    def test_scoring_keeps_unknowns_separate(self):
        result=score(self.manifest,self.labels,self.receipt(["mismatch","pass","unobserved","mismatch","pass","mismatch"]))
        m=result["overall"]
        self.assertEqual((m["true_positive"],m["false_positive"],m["true_negative"],m["false_clear"],m["defect_unresolved"]),(1,1,1,1,1))
        self.assertEqual(m["recall"],1/3)
        self.assertEqual(m["precision"],1/2)
        self.assertEqual(m["unknown_flagged"],1)
        self.assertEqual(m["unknown_unresolved"],1)
        self.assertEqual(m["not_checked"],1)
    def test_empty_prediction_roster_is_not_clear(self):
        m=score(self.manifest,self.labels,self.receipt([]))["overall"]
        self.assertEqual(m["missed_defects"],3)
        self.assertEqual(m["known_coverage"],0)
        self.assertIsNone(m["precision"])
    def test_tampered_labels_rejected(self):
        labels=deepcopy(self.labels); labels[0]["truth"]="clean"
        with self.assertRaisesRegex(ContractError,"label pin"):
            score(self.manifest,labels,self.receipt([]))
    def test_tampered_predictions_rejected(self):
        r=self.receipt(["mismatch"]);r["predictions"][0]["status"]="pass"
        with self.assertRaisesRegex(ContractError,"receipt changed"):
            score(self.manifest,self.labels,r)
    def test_extraneous_predictions_rejected(self):
        with self.assertRaises(ContractError):
            prediction_receipt(self.manifest,"test",[{"id":"unseen","status":"pass"}])
    def test_projection_marks_unobserved_and_not_checked(self):
        r={"requirements":[{"subject":"s0","property":"p","expected":"v","status":"unobserved"},
                           {"subject":"outside","property":"p","expected":"v","status":"pass"}]}
        p=project_audit(self.manifest,"one","test",r)
        self.assertEqual(p["predictions"][0]["status"],"unobserved")
        self.assertEqual(p["predictions"][1]["status"],"not_checked")
        self.assertEqual(p["unscored_requirements"],[["outside","p","v"]])
    def test_comparison(self):
        r=compare(self.manifest,self.labels,self.receipt([]),self.receipt(["mismatch","mismatch","mismatch","pass","pass"]))
        self.assertEqual(r["delta"]["true_positive"],3)
        self.assertEqual(r["delta"]["missed_defects"],-3)
        self.assertEqual(r["user_review_reduction"],"NOT_MEASURED")
    def test_duplicate_check_rejected(self):
        checks=deepcopy(self.manifest["checks"])
        checks[1].update({k:checks[0][k] for k in ("case","subject","property","expected","domain")})
        with self.assertRaisesRegex(ContractError,"duplicate check slot"):
            seal_manifest("new",checks,self.labels,"test")
