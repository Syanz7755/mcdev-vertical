"""Propose a managed text change. Never edit user rules."""
from difflib import unified_diff

BEGIN="<!-- BEGIN mcdev-preview -->"
END="<!-- END mcdev-preview -->"
BLOCK="\n".join((BEGIN,
    "仅预览本轮计划。开发者负责确认起点、目标、分工、模型、资源、预算和数据边界。",
    "开发者与独审者分离。先核对同版证据，未通过时列明缺口。A 不代表可发布，B 另验真实需求与重计算。",
    "禁止通过此离线原型执行真实任务、签署或发布。",END,""))

def preview(text,undo=False):
    if BEGIN not in text and END not in text:
        new=text if undo else text+("\n" if text and not text.endswith("\n") else "")+BLOCK
    elif text.count(BEGIN)==text.count(END)==1 and BLOCK in text:
        new=text.replace(BLOCK,"") if undo else text
    else:
        raise ValueError("managed rules differ or markers ambiguous")
    diff="".join(unified_diff(text.splitlines(True),new.splitlines(True),"AGENTS.md","proposed",n=0))
    return dict(diff=diff,changed_files=[],execution_authorized=False)
