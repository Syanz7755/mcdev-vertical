"""Read-only verification of level-A evidence. No signer or job runner."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import stat

__all__ = ["verify", "demo"]


def _require(test, reason="invalid_record"):
    if not test:
        raise ValueError(reason)


def _parts(name):
    _require(isinstance(name, str), "unsafe_path")
    parts = name.split("/")
    for part in parts:
        _require(part and not part.endswith((" ", ".")) and
                 not re.search(r'[\\:*?"<>|\x00-\x1f]', part) and
                 not re.fullmatch(r"(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])",
                                  part.split(".")[0].rstrip(), re.I), "unsafe_path")
    return parts


def _disk_reader(root):
    base = Path(root).resolve(strict=True)
    _require(base.is_dir(), "not_directory")

    def read(name, keep):
        path = base
        for part in _parts(name):
            path = path / part
            info = path.lstat()
            _require(not stat.S_ISLNK(info.st_mode) and
                     not (getattr(info, "st_file_attributes", 0) &
                          stat.FILE_ATTRIBUTE_REPARSE_POINT), "unsafe_path")
        _require(stat.S_ISREG(info.st_mode) and
                 path.resolve(strict=True).is_relative_to(base), "unsafe_path")
        if keep:
            raw = path.read_bytes()
            return sha256(raw).hexdigest(), raw
        digest = sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest(), None

    return read


def _object(pairs):
    obj = dict(pairs)
    _require(len(obj) == len(pairs), "duplicate_json_key")
    return obj


def _invalid_number(_):
    raise ValueError("invalid_number")


def _matches(read, key, digest, *, document=False):
    _require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest),
             "invalid_digest")
    _parts(key)
    found, raw = read(key, document)
    _require(found == digest, "digest_mismatch")
    if document:
        parsed = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_object,
                            parse_constant=_invalid_number)
        _require(isinstance(parsed, dict))
        return parsed


def _summary(read, mc, ledger, ledger_sha256, expected_solver):
    _require(isinstance(mc, str) and re.fullmatch(r"MC-[0-9]{2}", mc))
    record = _matches(read, ledger, ledger_sha256, document=True)["members"][mc]
    _require(record["stage"] == "A")
    signed = _matches(read, f"coordinator/A-{mc}.json", record["signature"], document=True)
    _require(signed["mc"] == mc and signed["level"] == "A" and signed["B"] is False
             and signed["publish"] is False and signed.get("iteration_closed", False) is False)
    solver = signed["solver"]
    _require(expected_solver is None or expected_solver == solver, "wrong_candidate")
    _matches(read, f"{mc}/src/vertical.py", solver)
    version = _matches(read, f"{mc}/version.json", signed["version"], document=True)
    receipt = _matches(read, f"{mc}/receipt.json", signed["receipt"], document=True)
    decision = _matches(read, f"coordinator/{mc}/decision.json",
                        signed["decision_sha256"], document=True)
    replay = _matches(read, f"coordinator/{mc}/{solver[:16]}/replay.json",
                      signed["replay"], document=True)
    _require(version["mc"] == mc and version.get("files", {}).get("vertical.py", solver) == solver)
    _require(signed["decision"]["sha256"] == solver and
             (not decision or decision == signed["decision"]))
    _require(replay.get("mc", mc) == mc and replay.get("entry", solver) == solver and
             replay.get("version", signed["version"]) == signed["version"])
    _require(receipt.get("mc", mc) == mc and receipt.get("solver", solver) == solver)
    for key, expected in (("solver", solver), ("decision", signed["decision_sha256"]),
                          ("replay", signed["replay"]), ("pending_B", receipt["pending_B"])):
        _require(record.get(key, expected) == expected)
    pending = receipt["pending_B"]
    if isinstance(pending, str):
        pending = [pending]
    _require(isinstance(pending, list) and pending and
             all(isinstance(x, str) and x.strip() for x in pending))
    return solver, pending, receipt.get("artifacts")


_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError)


def _issue(error):
    if isinstance(error, FileNotFoundError):
        return "missing_file"
    if isinstance(error, OSError):
        return "read_failed"
    if type(error) is ValueError and str(error) in {
        "unsafe_path", "digest_mismatch", "invalid_digest", "wrong_candidate",
        "duplicate_json_key", "invalid_manifest", "not_directory",
    }:
        return str(error)
    return "invalid_record"


def _verify(reader, mc, ledger_sha256, ledger, summary_only, expected_solver=None):
    result = dict(ok=False, summary_accepted=False, nested_match=None,
                  pending_B=[], checked=0, errors=[])
    try:
        read = reader()
        solver, pending, artifacts = _summary(read, mc, ledger, ledger_sha256, expected_solver)
    except _ERRORS as exc:
        result["errors"].append(dict(stage="summary", reason=_issue(exc)))
        return result
    result.update(summary_accepted=True, solver=solver, pending_B=pending)
    if summary_only:
        return result
    if not isinstance(artifacts, dict) or not artifacts:
        result["errors"].append(dict(stage="artifacts", reason="invalid_manifest"))
    else:
        for index, (path, digest) in enumerate(artifacts.items()):
            try:
                _matches(read, path, digest)
            except _ERRORS as exc:
                result["errors"].append(dict(stage="artifacts", index=index, reason=_issue(exc)))
            result["checked"] += 1
    result["ok"] = result["nested_match"] = not result["errors"]
    return result


def verify(root, mc, *, ledger_sha256, ledger="coordinator/verified-A16.json",
           summary_only=False, expected_solver=None):
    """Check one frozen record against a separately trusted ledger digest.

    ok means all listed bytes matched, never scientific approval. Summary-only
    checks leave ok false and nested_match null. No candidate code is imported.
    """
    return _verify(lambda: _disk_reader(root), mc, ledger_sha256, ledger,
                   summary_only, expected_solver)


def demo():
    """Return a synthetic three-case regression in memory, without file access."""
    from ._example import run
    return run()
