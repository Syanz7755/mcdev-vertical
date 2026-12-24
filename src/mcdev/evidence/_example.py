"""Deterministic synthetic records only. No filesystem access."""
from hashlib import sha256
import json

from . import _verify

MC = "MC-99"
LEDGER = "coordinator/verified-A16.json"
REPORT = MC + "/report.json"
RECEIPT = MC + "/receipt.json"


def fixture(*, report_name=REPORT):
    files = {}

    def put(key, data):
        raw = json.dumps(data, sort_keys=True).encode("ascii")
        files[key] = raw
        return sha256(raw).hexdigest()

    solver = put(MC + "/src/vertical.py", 0)
    version = put(MC + "/version.json", {"mc": MC})
    decision = {"sha256": solver}
    decision_sha = put("coordinator/" + MC + "/decision.json", decision)
    replay = put(f"coordinator/{MC}/{solver[:16]}/replay.json",
                 {"mc": MC, "entry": solver, "version": version})
    artifacts = {report_name: put(REPORT, {"synthetic": 1}),
                 MC + "/result.json": put(MC + "/result.json", {"synthetic": 2})}
    receipt = put(RECEIPT, {"mc": MC, "solver": solver, "pending_B": ["synthetic review"],
                            "artifacts": artifacts})
    signature = put(f"coordinator/A-{MC}.json", dict(
        mc=MC, solver=solver, level="A", version=version, decision=decision,
        receipt=receipt, decision_sha256=decision_sha, replay=replay, publish=False, B=False))
    pin = put(LEDGER, {"members": {MC: {"stage": "A", "signature": signature}}})
    return files, pin


def run():
    files, pin = fixture()

    def read(key, keep):
        data = files[key]
        return sha256(data).hexdigest(), data if keep else None

    def probe():
        return _verify(lambda: read, MC, pin, LEDGER, False)

    original = probe()
    files[REPORT] = b'{"synthetic": 3}'
    changed = probe()
    files[RECEIPT] = b'{}'
    replaced = probe()
    passed = (original["ok"] and changed["summary_accepted"] and
              changed["nested_match"] is False and not changed["ok"] and
              not replaced["summary_accepted"] and replaced["nested_match"] is None)
    return dict(ok=passed, original=original, only_artifact_changed=changed,
                receipt_also_changed=replaced)
