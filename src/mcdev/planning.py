"""All previews and execution refusals use this code path. No file writes."""
import hashlib
import json
import re
from datetime import datetime, timezone
from importlib.resources import files
from pathlib import Path, PureWindowsPath

from . import __version__
from .preflight import check, unique

def parse(text):
    def reject(_):
        raise ValueError("invalid JSON number")
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject)

def resource(key):
    return parse(files("mcdev").joinpath(key + ".json").read_text(encoding="utf-8"))

def clean_path(x):
    return (type(x) is str and bool(x.strip()) and not PureWindowsPath(x).anchor
            and not set(x.split("/")) & {"", ".", ".."} and not re.search(r"[:\\\x00-\x1f]", x))

def labels(xs):
    return type(xs) is list and all(isinstance(x, str) and x.strip() for x in xs) and len(xs)==len(set(xs))

def targets(xs):
    fields = {"member", "host", "start_version", "goal", "expected", "priority"}
    return (type(xs) is list and bool(xs)
            and all(type(x) is dict and set(x) == fields and type(x["priority"]) is int and x["priority"] > 0
                    and all(isinstance(x[k], str) and x[k].strip() for k in fields - {"priority"}) for x in xs)
            and len(xs)==len({x["member"].casefold() for x in xs}))

def deadline(x):
    if not isinstance(x, str) or "T" not in x:
        return False
    try:
        stamp=datetime.fromisoformat(x.removesuffix("Z") + ("+00:00" if x.endswith("Z") else ""))
        return stamp.tzinfo is not None and stamp > datetime.now(timezone.utc)
    except ValueError:
        return False

VALID = {
    "targets": targets, "str": lambda x: isinstance(x,str) and bool(x.strip()),
    "bool": lambda x: type(x) is bool, "count": lambda x: type(x) is int and x>=0,
    "list": labels, "path": clean_path, "paths": lambda x: labels(x) and all(map(clean_path,x)),
    "currency": lambda x: isinstance(x,str) and re.fullmatch("[A-Z]{3}",x),
    "deadline": deadline, "level": lambda x: x in ("A","B"),
    "environment": lambda x: x in ("disabled","local","remote"), "stop":lambda x:x=="stop",
}

def obj(x, title, allowed):
    if not isinstance(x,dict) or set(x)-set(allowed):
        raise ValueError("unknown field or invalid object in "+title)
    return x

def overlaps(left, right):
    a,b = PureWindowsPath(left),PureWindowsPath(right)
    return a.is_relative_to(b) or b.is_relative_to(a)

def contradictions(a):
    r,m,b,e,p = (a[k] for k in ("roles","models","budget","resources","permissions"))
    if len({r[x].strip().casefold() for x in ("coordinator","developer","reviewer")})!=3:
        yield "roles: separate implementation, coordination and review"
    if r["reviewer"].strip().casefold()==r["shared_writer"].strip().casefold():
        yield "roles: reviewer cannot write shared files"
    if set(m["allow"]) & set(m["deny"]) or {"human","disabled"} & set(m["allow"]):
        yield "models: conflicting allow and deny lists"
    for name in ("coordinator","developer","author","reviewer"):
        if m[name] not in ("human","disabled") and m[name] not in m["allow"]:
            yield "models."+name+": not allowed"
    if m["provider"]=="disabled" and (m["allow"] or m["substitute"]):
        yield "models: provider disabled"
    if e["environment"]=="disabled" and any(e[k] for k in ("requests","sandboxes","threads_per_box","heavy")):
        yield "resources: disabled with nonzero use"
    if e["environment"]=="remote" and not (e["sandboxes"] and e["threads_per_box"] and e["account_alias"]!="none"):
        yield "resources: remote requires account and capacity"
    if b["reserve_minor"]>b["cap_minor"]:
        yield "budget: reserve exceeds cap"
    if any(overlaps(p["private_store"],x) for x in p["outbound"]+p["write"]):
        yield "permissions: private store exposed"
    if any(not any(PureWindowsPath(x).is_relative_to(PureWindowsPath(root)) for root in p["read"]) for x in p["outbound"]):
        yield "permissions: outbound outside readable scope"

# Only these preferences may be changed. Authorization is outside preferences.
OVERRIDE = {
    "questions.development": lambda x: x in ("authored","specified","both"),
    "execution.preference": lambda x: x in ("local","remote_if_authorized"),
    "execution.reuse_public": VALID["bool"], "execution.retry_limit": VALID["count"],
    "delivery.review_minutes": lambda x: VALID["count"](x) and x>0,
    "delivery.suggested_level": VALID["level"], "comparison.language": VALID["str"],
    "coordinator.report": VALID["str"], "classification.priority": VALID["str"],
    "depth.shared_fix_first": VALID["bool"],
}

def plan(project, session, snapshot=None, *, example=False):
    defaults, questions=resource("defaults"),resource("questions")
    obj(project,"project",["preferences"])
    obj(session,"session",["batch","preferences","answers"])
    prefs, answers = {},obj(session.get("answers",{}),"answers",questions)
    batch = session.get("batch")
    example = example or batch=="toy-only"
    if batch is not None and not (isinstance(batch,str) and re.fullmatch(r"[\w.-]+",batch)):
        raise ValueError("invalid batch")
    missing=[] if batch else ["batch"]
    conflicts=[]
    def field(value,source,confirmed):
        return dict(value=value,source=source,confirmed=confirmed,batch=batch)
    for source,layer in (("defaults",defaults),("project",project.get("preferences",{})),("session",session.get("preferences",{}))):
        for group, row in obj(layer,source,defaults).items():
            for key,value in obj(row,group,defaults[group]).items():
                label=group+"."+key
                if source!="defaults" and not OVERRIDE.get(label,lambda x:False)(value):
                    raise ValueError("unsupported preference: "+label)
                prefs[label]=field(value,"synthetic" if example and source=="session" else source,
                                   source=="session" and not example and bool(batch))
    fields={}
    for group, row in questions.items():
        provided=obj(answers.get(group,{}),group,row)
        for key,kind in row.items():
            label=group+"."+key
            valid=key in provided and VALID[kind](provided[key])
            if key not in provided:
                missing.append(label)
            elif not valid:
                conflicts.append(label+": invalid or expired")
            fields[label]=field(provided.get(key),("synthetic" if example else "session") if key in provided else "missing",
                                valid and not example and bool(batch))
    if not missing and not conflicts:
        conflicts.extend(contradictions(answers))
    pins=None
    if snapshot:
        pins=check(snapshot)
        meta=parse(Path(snapshot).read_text(encoding="utf-8-sig"))
        if example != (pins["mode"]=="example"):
            conflicts.append("sample snapshot cannot bind project")
        if not missing and not conflicts:
            task=answers["task"]
            key=lambda t:(t["member"],t["host"],t["start_version"])
            if (task["level"]!=pins["level"] or sorted(map(key,task["targets"]))!=sorted(map(key,meta["targets"]))):
                conflicts.append("snapshot: target or delivery level mismatch")
            if any(meta["roles"][k]!=answers["roles"][k] for k in meta["roles"]):
                conflicts.append("snapshot: role mismatch")
    else:
        missing.append("snapshot")
    plan_body=dict(version=__version__,batch=batch,preferences=prefs,answers=fields,
                   snapshot=pins,missing=missing,conflicts=conflicts,changed_files=[],
                   preview_complete=not missing and not conflicts,mode="synthetic" if example else "preview",
                   estimated_remote_cost=0,execution_authorized=False,signed=False,
                   blocked_by="offline build has no dispatch, approval, signing or publishing commands")
    raw=json.dumps(plan_body,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    return dict(plan_body,plan_sha256=hashlib.sha256(raw).hexdigest())
