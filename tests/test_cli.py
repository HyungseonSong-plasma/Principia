import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout,redirect_stderr
from pathlib import Path
from principia.cli import main
from principia import SCHEMA,RULEPACK_SCHEMA,seal_manifest,prediction_receipt
from principia.identity import canonical

class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def write(self,name,data):
        p=self.root/name;p.write_text(canonical(data));return str(p)
    def audit_args(self):
        packet={"schema":SCHEMA,"task":{"id":"demo","request":"Review."},
                "clauses":[{"id":"g","kind":"goal","span":[0,7],"text":"Review.","intent":"inspect claim",
                            "fact_ids":[],"requirement_ids":["r"]}],
                "facts":[],"observations":[],"evidence":[],
                "requirements":[{"id":"r","triple":["claim","citation","present"],"strength":"hard","clause_ids":["g"],"interpretation":"declared check"}]}
        pack={"schema":RULEPACK_SCHEMA,"id":"r","version":"1","rules":[]}
        return ["audit","--packet",self.write("packet.json",packet),
                "--rules",self.write("rules.json",pack),"--context",self.write("context.json",{}),"--root",str(self.root)]
    def test_report_generated_not_pass(self):
        out=io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(self.audit_args()),0)
        self.assertEqual(json.loads(out.getvalue())["status"],"HARD_REQUIREMENTS_UNRESOLVED")
    def test_no_overwrite(self):
        dest=self.root/"report.json"
        args=self.audit_args()+["--out",str(dest)]
        self.assertEqual(main(args),0)
        original=dest.read_bytes()
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(args),2)
        self.assertEqual(dest.read_bytes(),original)
    def test_score_and_compare(self):
        checks=[{"id":"x","domain":"d","case":"c","subject":"s","property":"p","expected":"yes"}]
        labels=[{"id":"x","truth":"defect"}]
        manifest=seal_manifest("demo",checks,labels,"synthetic")
        a=prediction_receipt(manifest,"a",[])
        b=prediction_receipt(manifest,"b",[{"id":"x","status":"mismatch"}])
        common=["--manifest",self.write("m.json",manifest),"--labels",self.write("l.json",labels)]
        out=io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["score",*common,"--predictions",self.write("b.json",b)]),0)
        self.assertEqual(json.loads(out.getvalue())["overall"]["recall"],1)
        out=io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["compare",*common,"--baseline",self.write("a.json",a),"--candidate",str(self.root/"b.json")]),0)
        self.assertEqual(json.loads(out.getvalue())["delta"]["true_positive"],1)
    def test_invalid_file(self):
        args=self.audit_args()
        (self.root/"packet.json").write_text("not JSON")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(args),2)

if __name__=="__main__":unittest.main()
