import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcdev.contract import load, new_document, save, validate


class ContractTests(unittest.TestCase):
    def test_template_is_valid(self):
        path = Path(__file__).resolve().parents[1] / "docs/contracts/example-contract.json"
        self.assertTrue(validate(load(path))["valid"])

    def test_unknown_fields_and_extensions_survive_round_trip(self):
        doc = new_document(
            "qcard", "q-001", {"question": "x", "new_payload_field": {"a": 1}},
            producer={"name": "test", "version": "1"},
            extensions={"team": {"future": True}},
            future_top_level={"keep": [1, 2]},
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "contract.json"
            save(path, doc)
            loaded = load(path)
        self.assertTrue(validate(loaded)["valid"])
        self.assertEqual(loaded["future_top_level"], {"keep": [1, 2]})
        self.assertTrue(loaded["extensions"]["team"]["future"])

    def test_missing_core_is_rejected(self):
        doc = load(Path(__file__).resolve().parents[1] / "docs/contracts/example-contract.json")
        doc = copy.deepcopy(doc)
        del doc["payload"]
        report = validate(doc)
        self.assertFalse(report["valid"])
        self.assertIn("missing payload", report["errors"])

    def test_major_version_is_not_compatible(self):
        doc = load(Path(__file__).resolve().parents[1] / "docs/contracts/example-contract.json")
        doc = copy.deepcopy(doc)
        doc["schema_version"] = "2.0"
        report = validate(doc)
        self.assertFalse(report["valid"])
