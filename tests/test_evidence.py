"""Standalone acceptance checks against temporary synthetic data."""
from hashlib import sha256
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from mcdev.evidence import demo, verify
from mcdev.evidence._example import fixture, LEDGER, MC, RECEIPT, REPORT


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.install()

    def install(self, **kwargs):
        files, self.pin = fixture(**kwargs)
        for name, data in files.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    def check(self, **options):
        return verify(self.root, MC, ledger_sha256=self.pin, **options)

    def snapshot(self):
        return {f.relative_to(self.root): (f.read_bytes(), f.stat().st_mtime_ns)
                for f in self.root.rglob("*") if f.is_file()}

    def test_demo_in_memory(self):
        result = json.loads(json.dumps(demo()))
        self.assertTrue(result["ok"])
        self.assertTrue(result["original"]["nested_match"])
        self.assertFalse(result["only_artifact_changed"]["nested_match"])
        self.assertIsNone(result["receipt_also_changed"]["nested_match"])

    def test_read_only(self):
        before = self.snapshot()
        record = self.check()
        self.assertTrue(record["ok"])
        self.assertEqual(record["pending_B"], ["synthetic review"])
        self.assertEqual(record["checked"], 2)
        self.assertEqual(self.snapshot(), before)

    def test_two_layers(self):
        (self.root / REPORT).write_bytes(b"changed report")
        summary = self.check(summary_only=True)
        self.assertTrue(summary["summary_accepted"])
        self.assertFalse(summary["ok"])
        self.assertIsNone(summary["nested_match"])
        full = self.check()
        self.assertTrue(full["summary_accepted"])
        self.assertIs(full["nested_match"], False)
        self.assertEqual(full["errors"][0]["reason"], "digest_mismatch")
        (self.root / RECEIPT).write_bytes(b"{}")
        invalid = self.check()
        self.assertFalse(invalid["summary_accepted"])
        self.assertIsNone(invalid["nested_match"])
        self.assertEqual(invalid["pending_B"], [])

    def test_collects_multiple_errors_without_repair(self):
        (self.root / REPORT).unlink()
        (self.root / MC / "result.json").write_bytes(b"edited result")
        before = self.snapshot()
        result = self.check()
        self.assertFalse(result["ok"])
        self.assertEqual({e["reason"] for e in result["errors"]},
                         {"missing_file", "digest_mismatch"})
        self.assertEqual(self.snapshot(), before)

    def test_changed_candidate_and_ledger(self):
        self.assertFalse(self.check(expected_solver="0" * 64)["summary_accepted"])
        for name in [MC + "/version.json", MC + "/src/vertical.py",
                     f"coordinator/{MC}/decision.json", f"coordinator/A-{MC}.json", LEDGER]:
            with self.subTest(name=name):
                self.install()
                path = self.root / name
                path.write_bytes(path.read_bytes() + b"\n")
                self.assertFalse(self.check()["summary_accepted"])

    def test_rewrite_all_does_not_bypass_independent_pin(self):
        old_pin = self.pin
        self.install(report_name="MC-99/renamed.json")
        (self.root / REPORT).rename(self.root / MC / "renamed.json")
        self.assertTrue(self.check()["ok"])
        self.assertFalse(verify(self.root, MC, ledger_sha256=old_pin)["summary_accepted"])

    def test_unsafe_paths(self):
        for path in ["../x", "/tmp/x", "//share/x", r"..\x", "x//y", "./x",
                     "x/../y", "x:y", "x./y", "nul.txt", "x/LPT1", "x/ /y"]:
            with self.subTest(path=path):
                self.install(report_name=path)
                result = self.check()
                self.assertTrue(result["summary_accepted"])
                self.assertFalse(result["ok"])
                self.assertEqual(result["errors"][0]["reason"], "unsafe_path")
        self.assertFalse(self.check(ledger="../file")["summary_accepted"])
        self.assertFalse(verify(self.root, "../MC-99", ledger_sha256=self.pin)["summary_accepted"])

    def test_duplicate_keys(self):
        data = b'{"members": {}, "members": {}}'
        (self.root / LEDGER).write_bytes(data)
        result = verify(self.root, MC, ledger_sha256=sha256(data).hexdigest())
        self.assertEqual(result["errors"][0]["reason"], "duplicate_json_key")

    def test_symlink_forbidden_even_inside_root(self):
        target = self.root / REPORT
        original = self.root / "copy.json"
        target.rename(original)
        try:
            target.symlink_to(original)
        except (OSError, NotImplementedError):
            # On hosts without link privileges simulate an existing Windows
            # reparse point; do not request privileges or run shell commands.
            original.rename(target)
            real = Path.lstat

            def simulate_link(path):
                if path == target:
                    return SimpleNamespace(st_mode=stat.S_IFREG,
                                           st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return real(path)

            with patch.object(Path, "lstat", simulate_link):
                self.assertEqual(self.check()["errors"][0]["reason"], "unsafe_path")
            return
        self.assertEqual(self.check()["errors"][0]["reason"], "unsafe_path")


if __name__ == "__main__":
    unittest.main()
