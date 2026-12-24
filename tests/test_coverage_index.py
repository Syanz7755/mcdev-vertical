"""The sample registry cannot transfer a verdict across samples or versions."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.coverage_index import query


class CoverageTest(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "docs/templates/coverage.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.sample = self.data["samples"][0]
        self.parent = self.data["families"][0]
        self.data["families"].append(dict(id="leaf", parent=self.parent["id"], rationale="subgroup"))
        self.sample["family"] = "leaf"

    def accept(self):
        self.sample["status"] = "done"
        self.data["candidate_sha256"] = "a" * 64
        self.data["evidence"].append(dict(sample_id=self.sample["id"], decision="accepted",
            reviewer="independent", ref="receipt.json", sha256="e" * 64,
            candidate_sha256="a" * 64, question="q", round="1",
            input_sha256="b" * 64, output_sha256="c" * 64))

    def test_exact_filters_and_source_merge(self):
        self.data["sources"].append(dict(self.data["sources"][0], id="G01"))
        self.sample["source_ids"].append("G01")
        self.assertEqual(len(query(self.data, sku="G01", family="leaf", status="undone")["matches"]), 1)
        self.assertFalse(query(self.data, family=self.parent["id"])["matches"])
        self.assertFalse(query(self.data, mc="MC-other")["matches"])

    def test_reject_cycle_and_missing_reference_even_when_filtered(self):
        self.parent["parent"] = "leaf"
        with self.assertRaises(ValueError):
            query(self.data, mc="MC-other")
        self.parent["parent"] = None
        self.sample["source_ids"].append("missing")
        with self.assertRaises(ValueError):
            query(self.data)

    def test_no_parent_credit_or_relabelled_evidence(self):
        self.accept()
        self.data["samples"].append(dict(self.sample, id="other", family=self.parent["id"]))
        self.data["evidence"].append(dict(self.data["evidence"][0], sample_id="other"))
        with self.assertRaisesRegex(ValueError, "repeated source"):
            query(self.data)
        self.data["samples"][1]["instance"] = "renamed"
        with self.assertRaisesRegex(ValueError, "duplicated test"):
            query(self.data)

    def test_review_required_for_exclusion(self):
        self.sample["status"] = "non-existing"
        with self.assertRaises(ValueError):
            query(self.data)
        self.data["evidence"].append(dict(sample_id=self.sample["id"], decision="excluded",
            reviewer="independent", ref="review.json", sha256="d" * 64, clause="scope"))
        self.assertEqual(len(query(self.data, status="non-existing")["matches"]), 1)

    def test_done_requires_current_candidate_and_no_unresolved_verdict(self):
        self.sample["status"] = "done"
        with self.assertRaises(ValueError):
            query(self.data)
        self.accept()
        self.assertEqual(len(query(self.data, status="done")["matches"]), 1)
        stale = deepcopy(self.data)
        stale["candidate_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "wrong version"):
            query(stale)
        self.data["evidence"].append(dict(self.data["evidence"][0], decision="failed"))
        with self.assertRaisesRegex(ValueError, "conflicting review"):
            query(self.data)

    def test_combination_cannot_drop_a_condition(self):
        self.data["variants"][0]["combinations"][0]["conditions"] = ["left", "right"]
        self.sample["conditions"] = ["left"]
        with self.assertRaisesRegex(ValueError, "unlisted"):
            query(self.data)
        self.sample["conditions"] = ["right", "left"]
        self.assertEqual(len(query(self.data)["matches"]), 1)
