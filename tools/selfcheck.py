"""Verify a source checkout offline, without installing packages or keeping reports."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILLS = {
    "mcdev-preview", "mcdev-coverage", "mcdev-development", "mcdev-dispatch",
    "baseline-check", "baseline-comparison-report", "mcdev-acceptance", "mcdev-contract",
}


def check_files():
    index = (ROOT / "skills/README.md").read_text(encoding="utf-8")
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    for name in sorted(SKILLS):
        path = f"{name}/SKILL.md"
        body = (ROOT / "skills" / path).read_text(encoding="utf-8")
        if (f"({path})" not in index or f"name: {name}" not in body.splitlines()
                or f'version: "{version}"' not in body):
            raise ValueError(f"Check skill metadata and index: {name}")
    pages = [ROOT / "AGENTS.md", ROOT / "README.md"]
    for directory in ("skills", "docs", "src"):
        pages.extend((ROOT / directory).rglob("*.md"))
    for page in pages:
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            dest = (page.parent / target.split("#")[0]).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():
                raise ValueError(f"Broken local link: {page.relative_to(ROOT)} -> {target}")


def call(*args, expected=0):
    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", *args],
                          cwd=ROOT, stdout=subprocess.PIPE, encoding="utf-8")
    if proc.returncode != expected:
        raise ValueError(f"{args[0]} {args[1]} exited with {proc.returncode}")
    return json.loads(proc.stdout)


def main():
    check_files()
    print(f"OK: {len(SKILLS)} skills and local links", flush=True)
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c",
                    "import sys, unittest; sys.path[:0] = ['src', '.']; "
                    "unittest.main(module=None, argv=['tests','discover','-s','tests'])"],
                   cwd=ROOT, check=True)
    sample = ("--session", "docs/example/session.json", "--snapshot", "docs/example/inputs.json")
    plan = call("preview.py", "plan", *sample)
    if not plan["preview_complete"] or plan["execution_authorized"]:
        raise ValueError("Sample plan check failed")
    if call("preview.py", "run", *sample, expected=3)["execution_authorized"]:
        raise ValueError("Offline execution guard failed")
    result = call("tools/coverage_index.py", "docs/templates/coverage.json", "--status", "undone")
    if not result["matches"]:
        raise ValueError("Missing sample in coverage template")
    with tempfile.TemporaryDirectory() as temp:
        report = Path(temp) / "demo.html"
        demo = call("preview.py", "demo", "--report", str(report))
        if not demo["ok"] or demo["execution_authorized"] or not report.stat().st_size:
            raise ValueError("Synthetic report check failed")
    print("OK: offline plan, execution guard, coverage query and demo report")


if __name__ == "__main__":
    main()
