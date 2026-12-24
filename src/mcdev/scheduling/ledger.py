"""Offline, fixed-sandbox admission ledger. This module cannot dispatch work."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import re
import sqlite3
from threading import RLock


class Denied(ValueError):
    """A requested reservation or state transition was refused."""


def _require(condition, message):
    if not condition:
        raise Denied(message)


def _count(n, minimum=0):
    return type(n) is int and minimum <= n < 2**63


def _name(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", value)


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)


def _encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass(frozen=True)
class Limits:
    sandboxes: int
    sessions_per_box: int
    api_inflight: int
    budget_fen: int
    allowed_models: tuple[str, ...]

    def __post_init__(self):
        _require(_count(self.sandboxes, 1) and _count(self.sessions_per_box, 1)
                 and _count(self.api_inflight) and _count(self.budget_fen), "invalid limits")
        _require(isinstance(self.allowed_models, tuple) and self.allowed_models
                 and all(_name(x) for x in self.allowed_models), "missing model policy")


@dataclass(frozen=True)
class Ticket:
    """One sealed sandbox payload, potentially containing several sessions."""
    job_id: str
    model: str
    payload: bytes
    sessions: int
    api_slots: int
    reserve_fen: int
    write_domain: str
    pair_id: str = ""
    arm: str = ""
    question_sha256: str = ""
    environment_sha256: str = ""
    reporter: str = ""

    def fingerprint(self):
        """Digest for an external review record, never an authorization by itself."""
        _require(type(self.payload) is bytes and self.payload, "final payload must be bytes")
        row = asdict(self)
        row["payload"] = sha256(self.payload).hexdigest()
        return sha256(_encode(row)).hexdigest()


class Ledger:
    """One ledger per grant. No disk writes unless a caller provides a SQLite path."""

    def __init__(self, limits: Limits, path=":memory:"):
        self._lock = RLock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        try:
            with self._db as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS grant_pin (id INTEGER PRIMARY KEY, digest TEXT)")
                pin = sha256(_encode(asdict(limits))).hexdigest()
                db.execute("INSERT OR IGNORE INTO grant_pin VALUES (1,?)", (pin,))
                _require(db.execute("SELECT digest FROM grant_pin WHERE id=1").fetchone()[0] == pin,
                         "ledger grant mismatch")
                db.execute("""CREATE TABLE IF NOT EXISTS leases (
                    job TEXT PRIMARY KEY, pair_id TEXT, domain TEXT, review TEXT,
                    payload_sha256 TEXT, sessions INTEGER, api INTEGER, cost INTEGER,
                    state TEXT, remote TEXT UNIQUE, actual INTEGER, manifest TEXT)""")
        except Exception:
            self._db.close()
            raise
        self._limits = limits

    def close(self):
        with self._lock:
            self._db.close()

    def snapshot(self):
        with self._lock:
            rows = self._db.execute("SELECT * FROM leases").fetchall()
        held = [r for r in rows if r["state"] not in ("completed", "failed")]
        spent = sum(r["actual"] or 0 for r in rows
                    if r["state"] in ("completed", "failed"))
        # A provisional overrun must block new admissions even before collection.
        reserved = sum(max(r["cost"], r["actual"] or 0) for r in held)
        return {
            "sandboxes": len(held), "sessions": sum(r["sessions"] for r in held),
            "api_inflight_reserved": sum(r["api"] for r in held),
            "reserved_fen": reserved, "spent_fen": spent,
            "free_fen": self._limits.budget_fen - spent - reserved,
            "states": {r["job"]: r["state"] for r in rows},
        }

    def reserve(self, tickets, approved: dict[str, str]):
        """Admit a single sandbox or an entire matched pair in one transaction."""
        batch = tuple(tickets)
        _require(len(batch) in (1, 2), "one sandbox or paired arms required")
        cap = self._limits
        for t in batch:
            _require(isinstance(t, Ticket) and _name(t.job_id) and _name(t.write_domain),
                     "invalid ticket identity")
            _require(t.model in cap.allowed_models, "model not allowed")
            _require(_count(t.sessions, 1) and t.sessions <= cap.sessions_per_box,
                     "per-box session limit")
            _require(_count(t.api_slots) and _count(t.reserve_fen, 1), "invalid reservation")
            _require(approved.get(t.job_id) == t.fingerprint(), "review mismatch")
        first = batch[0]
        if len(batch) == 1:
            _require(first.pair_id == first.arm == "", "partial pair")
        else:
            _require(_name(first.pair_id) and _digest(first.question_sha256)
                     and _digest(first.environment_sha256) and _name(first.reporter),
                     "missing pair controls")
            _require({t.arm for t in batch} == {"baseline", "candidate"}, "pair arms")
            for key in ("pair_id", "model", "question_sha256", "environment_sha256",
                        "reporter", "sessions", "api_slots"):
                _require(getattr(first, key) == getattr(batch[1], key), f"pair mismatch: {key}")
        with self._lock, self._db as db:
            db.execute("BEGIN IMMEDIATE")
            usage = self.snapshot()
            _require(usage["sandboxes"] + len(batch) <= cap.sandboxes, "sandbox limit")
            _require(usage["api_inflight_reserved"] + sum(t.api_slots for t in batch)
                     <= cap.api_inflight, "API limit")
            _require(sum(t.reserve_fen for t in batch) <= usage["free_fen"], "budget limit")
            if first.pair_id:
                _require(not db.execute("SELECT 1 FROM leases WHERE pair_id=?",
                                        (first.pair_id,)).fetchone(), "duplicate pair")
            for t in batch:
                _require(not db.execute("SELECT 1 FROM leases WHERE job=?", (t.job_id,)).fetchone(),
                         "duplicate job")
                _require(not db.execute("""SELECT 1 FROM leases WHERE domain=?
                            AND state NOT IN ('completed','failed')""",
                            (t.write_domain.casefold(),)).fetchone(), "write conflict")
                db.execute("""INSERT INTO leases VALUES
                             (?,?,?,?,?,?,?,?,'reserved',NULL,NULL,NULL)""",
                           (t.job_id, t.pair_id, t.write_domain.casefold(), t.fingerprint(),
                            sha256(t.payload).hexdigest(), t.sessions, t.api_slots, t.reserve_fen))
        return [t.job_id for t in batch]

    def reconcile(self, job_id, status, *, remote_id=None, manifest_sha256=None, actual_fen=None):
        """Observe an existing lease only. Never create a replacement from a status event."""
        with self._lock, self._db as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM leases WHERE job=?", (job_id,)).fetchone()
            _require(row is not None, "unknown job")
            if row["state"] in ("completed", "failed"):
                _require(_count(actual_fen) and (status, remote_id, actual_fen, manifest_sha256) ==
                         (row["state"], row["remote"], row["actual"], row["manifest"]),
                         "terminal receipt conflict")
                return "closed"
            if remote_id is not None:
                _require(_name(remote_id) and row["remote"] in (None, remote_id),
                         "remote identity conflict")
                _require(not db.execute("SELECT 1 FROM leases WHERE remote=? AND job!=?",
                                        (remote_id, job_id)).fetchone(), "remote already bound")
                db.execute("UPDATE leases SET remote=? WHERE job=?", (remote_id, job_id))
            if row["state"].startswith("collecting-"):
                if remote_id is None or status != row["state"].removeprefix("collecting-"):
                    return "inspect"
                if row["actual"] is not None:
                    _require(actual_fen is None or (_count(actual_fen) and actual_fen == row["actual"]),
                             "cost receipt conflict")
                    actual_fen = row["actual"]
                if row["manifest"] is not None:
                    _require(manifest_sha256 in (None, row["manifest"]), "manifest conflict")
                    manifest_sha256 = row["manifest"]
            if remote_id is None or status not in ("running", "completed", "failed"):
                state, action = "unknown", "inspect"
            elif status == "running":
                state, action = "running", "observe"
            elif not _digest(manifest_sha256) or not _count(actual_fen):
                state, action = "collecting-" + status, "collect"
                db.execute("UPDATE leases SET actual=?, manifest=? WHERE job=?",
                           (actual_fen if _count(actual_fen) else None,
                            manifest_sha256 if _digest(manifest_sha256) else None, job_id))
            else:
                # Preserve an observed overrun. Negative free_fen blocks future admission.
                db.execute("UPDATE leases SET state=?, actual=?, manifest=? WHERE job=?",
                           (status, actual_fen, manifest_sha256, job_id))
                return "closed"
            db.execute("UPDATE leases SET state=? WHERE job=?", (state, job_id))
            return action
