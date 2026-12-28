"""No network, authorization or dispatch implementation in this distribution."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .planning import parse, plan, resource, VALID
from .preflight import check
from .contract import load as load_contract, validate as validate_contract

def load(path):
    return parse(path.read_text(encoding="utf-8-sig")) if path else {}

def interview(session):
    """Ask only for missing fields, using the same schema as non-interactive input."""
    if "batch" not in session:
        session["batch"]=input("batch (text) > ").strip()
    for group,spec in resource("questions").items():
        current=session.setdefault("answers",{}).setdefault(group,{})
        need={key:kind for key,kind in spec.items() if key not in current or not VALID[kind](current[key])}
        if need:
            print(group, json.dumps(need), file=sys.stderr)
            reply=input("JSON object (blank to skip) > ").strip()
            if reply:
                obj=parse(reply)
                if not isinstance(obj,dict) or set(obj)-set(need):
                    raise ValueError("only requested fields may be set")
                current.update(obj)
    return session

def main(argv=None):
    parser=argparse.ArgumentParser(prog="mcdev",description="Offline development preview. No real execution.")
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("defaults")
    sub.add_parser("questions")
    contract=sub.add_parser("contract-check",help="validate the open contract envelope")
    contract.add_argument("document",type=Path)
    init=sub.add_parser("init",help="preview managed rule diff, never writes")
    init.add_argument("--agents",type=Path,default=Path("AGENTS.md"))
    init.add_argument("--undo",action="store_true")
    sub.add_parser("preflight").add_argument("snapshot",type=Path)
    sub.add_parser("demo").add_argument("--report",type=Path,help="new HTML file, never overwrites")
    for action in ("plan","ask","run"):
        command=sub.add_parser(action,help="always denied" if action=="run" else "preview only")
        for opt in ("project","session","snapshot"):
            command.add_argument("--"+opt,type=Path)
    args=parser.parse_args(argv)
    status=0
    try:
        if args.action=="demo":
            from .demo import demo,html
            result=demo()
            if not result["ok"]:
                status=1
            elif args.report:
                if args.report.suffix.lower()!=".html":
                    raise ValueError("report must be a new HTML file")
                with args.report.open("x",encoding="utf-8") as out:
                    out.write(html(result))
        elif args.action=="init":
            from .rules import preview
            result=preview(args.agents.read_text(encoding="utf-8") if args.agents.exists() else "",args.undo)
        elif args.action=="contract-check":
            result=validate_contract(load_contract(args.document))
            if not result["valid"]:
                status=2
        elif args.action in ("questions","defaults"):
            result=resource(args.action)
        elif args.action=="preflight":
            result=check(args.snapshot)
        else:
            session=load(args.session)
            if args.action=="ask":
                session=interview(session)
            result=plan(load(args.project),session,args.snapshot)
            if args.action=="run":
                status=3
            elif not result["preview_complete"]:
                status=2
    except (OSError,ValueError,RuntimeError,EOFError,AttributeError,TypeError) as exc:
        result=dict(execution_authorized=False,error=str(exc) if type(exc) is ValueError else type(exc).__name__)
        status=2
    print(json.dumps(result,ensure_ascii=True,indent=2,allow_nan=False))
    return status
