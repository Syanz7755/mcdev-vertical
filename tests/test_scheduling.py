"""Synthetic, offline scheduling checks. No provider access is needed."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
import unittest

from mcdev.scheduling import Denied, Ledger, Limits, Ticket, demo


def digest(text):
    return sha256(text.encode()).hexdigest()


def reviewed(*tickets):
    return {task.job_id: task.fingerprint() for task in tickets}


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.grant = Limits(3, 2, 3, 30, ("model-a", "model-b"))
        self.db = Ledger(self.grant)
        self.addCleanup(self.db.close)
        self.task = Ticket("job", "model-a", b"final-bytes", 2, 1, 8, "group")
        self.left = replace(self.task, job_id="left", pair_id="pair", arm="baseline",
                            question_sha256=digest("task"), environment_sha256=digest("image"),
                            reporter="v1", write_domain="left")
        self.right = replace(self.left, job_id="right", arm="candidate", write_domain="right")

    def reserve(self, *items):
        return self.db.reserve(items, reviewed(*items))

    def test_offline_demo(self):
        result = json.loads(json.dumps(demo()))
        self.assertTrue(result["ok"])
        self.assertEqual(result["mode"], "offline")
        self.assertEqual(result["final"]["reserved_fen"], 0)

    def test_final_bytes_and_metadata_are_bound(self):
        for kwargs in (dict(payload=b"edited"), dict(model="model-b"), dict(reserve_fen=1),
                       dict(write_domain="other"), dict(api_slots=0)):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(Denied, "review"):
                self.db.reserve([replace(self.task, **kwargs)], reviewed(self.task))
        self.assertEqual(self.db.snapshot()["states"], {})

    def test_invalid_or_disallowed(self):
        for kwargs in (dict(model="not-approved"), dict(sessions=True), dict(api_slots=-1),
                       dict(payload=b""), dict(reserve_fen=1.5), dict(write_domain="")):
            with self.subTest(kwargs=kwargs), self.assertRaises(Denied):
                self.reserve(replace(self.task, **kwargs))

    def test_distinct_limits(self):
        for kwargs, reason in ((dict(sessions=3), "per-box"), (dict(api_slots=4), "API"),
                               (dict(reserve_fen=31), "budget")):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(Denied, reason):
                self.reserve(replace(self.task, **kwargs))
        self.reserve(self.left, self.right)
        self.reserve(replace(self.task, api_slots=0))
        with self.assertRaisesRegex(Denied, "sandbox"):
            self.reserve(replace(self.task, job_id="another", write_domain="another"))
        snapshot = self.db.snapshot()
        self.assertEqual((snapshot["sandboxes"], snapshot["sessions"],
                          snapshot["api_inflight_reserved"]), (3, 6, 2))

    def test_single_pair_arm_refused(self):
        with self.assertRaisesRegex(Denied, "partial"):
            self.reserve(self.left)

    def test_pair_controls(self):
        for kwargs in (dict(model="model-b"), dict(question_sha256=digest("other")),
                       dict(reporter="v2"), dict(environment_sha256=digest("other")),
                       dict(pair_id="different"), dict(sessions=1), dict(api_slots=2)):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(Denied, "pair"):
                self.reserve(self.left, replace(self.right, **kwargs))
        self.assertEqual(self.db.snapshot()["sandboxes"], 0)

    def test_second_arm_failure_rolls_back_first(self):
        with self.assertRaisesRegex(Denied, "write conflict"):
            self.reserve(self.left, replace(self.right, write_domain="LEFT"))
        self.assertEqual(self.db.snapshot()["reserved_fen"], 0)
        self.assertEqual(self.reserve(self.left, self.right), ["left", "right"])

    def test_duplicate_and_domain(self):
        self.reserve(self.task)
        with self.assertRaisesRegex(Denied, "duplicate"):
            self.reserve(self.task)
        with self.assertRaisesRegex(Denied, "conflict"):
            self.reserve(replace(self.task, job_id="other", write_domain="GROUP"))

    def test_race_budget_reserved_once(self):
        def attempt(n):
            try:
                self.reserve(replace(self.task, job_id=f"session-{n}",
                                     write_domain=f"domain-{n}", reserve_fen=20))
                return True
            except Denied:
                return False
        with ThreadPoolExecutor(max_workers=4) as executor:
            self.assertEqual(sum(executor.map(attempt, range(16))), 1)
        self.assertEqual(self.db.snapshot()["free_fen"], 10)

    def test_unknown_retains_reservation(self):
        self.reserve(self.task)
        self.assertEqual(self.db.reconcile("job", "timeout"), "inspect")
        self.assertEqual(self.db.snapshot()["reserved_fen"], 8)
        with self.assertRaisesRegex(Denied, "duplicate"):
            self.reserve(self.task)
        with self.assertRaisesRegex(Denied, "budget"):
            self.reserve(replace(self.task, job_id="next", write_domain="next", reserve_fen=23))
        self.assertEqual(self.db.reconcile("job", "running", remote_id="original"), "observe")
        with self.assertRaisesRegex(Denied, "identity"):
            self.db.reconcile("job", "completed", remote_id="another")

    def test_both_arms_cannot_claim_the_same_box(self):
        self.reserve(self.left, self.right)
        self.db.reconcile("left", "running", remote_id="box")
        with self.assertRaisesRegex(Denied, "bound"):
            self.db.reconcile("right", "running", remote_id="box")

    def test_collect_before_close_and_idempotent_receipt(self):
        self.reserve(self.task)
        observe = self.db.reconcile
        self.assertEqual(observe("job", "failed", remote_id="box", actual_fen=5), "collect")
        self.assertEqual(self.db.snapshot()["reserved_fen"], 8)
        end = dict(remote_id="box", manifest_sha256=digest("logs"), actual_fen=5)
        self.assertEqual(observe("job", "failed", **end), "closed")
        self.assertEqual(observe("job", "failed", **end), "closed")
        self.assertEqual(self.db.snapshot()["free_fen"], 25)
        with self.assertRaisesRegex(Denied, "terminal"):
            observe("job", "completed", **end)
        with self.assertRaisesRegex(Denied, "duplicate"):
            self.reserve(self.task)

    def test_overrun_preserved(self):
        self.reserve(self.task)
        self.db.reconcile("job", "completed", remote_id="box",
                          manifest_sha256=digest("out"), actual_fen=35)
        self.assertEqual(self.db.snapshot()["free_fen"], -5)
        with self.assertRaisesRegex(Denied, "budget"):
            self.reserve(replace(self.task, job_id="next"))

    def test_cost_before_collection_is_held(self):
        self.reserve(self.task)
        see = self.db.reconcile
        self.assertEqual(see("job", "completed", remote_id="box", actual_fen=32), "collect")
        self.assertEqual(self.db.snapshot()["free_fen"], -2)
        self.assertEqual(see("job", "running", remote_id="box"), "inspect")
        with self.assertRaisesRegex(Denied, "cost receipt"):
            see("job", "completed", remote_id="box", actual_fen=1)
        self.assertEqual(see("job", "completed", remote_id="box",
                             manifest_sha256=digest("arrived")), "closed")
        self.assertEqual(self.db.snapshot()["spent_fen"], 32)


if __name__ == "__main__":
    unittest.main()
