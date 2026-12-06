"""Audit: is every figure, table and findings file of a results tree referenced on the team page?

    python -m src.cot.ext.dashboard_audit [tree ...]      # default tree: results/injection/extensions
    python -m src.cot.ext.dashboard_audit --html .runs/presentation/index.html

Builds the page with src/loops/dashboard.py build() (or reads --html), then lists every *.png, *.csv,
FINDINGS.md and RESULT.md under each tree (the figures/ mirror folder excluded) and reports which paths do not
appear anywhere in the HTML. Exits 1 if any PNG or any study directory (a directory holding FINDINGS.md or
RESULT.md) is not referenced; CSVs and findings files are reported but do not fail the audit. Standard library only.
"""
import argparse, importlib.util, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def page_html(path=None):
    if path:
        return Path(path).read_text(encoding="utf-8").replace("../../results/", "results/")
    spec = importlib.util.spec_from_file_location("dashboard", ROOT / "src/loops/dashboard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def audit(tree, page):
    base = ROOT / tree
    files = sorted(p for p in base.rglob("*") if p.is_file() and "figures" not in p.relative_to(base).parts[:1]
                   and (p.suffix in (".png", ".csv") or p.name in ("FINDINGS.md", "RESULT.md")))
    rel = lambda p: str(p.relative_to(ROOT))
    missing = {k: [] for k in ("png", "csv", "md")}
    counts = {k: 0 for k in missing}
    for p in files:
        k = {".png": "png", ".csv": "csv"}.get(p.suffix, "md")
        counts[k] += 1
        if rel(p) not in page:
            missing[k].append(rel(p))
    studies = sorted({p.parent for p in files if p.name in ("FINDINGS.md", "RESULT.md")})
    miss_dirs = [rel(d) for d in studies if f"<code>{d.name}</code>" not in page and rel(d) + "/" not in page]
    print(f"== {tree}")
    for k, lab in (("png", "PNG figures"), ("csv", "CSV files"), ("md", "FINDINGS.md / RESULT.md")):
        print(f"{lab}: {counts[k]} found, {counts[k] - len(missing[k])} referenced, {len(missing[k])} not referenced")
        for m in missing[k]:
            print(f"   missing {m}")
    print(f"study directories: {len(studies)} found, {len(studies) - len(miss_dirs)} referenced, {len(miss_dirs)} not referenced")
    for m in miss_dirs:
        print(f"   missing {m}/")
    return bool(missing["png"] or miss_dirs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trees", nargs="*", default=["results/injection/extensions"])
    ap.add_argument("--html", help="read this built page instead of calling dashboard.build()")
    a = ap.parse_args()
    page = page_html(a.html)
    print(f"page: {len(page.encode()) / 1e6:.2f} MB of HTML")
    bad = [audit(t, page) for t in a.trees]
    sys.exit(1 if any(bad) else 0)


if __name__ == "__main__":
    main()
