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
SHORT = {"e4_scale/": "results/injection/text_route/e4_scale/",
         "extensions/": "results/injection/extensions/",
         "text_route/": "results/injection/text_route/",
         "mechanism/": "results/injection/extensions/mechanism/"}


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def full(p):
    for k, v in SHORT.items():
        if p.startswith(k):
            return v + p[len(k):]
    return p


def main():
    text = git("show", f"origin/main:{SHARED}") or (ROOT / SHARED).read_text()
    on_main = set(git("ls-tree", "-r", "--name-only", "origin/main", "results/").split("\n"))
    branches = [b for b in git("branch", "-r", "--format=%(refname:short)").split() if b not in ("origin/main", "origin/HEAD")]

    # Walk the page: remember the current section and slide/claim row for each cited figure.
    cited, section = [], ""
    for line in text.splitlines():
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
        prev_dir = ""
        for p in re.findall(r"`([^`\s]+(?:\.(?:png|svg|pdf|md|csv)|/|\*))`", line):
            if p.endswith("SHARED_RESULTS.md"):
                continue
            if "/" not in p:  # bare filename: same folder as the previous path in this row
                p = prev_dir + p
            p = full(p)
            prev_dir = p if p.endswith("/") else p.rsplit("/", 1)[0] + "/"
            row = line.split("|")
            label = row[2].strip() if line.startswith("| ") and row[1].strip().isdigit() else row[1].strip()[:90] if line.startswith("|") else line.strip("- ")[:90]
            cited.append((section, label, p))

    def matches(p, f):
        if p.endswith("*"):
            return f.startswith(p[:-1])
        return f == p or f.startswith(p.rstrip("/") + "/")

    def where(p):
        if any(matches(p, f) for f in on_main):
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
         f"Regenerate after each merge: `git fetch origin && python3 results/presenter_pack/check.py` (main @ `{git('rev-parse', '--short', 'origin/main').strip()}`).",
         "",
         "## Deck order and figure status", "",
         "| section | slide or claim | file | on main? |", "|---|---|---|---|"]
    missing = 0
    for sec, label, p in cited:
        w = where(p)
        status = "yes" if w == "main" else f"**no**, on `{w}`" if w else "**missing**"
        missing += w != "main"
        sec_short = re.sub(r"\s*\(.*\)$", "", sec)[:42]
        L.append(f"| {sec_short} | {label} | `{p}` | {status} |")
    L += ["", f"{len(cited)} cited files; {missing} not yet on main.", "",
          "## Flags", "",
          "- **Leaderboard** (`results/injection/leaderboard/`): audit fixes applied; rank only within the 80-item cohort. Do not compare its ranks with the 200-item tab e4 cohort or the 350-row headline.",
          "- **Routes are never pooled.** Text = OpenRouter assistant prefill; exact = native token replay (Qwen3-1.7B, Inkling loops). Each slide states which.",
          "- **Pending:** Alan's exact continue-from-edit rerun (no ETA posted), Milly's loops panels (~4:00–4:10), tab A leaderboard v2 (~3:50), tab B merge after 4:10. See *In flight* on the shared page.",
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
