import csv
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from duemap.model import Task,FIELDS
from duemap.store import Store
from duemap.report import write_report
from duemap.planner import work_plan
from test_model import task
from test_planner import NOW

ROOT=Path(__file__).resolve().parents[1]
class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.store=Store(self.root/"data.db")
    def csv(self,tasks):
        path=self.root/"input.csv"
        with path.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(tasks)
        return path
    def test_import_idempotent_preserves_done(self):
        p=self.csv([task().fields()]);self.assertEqual(self.store.import_csv(p),(1,0))
        self.store.update("t",done=True)
        self.assertEqual(self.store.import_csv(p),(0,1));self.assertTrue(self.store.list()[0].done)
    def test_conflicting_import_rolls_back(self):
        self.store.add(task())
        p=self.csv([task("new").fields(),task(minutes=61).fields()])
        with self.assertRaisesRegex(ValueError,"conflicting"):self.store.import_csv(p)
        self.assertEqual([t.id for t in self.store.list()],["t"])
    def test_bad_csv_cannot_partially_import(self):
        p=self.csv([task("new").fields(),{**task().fields(),"minutes":"oops"}])
        with self.assertRaisesRegex(ValueError,"line 3"):self.store.import_csv(p)
        self.assertEqual(self.store.list(),[])
    def test_duplicate_rows_rejected(self):
        p=self.csv([task().fields(),task().fields()])
        with self.assertRaisesRegex(ValueError,"duplicate"):self.store.import_csv(p)
    def test_edit_and_reopen(self):
        self.store.add(task(done=True))
        self.store.update("t",kind="unknown",due="",zone="")
        self.assertTrue(self.store.list()[0].done)
        self.store.update("t",done=False);self.assertEqual(self.store.list()[0].kind,"unknown")
        self.assertFalse(self.store.list()[0].done)
    def test_sql_metacharacters_in_title(self):
        t=task().edited(title="Bob's <draft>; DROP TABLE tasks")
        self.store.add(t);self.assertEqual(self.store.list()[0].title,t.title)

class ReportAndCLITests(unittest.TestCase):
    def test_html_escapes_and_svg_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            t=task().edited(title='<script>alert("x")</script>')
            data=work_plan([t],NOW)
            write_report(data,out)
            self.assertNotIn("<script>",(out/"plan.html").read_text())
            ET.parse(out/"plan.svg")
    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            db=path/"demo.db";out=path/"demo"
            def cli(*args,check=True):
                return subprocess.run([sys.executable,"-m","duemap","--db",str(db),*args],cwd=ROOT,text=True,capture_output=True,check=check)
            self.assertIn("Imported 8",cli("import","examples/tasks.csv").stdout)
            self.assertIn("unchanged 8",cli("import","examples/tasks.csv").stdout)
            cli("plan","--now","2027-02-01T17:30:00+05:30","--daily-minutes","90","--skip-weekends","--out",str(out))
            data=json.loads((out/"plan.json").read_text())
            self.assertEqual(data["totals"],dict(planned_minutes=450,available_minutes=450,at_risk=2,verify=2,overdue=1))
            self.assertTrue((out/"plan.html").exists())
            cli("done","lab-prep");self.assertIn("lab-prep",cli("list","--now","2027-02-01T17:30:00+05:30").stdout)
            self.assertIn("done",cli("list","--now","2027-02-01T17:30:00+05:30").stdout)
            self.assertNotEqual(cli("done","missing",check=False).returncode,0)
