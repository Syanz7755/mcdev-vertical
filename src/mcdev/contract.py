"""Open, additive MC development contract envelope.

The validator deliberately checks only the stable envelope. Payloads and
extensions are owned by the relevant skill and may grow without requiring a
reader upgrade. Unknown keys are never removed by this module.
"""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any


SCHEMA = "mcdev-contract/1"
VERSION_RE = re.compile(r"^1\.\d+(?:\.\d+)?$")
CORE_KEYS = {
    "schema",
    "schema_version",
    "kind",
    "id",
    "created_at",
    "producer",
    "compatibility",
    "status",
    "payload",
}


def _string(value: Any, field: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field} must be a non-empty string")


def _iso_datetime(value: Any, field: str, errors: list[str]) -> None:
    _string(value, field, errors)
    if isinstance(value, str):
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"{field} must be ISO-8601")


def validate(document: Any, reader_version: str = "1.0") -> dict[str, Any]:
    """Validate the stable contract envelope and return a machine-readable report.

    The function does not reject unknown top-level or payload keys. This is
    intentional. A future writer may add fields and an older reader must keep
    them when it forwards or rewrites the document.
    """
    errors: list[str] = []
    if not isinstance(document, dict):
        return {"valid": False, "errors": ["document must be an object"], "unknown": []}

    missing = sorted(CORE_KEYS - set(document))
    errors.extend(f"missing {field}" for field in missing)
    if document.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    version = document.get("schema_version")
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        errors.append("schema_version must match 1.<minor>[.<patch>]")
    elif isinstance(reader_version, str) and VERSION_RE.fullmatch(reader_version):
        if int(version.split(".")[0]) != int(reader_version.split(".")[0]):
            errors.append("contract major version is incompatible with reader")

    _string(document.get("kind"), "kind", errors)
    _string(document.get("id"), "id", errors)
    _iso_datetime(document.get("created_at"), "created_at", errors)

    producer = document.get("producer")
    if not isinstance(producer, dict):
        errors.append("producer must be an object")
    else:
        _string(producer.get("name"), "producer.name", errors)
        _string(producer.get("version"), "producer.version", errors)

    compatibility = document.get("compatibility")
    if not isinstance(compatibility, dict):
        errors.append("compatibility must be an object")
    else:
        if "min_reader" in compatibility:
            _string(compatibility["min_reader"], "compatibility.min_reader", errors)
        if "features" in compatibility and not isinstance(compatibility["features"], list):
            errors.append("compatibility.features must be an array")

    status = document.get("status")
    if not isinstance(status, dict):
        errors.append("status must be an object")
    else:
        _string(status.get("state"), "status.state", errors)

    if not isinstance(document.get("payload"), dict):
        errors.append("payload must be an object")
    if "extensions" in document and not isinstance(document["extensions"], dict):
        errors.append("extensions must be an object when present")

    return {
        "valid": not errors,
        "errors": errors,
        "unknown": sorted(set(document) - CORE_KEYS - {"extensions"}),
        "schema": document.get("schema"),
        "schema_version": document.get("schema_version"),
        "kind": document.get("kind"),
        "id": document.get("id"),
    }


def load(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError("contract document must be a JSON object")
    return value


def save(path: Path, document: dict[str, Any]) -> None:
    """Write a contract without filtering or reordering extension data."""
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(document, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def new_document(kind: str, identifier: str, payload: dict[str, Any], *,
                 producer: dict[str, str], state: str = "draft",
                 created_at: str | None = None,
                 compatibility: dict[str, Any] | None = None,
                 extensions: dict[str, Any] | None = None,
                 **extra: Any) -> dict[str, Any]:
    """Create a minimally valid envelope while preserving caller extensions."""
    document = {
        "schema": SCHEMA,
        "schema_version": "1.0",
        "kind": kind,
        "id": identifier,
        "created_at": created_at or datetime.now().astimezone().isoformat(),
        "producer": producer,
        "compatibility": compatibility or {"min_reader": "1.0", "features": []},
        "status": {"state": state},
        "payload": payload,
    }
    if extensions is not None:
        document["extensions"] = extensions
    document.update(extra)
    return document
