"""Read-only, offline input check. No solver import, dispatch, scoring or file writes."""
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import sys

def unique(pairs):
    d = {}
    for key, value in pairs:
        if key in d:
            raise ValueError("duplicate key")
        d[key] = value
    return d

def require(condition, message):
    if not condition:
        raise ValueError(message)

def shape(data, fields, where):
    require(isinstance(data, dict) and set(data) == set(fields.split()), where + " fields")

def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def check(path):
    path = Path(path).resolve(strict=True)
    root = path.parent
    raw = path.read_bytes()
    cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    shape(cfg, "schema mode level roles targets", "project")
    require(cfg["schema"] == "vertical-input/1" and cfg["mode"] in ("example", "project"), "schema or mode")
    require(cfg["level"] in ("A", "B"), "delivery level")
    roles = cfg["roles"]
    shape(roles, "coordinator developer reviewer", "roles")
    require(all(isinstance(x, str) and x.strip() for x in roles.values()), "missing role")
    require(len({x.strip().casefold() for x in roles.values()}) == 3, "separate review and implementation")
    targets = cfg["targets"]
    require(isinstance(targets, list) and targets, "empty targets")
    seen, pins, actual = set(), {}, {}
    for i, t in enumerate(targets):
        shape(t, "member host start_version inputs", "target")
        for key in ("member", "host", "start_version"):
            require(isinstance(t[key], str) and re.fullmatch(r"[\w.+-]+", t[key]), "target identifier")
        ident = t["member"].casefold()
        require(ident not in seen, "duplicate member")
        seen.add(ident)
        inputs = t["inputs"]
        required = "definition mapping baseline public_tests acceptance runtime"
        if cfg["level"] == "B":
            required += " release_plan"
        shape(inputs, required, "input groups")
        for group, files in inputs.items():
            require(isinstance(files, list) and files, "empty " + group)
            for j, spec in enumerate(files):
                where = f"targets[{i}].{group}[{j}]"
                shape(spec, "file sha256", where)
                name, digest = spec["file"], spec["sha256"]
                require(isinstance(name, str) and name and not PureWindowsPath(name).anchor
                        and ":" not in name and "\\" not in name and ".." not in name.split("/"), where + " unsafe path")
                f = (root / name).resolve(strict=True)
                require(root in f.parents and f.is_file() and f.stat().st_size > 0, where + " outside root or empty")
                require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest), where + " sha256 required")
                if f not in actual:
                    actual[f] = fingerprint(f)
                require(actual[f] == digest, where + " changed")
                pins[where] = actual[f]
    return dict(inputs_ok=True, execution_authorized=False, mode=cfg["mode"], level=cfg["level"],
                targets=len(seen), config_sha256=hashlib.sha256(raw).hexdigest(), fingerprints=pins)

if __name__ == "__main__":
    try:
        require(len(sys.argv) == 2, "usage: preflight.py project.local.json")
        result = check(sys.argv[1])
    except (ValueError, OSError, RuntimeError) as exc:
        message = str(exc) if type(exc) is ValueError else "unreadable input or invalid JSON"
        print(json.dumps(dict(inputs_ok=False, execution_authorized=False, error=message)))
        sys.exit(1)
    print(json.dumps(result, indent=2))
