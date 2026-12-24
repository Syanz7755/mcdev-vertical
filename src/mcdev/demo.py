"""Use only bundled teaching implementations, never code from a project."""
import json
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from html import escape

from . import evidence, scheduling
from .planning import plan
from .resources.example import fixed, start

def demo():
    src=files("mcdev.resources")
    answers=json.loads(src.joinpath("answers.example.json").read_bytes())
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"project.example.json"
        path.write_bytes(src.joinpath(path.name).read_bytes())
        (path.parent/"example").mkdir()
        for name in ("acceptance.md","definition.md","mapping.md","public.json","runtime.md","start.py"):
            (path.parent/"example"/name).write_bytes(src.joinpath("example").joinpath(name).read_bytes())
        cfg=plan({},answers,path,example=True)
        tests=json.loads((path.parent/"example/public.json").read_bytes())
    rows=[]
    for t in tests+[{"values":[10,20,30],"unit":"mm"}]:
        values=t["values"]
        def run(fn):
            try:
                return fn(values)
            except ValueError:
                return "ValueError"
        before,after=run(start.mean),run(fixed.mean)
        expected=sum(values)/len(values) if values else "ValueError"
        rows.append(dict(**t,before=before,after=after,before_ok=before==expected,after_ok=after==expected))
    s,e=scheduling.demo(),evidence.demo()
    ok=(cfg["preview_complete"] and sum(not r["before_ok"] for r in rows)==1
        and all(r["after_ok"] for r in rows) and s["ok"] and e["ok"])
    return dict(ok=ok,mode="synthetic",execution_authorized=False,signed=False,real_cost=0,
                plan_sha256=cfg["plan_sha256"],rows=rows,scheduling=s,evidence=e)

def html(result):
    rows=[]
    for r in result["rows"]:
        mark="pass" if r["before_ok"] else "fail"
        rows.append(f'<tr><th scope="row">{escape(str(r["values"]))} {escape(r["unit"])}</th>'
                    f'<td class="{mark}">{r["before"]} · {"通过" if r["before_ok"] else "未通过"}</td>'
                    f'<td>{r["after"]} · {"通过" if r["after_ok"] else "未通过"}</td></tr>')
    verdict=lambda key:"通过" if result[key]["ok"] else "未通过"
    return f"""<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>离线演练 · 均值</title><style>
body{{margin:6vh auto;padding:0 5vw;max-width:760px;font:16px/1.6 system-ui;color:#163552}}
table{{width:100%;border-collapse:collapse}}th,td{{padding:.7em;text-align:left;border-bottom:1px solid #ccd}}
.fail{{color:#962f1c;background:#fff1dd}}td:last-child{{background:#e9faf6}}small{{overflow-wrap:anywhere}}</style>
<p>MCDEV · 合成演练 · 实际费用 0</p><h1>空输入不应返回零</h1>
<p>同一组输入，对照起点与预置修复。此处未运行 MM 或模型，也未签署 A/B。</p>
<table><thead><tr><th>输入</th><th>修复前</th><th>修复后</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p>调度与失联恢复模拟 · {verdict("scheduling")}　证据篡改反例 · {verdict("evidence")}</p>
<small>演示计划 SHA-256 · {result["plan_sha256"]}</small></html>"""
