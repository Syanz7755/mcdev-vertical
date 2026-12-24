"""Offline synthetic admission and reconciliation."""
from hashlib import sha256
from .ledger import Denied, Ledger, Limits, Ticket

__all__ = ["Denied", "Ledger", "Limits", "Ticket", "demo"]


def demo() -> dict:
    """Exercise fixed multi-session boxes, paired admission and missing receipts."""
    ledger = Ledger(Limits(sandboxes=2, sessions_per_box=2, api_inflight=2,
                           budget_fen=12, allowed_models=("demo-model",)))
    try:
        pair = [
            Ticket(arm, "demo-model", b"synthetic-" + arm.encode(), 2, 1, 6, arm,
                   "pair-1", arm, sha256(b"example").hexdigest(),
                   sha256(b"offline-image").hexdigest(), "demo-v1")
            for arm in ("baseline", "candidate")
        ]
        # In the synthetic demo only, simulate the independent review step.
        approved = {t.job_id: t.fingerprint() for t in pair}
        admitted = ledger.reserve(pair, approved)
        peak = ledger.snapshot()
        recovery = [ledger.reconcile("baseline", "unknown")]
        recovery.append(ledger.reconcile("baseline", "running", remote_id="box-1"))
        recovery.append(ledger.reconcile("baseline", "completed", remote_id="box-1"))
        for n, task in enumerate(pair, start=1):
            recovery.append(ledger.reconcile(
                task.job_id, "completed", remote_id=f"box-{n}", actual_fen=4,
                manifest_sha256=sha256(task.payload + b"-example-output").hexdigest()))
        final = ledger.snapshot()
        ok = (recovery == ["inspect", "observe", "collect", "closed", "closed"]
              and peak["sessions"] == 4 and peak["sandboxes"] == 2
              and peak["api_inflight_reserved"] == 2 and peak["free_fen"] == 0
              and final["sandboxes"] == 0 and final["spent_fen"] == 8)
        return {"ok": ok, "mode": "offline", "admitted": admitted, "peak": peak,
                "recovery": recovery, "final": final}
    finally:
        ledger.close()
