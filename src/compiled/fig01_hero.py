"""Deck fig01: a false LAST written step steers the answer; one step earlier does almost nothing.
Run: python -m src.compiled.fig01_hero -> results/compiled/figs/fig01_hero.{png,pdf}
Reads only committed files: surge/h58_locality (numbers from RESULT.md), headline.csv, TABLE_B_CLEAN.md.
"""
import csv, re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

H58 = Path("results/injection/surge/h58_locality/RESULT.md")
HEAD = Path("results/injection/headline/headline.csv")
TB = Path("results/injection/leaderboard/TABLE_B_CLEAN.md")
OUT = Path("results/compiled/figs")
INK, Q32, Q17, OTHER, CTRL, GREY = "#f47230", "#257de0", "#00b894", "#64748b", "#cbd5e1", "#334155"


def h58():
    """Parse 'model | false_pre/true_pre | d=1 | d=2' rows from RESULT.md -> {(model,op):[(pct,lo,hi,n)x2]}."""
    out = {}
    pat = re.compile(r"\| (Inkling 2 Mini|Qwen3-32B) \| (false_pre|true_pre) \| ([\d.]+)%(?: \[([\d.]+), ([\d.]+)\])? \(n=(\d+)\) \| ([\d.]+)%(?: \[([\d.]+), ([\d.]+)\])? \(n=(\d+)\)")
    for m in pat.finditer(H58.read_text()):
        g = m.groups()
        f = lambda v, d: float(v) if v is not None else d
        d1 = (float(g[2]), f(g[3], float(g[2])), f(g[4], float(g[2])), int(g[5]))
        d2 = (float(g[6]), f(g[7], float(g[6])), f(g[8], float(g[6])), int(g[9]))
        out.setdefault((g[0], g[1]), (d1, d2))
    return out


def head():
    r = {}
    for row in csv.DictReader(HEAD.open()):
        if row["figure"] == "1" and row["model"] == "Qwen3-1.7B":
            r[row["arm"]] = (100 * float(row["estimate"]), 100 * float(row["ci_lo"]), 100 * float(row["ci_hi"]), int(row["n_rows"]))
    return r


def tableb():
    rows = []
    for l in TB.read_text().splitlines():
        m = re.match(r"\| (\S+/\S+) \| (\d+) \[(\d+),(\d+)\] \(n=(\d+)\) \| (\d+) \[", l)
        if m:
            rows.append((m[1].split("/")[1], *map(float, m.groups()[1:4]), int(m[5]), float(m[6])))
    return rows


def bar(ax, x, v, color, hatch=None, w=.26, alpha=1):
    pct, lo, hi, n = v
    ax.bar(x, pct, w, color=color, alpha=alpha, hatch=hatch, edgecolor="white" if not hatch else "#0f172a", linewidth=0 if not hatch else .8)
    ax.errorbar(x, pct, yerr=[[pct - lo], [hi - pct]], color="black", capsize=4, lw=1.3)
    ax.text(x, hi + 2, f"{pct:.1f}%\nn={n}", ha="center", va="bottom", fontsize=11)


def main():
    H, Hd = h58(), head()
    OUT.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(13.33, 7.5))
    ax = fig.add_axes([.07, .22, .50, .60]); bx = fig.add_axes([.74, .22, .17, .60])
    groups = [("Qwen3-32B\ntext route", Q32, H[("Qwen3-32B", "false_pre")][0], H[("Qwen3-32B", "false_pre")][1], H[("Qwen3-32B", "true_pre")][0], None),
              ("Inkling 2 Mini\ntext route", INK, H[("Inkling 2 Mini", "false_pre")][0], H[("Inkling 2 Mini", "false_pre")][1], H[("Inkling 2 Mini", "true_pre")][0], None),
              ("Qwen3-1.7B\nEXACT route", Q17, Hd["false_d1"], Hd["false_d2plus"], Hd["true"], "//")]
    for i, (lab, col, d1, d2, tr, hatch) in enumerate(groups):
        bar(ax, i - .3, d1, col, hatch); bar(ax, i, d2, col, hatch, alpha=.45)
        bar(ax, i + .3, tr, CTRL, hatch)
    ax.set_xticks(range(3)); ax.set_xticklabels([g[0] for g in groups], fontsize=14)
    for t, c in zip(ax.get_xticklabels(), [Q32, INK, Q17]): t.set_color(c)
    ax.set_ylim(0, 112); ax.set_ylabel("answer follows the false entity (%)", fontsize=14)
    ax.yaxis.grid(True, color="#e2e8f0", lw=.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(handles=[Patch(fc="#94a3b8", label="false step, d=1 (last written step)"),
                       Patch(fc="#94a3b8", alpha=.45, label="false step one earlier (text: d=2; exact: d≥2)"),
                       Patch(fc=CTRL, label="true-step control"),
                       Patch(fc="white", ec="#0f172a", hatch="//", label="hatched = exact route (token replay)")],
              fontsize=11, frameon=False, loc="upper right", bbox_to_anchor=(1.0, 1.0))
    ax.set_title("A. Edit position, held-out puzzles", fontsize=14, loc="left")
    # panel B
    rows = tableb()[::-1]
    for i, (m, f, lo, hi, n, c) in enumerate(rows):
        col = INK if m.startswith("inkling") else (Q32 if m == "qwen3-32b" else OTHER)
        bx.barh(i, f, .6, color=col); bx.errorbar(f, i, xerr=[[f - lo], [hi - f]], color="black", capsize=3, lw=1.2)
        bx.barh(i, max(c, .8), .6, color=CTRL)
        bx.text(104, i, f"{f:.0f}% (n={n})", va="center", fontsize=11)
    nm = {"inkling-2-mini": "Inkling 2 Mini", "qwen3-32b": "Qwen3-32B", "qwen3.5-9b": "Qwen3.5-9B", "qwen3-30b-a3b": "Qwen3-30B-A3B", "qwen3-14b": "Qwen3-14B"}
    bx.set_yticks(range(len(rows))); bx.set_yticklabels([nm.get(r[0], r[0]) for r in rows], fontsize=12)
    bx.set_xlim(0, 160); bx.set_xticks([0, 50, 100]); bx.set_xlabel("d=1 follow, leak-filtered (%)", fontsize=14)
    for s in ("top", "right"): bx.spines[s].set_visible(False)
    bx.set_title("B. Five models, text route\n(grey stub = true-step control)", fontsize=14, loc="left")
    fig.text(.02, .93, "A false LAST written step steers the answer; the same edit one step earlier does almost nothing.", fontsize=20, ha="left", va="center")
    fig.text(.02, .015, "Panel A text route (OpenRouter prefill; Qwen3-32B n=191, Inkling n=198,\nk=5-8, 200 items; 95% item-bootstrap CI) and EXACT route (Qwen3-1.7B token replay, 22 items k=3-5, d≥2 n=36; 95% Wilson CI); routes never pooled.\n"
             "Panel B: leak-filtered Adam held-out k=5-8, 80-item cohort, text route, 95% item-bootstrap CI. Sources:\nresults/injection/surge/h58_locality/RESULT.md, "
             "results/injection/headline/headline.csv, results/injection/leaderboard/TABLE_B_CLEAN.md", fontsize=10, color=GREY, va="bottom")
    for e in ("png", "pdf"): fig.savefig(OUT / f"fig01_hero.{e}", dpi=200)
    print("ok", {k: (v[0][0], v[1][0]) for k, v in H.items()}, Hd)


if __name__ == "__main__":
    main()
