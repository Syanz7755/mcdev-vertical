import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from mcdev.cli import main, interview
from mcdev.planning import plan
from mcdev.planning import parse, resource
from mcdev.rules import preview, BLOCK
from mcdev.demo import demo

class Policy(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/"src/mcdev/resources"
        self.sample=parse((root/"answers.example.json").read_text(encoding="utf8"))
        self.snapshot=root/"project.example.json"
        self.answers=self.sample["answers"]

    def check(self):
        return plan({},self.sample,self.snapshot)

    def test_complete_offline(self):
        self.assertIn("snapshot",plan({},self.sample)["missing"])
        cfg=self.check()
        self.assertTrue(cfg["preview_complete"])
        self.assertFalse(cfg["execution_authorized"])
        self.assertFalse(cfg["answers"]["budget.cap_minor"]["confirmed"])
        self.assertEqual(cfg["changed_files"],[])

    def test_sources(self):
        self.assertEqual(len(resource("defaults")),7)
        self.assertEqual(len(resource("questions")),6)
        overrides={"preferences":{"execution":{"preference":"remote_if_authorized"},"questions":{"development":"both"}}}
        p=plan(overrides,self.sample,self.snapshot)
        self.assertEqual(p["preferences"]["questions.development"]["source"],"project")
        self.assertEqual(p["preferences"]["execution.preference"]["value"],"local")
        self.assertEqual(p["preferences"]["delivery.review_minutes"]["source"],"defaults")
        self.assertNotEqual(p["plan_sha256"],self.check()["plan_sha256"])
        self.assertEqual(resource("defaults")["questions"]["development"],"authored")

    def test_missing_every_field(self):
        for group,obj in self.answers.items():
            for field in list(obj):
                with self.subTest(group=group,field=field):
                    val=obj.pop(field)
                    cfg=self.check()
                    self.assertIn(group+"."+field,cfg["missing"])
                    self.assertFalse(cfg["preview_complete"])
                    obj[field]=val

    def test_invalid(self):
        for group,field,value in [
            ("roles","reviewer","builder"),("permissions","write",["../escape"]),
            ("permissions","outbound",["private"]),("permissions","outbound",["other"]),
            ("budget","cap_minor",True),("budget","deadline","2020-01-01T00:00:00+00:00"),
            ("budget","deadline","2099-01-01T00:00:00"),("budget","reserve_minor",10),
            ("resources","requests",1),("models","developer","unknown"),
            ("task","level","B"),("roles","subagents",1),("models","allow",["m"])]:
            with self.subTest(group=group,field=field):
                obj=self.answers[group]
                old,obj[field]=obj[field],value
                self.assertTrue(self.check()["conflicts"])
                obj[field]=old
        self.answers["task"]["targets"][0]["start_version"]="2"
        self.assertTrue(self.check()["conflicts"])

    def test_unsafe_overrides(self):
        for bad in [{"permissions":{}},{"preferences":{"delivery":{"publish_default":True}}}]:
            with self.assertRaises(ValueError):
                plan(bad,self.sample)
        with self.assertRaises(ValueError):
            parse('{"batch":"a","batch":"b"}')

    def test_snapshot_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"copy"
            shutil.copytree(self.snapshot.parent,folder)
            self.snapshot=folder/self.snapshot.name
            (folder/"example/start.py").write_text("changed",encoding="utf8")
            with self.assertRaises(ValueError):
                self.check()

    def test_conversation_same_as_file(self):
        values=["toy-only"]+[json.dumps(self.answers[k]) for k in resource("questions")]
        with patch("builtins.input",side_effect=values),contextlib.redirect_stderr(io.StringIO()):
            provided=interview({})
        self.assertEqual(provided["answers"],self.answers)
        self.assertTrue(plan({},provided,self.snapshot)["preview_complete"])

    def test_no_dispatch(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc=main(["run","--snapshot",str(self.snapshot),"--session",str(self.snapshot.parent/"answers.example.json")])
        self.assertEqual(rc,3)
        self.assertFalse(json.loads(out.getvalue())["execution_authorized"])

    def test_init_preview(self):
        self.assertIn("BEGIN",preview("original\n")["diff"])
        self.assertFalse(preview("original\n"+BLOCK)["diff"])
        self.assertIn("-<!--",preview(BLOCK,True)["diff"])
        self.assertFalse(preview("",True)["diff"])
        with self.assertRaises(ValueError):
            preview(BLOCK+BLOCK)

    def test_demo_unchanged(self):
        self.assertEqual(demo()["rows"][1]["after"],"ValueError")
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            target=Path(tmp)/"test.html"
            self.assertEqual(main(["demo","--report",str(target)]),0)
            saved=target.read_bytes()
            self.assertNotEqual(main(["demo","--report",str(target)]),0)
            self.assertEqual(saved,target.read_bytes())
