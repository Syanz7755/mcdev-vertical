"""Read one MC's sampling index. Checks references, never signs a verdict."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

STATES = ("undone", "done", "non-existing")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, names):
    for name in names.split():
        require(isinstance(row[name], str) and row[name].strip(), f"missing text: {name}")


def labels(row, key):
    values = row[key]
    require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
            f"expected string list: {key}")
    require(len(values) == len(set(values)), f"duplicate in {key}")
    return frozenset(values)


def combination(row):
    return labels(row, "conditions"), labels(row, "targets")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate: {key}")
        result[key] = value
    return result


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def query(data, *, sku=None, mc=None, variant=None, family=None, status=None):
    require(data["schema"] == "mcdev-coverage/1", "unsupported schema")
    fields(data, "ms mc definition")
    candidate = data["candidate_sha256"]
    require(candidate is None or digest(candidate), "bad candidate digest")
    for group in ("sources", "variants", "families", "samples", "evidence"):
        require(isinstance(data[group], list), f"expected list: {group}")

    def index(group, keys):
        for row in data[group]:
            fields(row, "id " + keys)
        return unique((row["id"], row) for row in data[group])

    sources = index("sources", "term revision request decision")
    variants = index("variants", "when path output criterion counterexample")
    families = index("families", "rationale")
    samples = index("samples", "variant family instance status")
    require(variants, "no variants")
    combos = {}
    for key, row in variants.items():
        require(key.startswith(data["mc"] + "-B"), f"foreign variant: {key}")
        items = row["combinations"]
        require(isinstance(items, list) and items, f"no combinations: {key}")
        combos[key] = set(map(combination, items))
        require(len(combos[key]) == len(items), f"repeated combination: {key}")
    for key in families:
        node, seen = key, set()
        while node is not None:
            require(node in families and node not in seen, f"unknown parent or cycle: {key}")
            seen.add(node)
            node = families[node]["parent"]

    records = defaultdict(list)
    for record in data["evidence"]:
        fields(record, "sample_id reviewer decision ref")
        sid = record["sample_id"]
        require(sid in samples, f"unknown sample: {sid}")
        require(digest(record["sha256"]), f"bad evidence digest: {sid}")
        decision = record["decision"]
        require(decision in ("accepted", "excluded", "pending", "failed"), f"bad verdict: {sid}")
        if decision == "excluded":
            fields(record, "clause")
        else:
            require(candidate and record["candidate_sha256"] == candidate, f"wrong version: {sid}")
        if decision == "accepted":
            fields(record, "question round")
            require(digest(record["input_sha256"]) and digest(record["output_sha256"]),
                    f"missing input/output digest: {sid}")
        records[sid].append(record)

    results, used, observed = [], set(), set()
    for sid, row in samples.items():
        v, f, state = row["variant"], row["family"], row["status"]
        require(v in variants and f in families and state in STATES, f"bad sample: {sid}")
        ids = labels(row, "source_ids")
        require(ids <= sources.keys(), f"bad source: {sid}")
        pair = combination(row)
        if state != "non-existing":
            require(pair in combos[v], f"unlisted combination: {sid}")
        # A second label or parent cannot turn the same test into another sample.
        identity = (v, pair, row["instance"].strip())
        require(identity not in used, f"merge repeated source references: {sid}")
        used.add(identity)
        decisions = {e["decision"] for e in records[sid]}
        if state != "done":
            fields(row, "reason")
        if state == "done":
            require(decisions == {"accepted"}, f"missing or conflicting review: {sid}")
            for record in records[sid]:
                run = (v, pair, record["question"], record["round"],
                       record["input_sha256"], record["output_sha256"])
                require(run not in observed, f"duplicated test evidence: {sid}")
                observed.add(run)
        if state == "non-existing":
            require(decisions == {"excluded"}, f"missing exclusion: {sid}")

        if ((sku is None or sku in ids) and mc in (None, data["mc"])
                and variant in (None, v) and family in (None, f) and status in (None, state)):
            results.append(dict(sample=row, sources=[sources[k] for k in row["source_ids"]],
                                variant=variants[v], family=families[f], evidence=records[sid]))
    return dict(mc=data["mc"], ms=data["ms"], definition=data["definition"],
                candidate_sha256=candidate, matches=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    for option in ("sku", "mc", "variant", "family"):
        parser.add_argument("--" + option)
    parser.add_argument("--status", choices=STATES)
    args = vars(parser.parse_args())
    try:
        doc = json.loads(args.pop("file").read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        print(json.dumps(query(doc, **args), ensure_ascii=False, indent=2))
    except (KeyError, ValueError, TypeError, OSError) as exc:
        parser.error(f"coverage index: {exc}")


if __name__ == "__main__":
    main()
