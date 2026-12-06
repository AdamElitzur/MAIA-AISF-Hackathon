"""Local, human-readable summary + every figure.
Run: python -m src.compiled.human_summary
 -> results/compiled/HUMAN_SUMMARY.md  (plain-language summary; parts from each tab, merged verbatim)
 -> FIGURES/ALL_FIGURES.md             (every PNG on main + branch-only PNGs, linked in place)
 -> FIGURES/index.html                 (open locally in a browser: summary on top, gallery of every figure below)
 -> FIGURES/10_branch_only/            (copies of figures that exist only on lane branches)
"""
import html, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "FIGURES"
PARTS = ["ui.md", "tab_a.md", "adam.md", "milly.md", "alan.md", "arjun.md", "e4.md", "extensions.md"]
BRANCHES = ["origin/main", "origin/claude/exciting-edison-xm96pe", "origin/claude/charming-brahmagupta-z40xxc", "origin/alan/replay", "origin/arjun/ablation", "origin/adam/data", "origin/milly/loops"]
LANE_BRANCHES = ["origin/milly/loops", "origin/adam/data", "origin/alan/replay", "origin/arjun/ablation", "origin/milly/proposal",
                 "origin/claude/exciting-edison-xm96pe", "origin/claude/charming-brahmagupta-z40xxc", "origin/claude/determined-darwin-ntdnix"]
DNC = re.compile(r"(text_route/[^/]+/fig_injection\.png|or_text_prefill_v1|qwen17-frozen-pilot|text_route/adam_heldout_h58/)")


def git(*a, binary=False):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def part(name):
    f = ROOT / "results/compiled/summary_parts" / name
    if f.is_file():
        return f.read_text()
    for b in BRANCHES:
        t = git("show", f"{b}:results/compiled/summary_parts/{name}")
        if t.strip():
            return t
    return ""


def main():
    git("fetch", "-q", "origin")
    on_main = sorted(p for p in git("ls-files", "*.png").split("\n") if p and not p.startswith("FIGURES/"))
    branch_only = []
    main_set = set(git("ls-tree", "-r", "--name-only", "origin/main").split("\n")) | set(on_main)
    for b in LANE_BRANCHES:
        for p in git("ls-tree", "-r", "--name-only", b).split("\n"):
            if p.endswith(".png") and p not in main_set:
                dst = FIG / "10_branch_only" / b.split("/", 1)[1].replace("/", "_") / p.replace("/", "__")
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(git("show", f"{b}:{p}", binary=True))
                branch_only.append((b, p, dst))
    groups = {}
    for p in on_main:
        key = "/".join(p.split("/")[:3]) if p.startswith("results/injection/") else "/".join(p.split("/")[:2])
        groups.setdefault(key, []).append(p)
    # summary
    parts = [(n, part(n)) for n in PARTS]
    have = [n for n, t in parts if t.strip()]
    head = ["# Plain-language summary of the hackathon results", "",
            "**Question.** When a model writes out its reasoning before answering, does the answer actually depend on that written reasoning? If so, which part? We tested this by editing the reasoning and watching the answer.",
            "",
            "**Short answer.** On multi-step puzzles the answer is read off the *last steps the model wrote*. Cut or falsify the end of the reasoning and the answer changes; damage earlier parts and it barely moves. Models usually fix a false step if allowed to keep thinking, but only when the true facts are in front of them. Changing a fact in the prompt moves the answer even though the written reasoning looks fine, so reading the reasoning alone is not enough to catch tampering. Extra silent computation (Inkling's internal loop passes) lets a model finish steps it never wrote.",
            "",
            f"**Where to look.** Every figure: `FIGURES/index.html` (open in a browser) or `FIGURES/ALL_FIGURES.md`. Deck figures: `FIGURES/01_deck/`. Full numbers: `results/injection/writeup/REPORT.md`. Every experiment: `results/compiled/LEDGER.md`. Number audit: `results/compiled/CLAIMS_CHECK.md`. Longer plain-English version (tab e4): `results/final/SUMMARY.md`. Extensions long version: `results/injection/extensions/SUMMARY_PLAIN.md`.",
            "", f"_Sections below are written by each tab and merged verbatim ({', '.join(have) or 'tab A only'}). Missing at build time: {', '.join(n for n, t in parts if not t.strip()) or 'none'}._", ""]
    body = "\n\n---\n\n".join(t.strip() for n, t in parts if t.strip())
    md = "\n".join(head) + "\n" + body + "\n"
    (ROOT / "results/compiled/HUMAN_SUMMARY.md").write_text(md)
    # ALL_FIGURES.md
    L = ["# Every figure", "", f"{len(on_main)} figures on main (linked in place) + {len(branch_only)} only on lane branches (copied to `10_branch_only/`). "
         "**DNC** = do-not-cite (legacy or superseded). Curated copies with captions: `README.md`. Gallery: `index.html`.", ""]
    for g, ps in sorted(groups.items()):
        L.append(f"## {g} ({len(ps)})")
        L += [f"- [{p}](../{p})" + (" **DNC**" if DNC.search(p) else "") for p in ps]
        L.append("")
    if branch_only:
        L.append(f"## branch-only ({len(branch_only)})")
        L += [f"- [{b}:{p}]({d.relative_to(FIG)})" for b, p, d in branch_only]
    (FIG / "ALL_FIGURES.md").write_text("\n".join(L) + "\n")
    # index.html (local gallery)
    def md2html(t):
        out = []
        for line in t.split("\n"):
            e = html.escape(line)
            e = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e); e = re.sub(r"`(.+?)`", r"<code>\1</code>", e); e = re.sub(r"_(.+?)_", r"<i>\1</i>", e)
            if line.startswith("# "): out.append(f"<h1>{e[2:]}</h1>")
            elif line.startswith("## "): out.append(f"<h2>{e[3:]}</h2>")
            elif line.startswith("- "): out.append(f"<li>{e[2:]}</li>")
            elif line.strip() == "---": out.append("<hr>")
            elif line.strip(): out.append(f"<p>{e}</p>")
        return "\n".join(out)
    cards = []
    for g, ps in sorted(groups.items()):
        cards.append(f"<h2 id='{html.escape(g)}'>{html.escape(g)} ({len(ps)})</h2><div class=g>")
        for p in ps:
            dnc = " <span class=dnc>do-not-cite</span>" if DNC.search(p) else ""
            cards.append(f"<figure><a href='../{html.escape(p)}'><img loading=lazy src='../{html.escape(p)}'></a><figcaption>{html.escape(p)}{dnc}</figcaption></figure>")
        cards.append("</div>")
    if branch_only:
        cards.append(f"<h2>branch-only ({len(branch_only)})</h2><div class=g>")
        for b, p, d in branch_only:
            r = d.relative_to(FIG)
            cards.append(f"<figure><a href='{html.escape(str(r))}'><img loading=lazy src='{html.escape(str(r))}'></a><figcaption>{html.escape(b)}:{html.escape(p)}</figcaption></figure>")
        cards.append("</div>")
    toc = " · ".join(f"<a href='#{html.escape(g)}'>{html.escape(g.split('/')[-1])}</a>" for g in sorted(groups))
    css = ("body{font:15px/1.5 system-ui,sans-serif;max-width:1400px;margin:24px auto;padding:0 16px;color:#1e293b}"
           ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}figure{margin:0;border:1px solid #e2e8f0;border-radius:8px;padding:8px}"
           "img{width:100%;background:#fff}figcaption{font-size:12px;color:#475569;word-break:break-all}.dnc{color:#b91c1c;font-weight:600}"
           "code{background:#f1f5f9;padding:1px 4px;border-radius:4px}.sum{border:1px solid #cbd5e1;border-radius:10px;padding:8px 20px;background:#f8fafc}")
    page = (f"<!doctype html><meta charset=utf-8><title>All figures and plain-language summary</title><style>{css}</style>"
            f"<div class=sum>{md2html(md)}</div><h1>Every figure ({len(on_main) + len(branch_only)})</h1>"
            f"<p>Curated deck set with captions: <a href='README.md'>README.md</a> · <a href='01_deck/'>01_deck/</a>. Jump: {toc}</p>" + "".join(cards))
    (FIG / "index.html").write_text(page)
    print(f"summary parts: {have}; figures: {len(on_main)} on main + {len(branch_only)} branch-only")


if __name__ == "__main__":
    main()
