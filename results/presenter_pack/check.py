#!/usr/bin/env python3
"""Regenerate results/presenter_pack/INDEX.md from results/SHARED_RESULTS.md.

The index adds no numbers of its own. It checks that every figure the shared
page cites exists on origin/main (or names the branch that holds it), and lists
figures on main that no claim on the shared page covers, so their n and route
are unstated.

    git fetch origin && python3 results/presenter_pack/check.py
"""
import re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = "results/SHARED_RESULTS.md"
OUT = ROOT / "results/presenter_pack/INDEX.md"
E4 = "origin/claude/exciting-edison-xm96pe"
BACKUPS = [
    ("results/final/figs/fig_loops_grid_pct.png", "At the trained 3 passes, cutting 25% from the end drops Inkling from 71% to 48%; deleting 25% at random keeps 65%; 5 passes add nothing; 1 pass stays at 25–40%."),
    ("results/final/figs/fig_loops_grid.png", "Formatting edits are harmless (69–72%); reordering or removing entities hurts (38–52%); only 3-pass text read at 3 passes reaches 57/80."),
]
SHORT = {"e4_scale/": "results/injection/text_route/e4_scale/",
         "extensions/": "results/injection/extensions/",
         "text_route/": "results/injection/text_route/",
         "mechanism/": "results/injection/extensions/mechanism/",
         "figpack/": "results/injection/extensions/figpack/",
         "coherentchain/": "results/injection/extensions/coherentchain/"}


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def full(p):
    for k, v in SHORT.items():
        if p.startswith(k):
            return v + p[len(k):]
    return p


def main():
    # Prefer main; fall back to tab e4's branch (single writer) if main lacks the deck plan yet.
    src = "origin/main"
    text = git("show", f"origin/main:{SHARED}") or (ROOT / SHARED).read_text()
    if "## Deck plan" not in text:
        e4 = git("show", f"{E4}:{SHARED}")
        if "## Deck plan" in e4:
            src, text = E4, e4
    on_main = set(git("ls-tree", "-r", "--name-only", "origin/main", "results/").split("\n"))
    branches = [b for b in git("branch", "-r", "--format=%(refname:short)").split() if b not in ("origin/main", "origin/HEAD")]

    # Walk the page: remember the current section and slide/claim row for each cited figure.
    cited, section = [], ""
    for line in text.splitlines():
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
        prev_dir = ""
        for p in re.findall(r"`([^`\s]+(?:\.(?:png|svg|pdf|md|csv)|/|\*))`", line):
            if p.endswith("SHARED_RESULTS.md") or section.startswith("Deck plan") and (line.startswith("**Do not show") or "STALE" in line and not line.startswith("| ")):
                continue
            if "/" not in p:  # bare filename: same folder as the previous path in this row
                p = prev_dir + p
            p = full(p)
            prev_dir = p if p.endswith("/") else p.rsplit("/", 1)[0] + "/"
            row = line.split("|")
            label = f"{row[1].strip()}. {row[2].strip()}" if line.startswith("| ") and row[1].strip().isdigit() else row[1].strip()[:90] if line.startswith("|") else line.strip("- ")[:90]
            cited.append((section, label, p))

    def matches(p, f):
        if p.endswith("*"):
            return f.startswith(p[:-1])
        return f == p or f.startswith(p.rstrip("/") + "/")

    trees = {b: set(git("ls-tree", "-r", "--name-only", b).split("\n")) for b in ["origin/main", *branches]}

    def resolve(p):
        if any(matches(p, f) for t in trees.values() for f in t):
            return p
        if p.endswith("/"):  # short folder name: the unique folder on main ending with it
            hit = sorted({f[:f.index("/" + p) + len(p) + 1] for f in trees["origin/main"] if "/" + p in f})
            return hit[0] if len(hit) == 1 else p
        if p.endswith("*"):
            return p
        name = "/" + p.rsplit("/", 1)[-1]
        for t in trees.values():
            hit = sorted(f for f in t if f.endswith(name))
            if len(hit) == 1:
                return hit[0]
        return p

    cited = [(s, l, resolve(p)) for s, l, p in cited]

    def where(p):
        if any(matches(p, f) for f in trees["origin/main"]):
            return "main"
        for b in branches:
            if git("cat-file", "-t", f"{b}:{p.rstrip('/*')}").strip():
                return b.replace("origin/", "")
        return None

    figs_main = sorted(f for f in on_main if re.search(r"\.(png|svg)$", f))
    cited_paths = {p for _, _, p in cited}
    # A figure is covered if a claim cites it, its folder, or its run folder (one above analysis/).
    roots = {p if p.endswith(("/", "*")) else p.rsplit("/", 1)[0] + "/" for p in cited_paths}
    covered = lambda f: f in cited_paths or any(matches(r, f) or matches(r, f.replace("/analysis/", "/")) for r in roots)
    uncited = [f for f in figs_main if f not in cited_paths]
    orphan = [f for f in figs_main if not covered(f)]
    groups = {}
    for f in orphan:
        d = re.sub(r"/analysis$", "", str(Path(f).parent))
        groups.setdefault(d, []).append(f)

    L = ["# Presenter pack: index for the 4:00 PM EST consolidation",
         "",
         "**Draft for the Lead (Alan owns the deck and `writeup/PITCH.md`).** This page adds no numbers.",
         f"Every claim, n, cohort, route, interval and command lives in [`{SHARED}`](../SHARED_RESULTS.md) (single writer: francesco-claude tab e4).",
         "Correct a number there, not here, via a `finding: to shared-results — …` board note.",
         "",
         "**Audit:** [`AUDIT.md`](AUDIT.md) re-checks every section of the shared page against the committed data (8 corrections, most urgent: the one-sentence result should say 1.7–5.9%, not 2.6–5.9%) and drafts rows for the uncovered figures below.",
         "",
         f"Regenerate after each merge: `git fetch origin && python3 results/presenter_pack/check.py` (source: `{src}` @ `{git('rev-parse', '--short', src).strip()}`).",
         "",
         *([f"**Every experiment:** [`results/final/ALL_EXPERIMENTS.md`](../final/ALL_EXPERIMENTS.md) and [`all_experiments.csv`](../final/all_experiments.csv) (catalogue for the Lead); see also [`FINAL_RESULTS.md`](../final/FINAL_RESULTS.md), [`CORRECTIONS.md`](../final/CORRECTIONS.md) and [`catalog/`](../final/catalog/).", ""]
           if "results/final/ALL_EXPERIMENTS.md" in trees["origin/main"] else []),
         *(["**Plain-English summary:** [`results/final/SUMMARY.md`](../final/SUMMARY.md); every figure on one local page: [`SUMMARY.html`](../final/SUMMARY.html) (open it from a checkout).", ""]
           if "results/final/SUMMARY.md" in trees["origin/main"] else []),
         *(["**The one plain-language summary:** [`results/compiled/HUMAN_SUMMARY.md`](../compiled/HUMAN_SUMMARY.md)"
             + ("; the one gallery: [`FIGURES/index.html`](../../FIGURES/index.html) (open locally)" if "FIGURES/index.html" in trees["origin/main"] else "") + ".", ""]
           if "results/compiled/HUMAN_SUMMARY.md" in trees["origin/main"] else []),
         *(["**Every result on one page:** `python3 src/loops/dashboard.py` (serves http://localhost:8791; section 11 lists every experiment, figure and board finding).", ""]),
         *(["**All figures in one place:** [`FIGURES/README.md`](../../FIGURES/README.md) (captions and source paths; the deck set is `FIGURES/01_deck/`).", ""]
           if "FIGURES/README.md" in trees["origin/main"] else []),
         "## Deck plan v2: slide figures", "",
         "Order and takeaways come from *Deck plan v2* on the shared page (Alan, as Lead and presenter, has final say). The *Do not show* list there is excluded here.", "",
         "| slide | takeaway | file | on main? |", "|---|---|---|---|"]
    missing = 0
    deck = [c for c in cited if c[0].startswith("Deck plan")]
    rest = [c for c in cited if not c[0].startswith("Deck plan")]
    last = None
    for sec, label, p in deck:
        w = where(p)
        status = "yes" if w == "main" else f"**no**, on `{w}`" if w else "**missing**"
        missing += w != "main"
        n, _, t = label.partition(". ") if label[:1].isdigit() else ("backup", "", label)
        L.append(f"| {n if n != last else ''} | {t[:110] if n != last and n != 'backup' else ''} | `{p}` | {status} |")
        last = n
    # Extra deck backups sent by tab e4 (captions are theirs, quoted verbatim).
    L += ["", "### Extra backups from tab e4 (Inkling loops grids)", "",
          "Run IDs `square-20261206-154621`, `forced-20261206-153542`; n=80 per cell, hops 5–8, chance 25%; exact route. Rebuild: `python3 -m src.eval.plot_loops_grid`.", "",
          "| file | caption (tab e4) | on main? |", "|---|---|---|"]
    for p, cap in BACKUPS:
        w = where(p)
        L.append(f"| `{p}` (+ .pdf) | {cap} | {'yes' if w == 'main' else f'**no**, on `{w}`' if w else '**missing**'} |")
    L += ["", "## Every cited figure, by section (with n, cohort and route on the shared page)", "",
          "| section | claim | file | on main? |", "|---|---|---|---|"]
    for sec, label, p in rest:
        w = where(p)
        status = "yes" if w == "main" else f"**no**, on `{w}`" if w else "**missing**"
        missing += w != "main"
        sec_short = re.sub(r"\s*\(.*\)$", "", sec)[:42]
        L.append(f"| {sec_short} | {label} | `{p}` | {status} |")
    L += ["", f"{len(cited)} cited files; {missing} not yet on main.", "",
          "## Flags", "",
          "- **Leaderboard** (`results/injection/leaderboard/`): audit fixes applied; rank only within the 80-item cohort. Do not compare its ranks with the 200-item tab e4 cohort or the 350-row headline.",
          "- **Routes are never pooled.** Text = OpenRouter assistant prefill; exact = native token replay (Qwen3-1.7B, Inkling loops). Each slide states which.",
          "- **Pending:** see *In flight* on the shared page. Deck figures marked **no** above need their branch merged to main before 5:00.",
          "",
          f"## Figures on main with no claim on the shared page ({len(orphan)} in {len(groups)} folders)", "",
          "These have **no stated n or route**. Do not put one on a slide until its owner adds a row to the shared page.", ""]
    L += [f"- `{d}/`: {len(fs)} figure{'s' if len(fs) > 1 else ''} ({', '.join(sorted({Path(f).stem for f in fs})[:6])}{'…' if len(fs) > 6 else ''})"
          for d, fs in sorted(groups.items())] or ["- none"]
    L += ["", f"Covered by a cited folder but not cited by file: {len(uncited) - len(orphan)} figures (per-arm breakdowns)."]
    OUT.write_text("\n".join(L) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {len(cited)} cited, {missing} not on main, {len(orphan)} uncovered figures")


if __name__ == "__main__":
    main()
