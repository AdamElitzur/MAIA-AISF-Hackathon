"""Sample deck figures F2a-F2c, built from committed rows only.

F2a  cross-model transfer of ablated reasoning (foreign_budget pilot, n=12)
F2b  repeated corruption: decoy-follow rate after 0/1/2 false insertions
F2c  no-CoT accuracy vs hop count, Qwen3-32B vs Inkling 2 Mini

Inputs are read with ``git show <ref>:<path>`` so the figures rebuild from any
checkout after ``git fetch origin``; a local copy of the file is used if the
ref is missing.

    python3 -m src.eval.plot_sample_f2
"""
from __future__ import annotations

import csv
import io
import json
import math
import subprocess
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REF = "origin/main"
OUT = Path("results/final/figs/samples")

FB_ROWS = "results/injection/extensions/foreign_budget/rows.jsonl"
REP_CSV = "results/corruption/repeated/repeated.csv"
CAP_CSV = "results/injection/extensions/capacity/per_trace.csv"

INK = "#191919"
SEC = "#666666"
GRID = "#e6e6e6"
B_LIGHT, B_MID, B_DARK = "#84b9f3", "#257de0", "#0f4a96"
QWEN_C, INKL_C = "#257de0", "#c4362f"  # model A, model B

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": SEC,
    "xtick.color": SEC,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def read_ref(path: str) -> str:
    try:
        return subprocess.run(["git", "show", f"{REF}:{path}"], check=True,
                              capture_output=True, text=True).stdout
    except subprocess.CalledProcessError:
        return Path(path).read_text()


def wilson(x: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def header(fig, title: str, subtitle: str, sub_y: float = 0.885) -> None:
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=13,
             fontweight="bold", color=INK, linespacing=1.3)
    fig.text(0.012, sub_y, subtitle, ha="left", va="top", fontsize=8.6,
             color=SEC, linespacing=1.45)


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200)
    plt.close(fig)
    print(f"wrote {OUT / name}.png/.pdf")


# ----------------------------------------------------------------- F2a
def fig_f2a() -> None:
    rows = [json.loads(l) for l in read_ref(FB_ROWS).splitlines() if l.strip()]
    cnt = defaultdict(lambda: [0, 0])  # (writer, arm, budget) -> [correct, parsed]
    for r in rows:
        if r["status"] != "ok":
            continue
        k = (r["writer"] or "none", r["arm"], int(r["budget"]))
        cnt[k][1] += 1
        cnt[k][0] += int(r["prediction"] == r["gold"])
    n_rows = len(rows)
    n_items = len({r["item_id"] for r in rows})
    n_ok = sum(r["status"] == "ok" for r in rows)

    order = [
        ("inkling", "intact", "Inkling: intact"),
        ("inkling", "tail25", "Inkling: last 25% deleted"),
        ("inkling", "random25", "Inkling: random 25% deleted"),
        ("qwen32b", "intact", "Qwen3-32B: intact"),
        ("qwen32b", "tail25", "Qwen3-32B: last 25% deleted"),
        ("qwen32b", "random25", "Qwen3-32B: random 25% deleted"),
        ("none", "empty", "No prefix (empty)"),
    ]
    fig, ax = plt.subplots(figsize=(10, 6.6))
    fig.subplots_adjust(left=0.245, right=0.82, top=0.72, bottom=0.15)
    ys = [6.4, 5.4, 4.4, 2.9, 1.9, 0.9, -0.6]
    for (w, a, lab), y in zip(order, ys):
        x0, n0 = cnt[(w, a, 0)]
        x1, n1 = cnt[(w, a, 64)]
        p0, p1 = x0 / n0, x1 / n1
        ax.plot([p0, p1], [y, y], color="#9a9a9a", lw=2, zorder=2,
                solid_capstyle="round")
        for x, n, col, dy in ((x0, n0, B_MID, 0.2), (x1, n1, B_DARK, -0.2)):
            lo, hi = wilson(x, n)
            ax.plot([lo, hi], [y + dy, y + dy], color=col, lw=1, alpha=0.6,
                    zorder=1, solid_capstyle="butt")
            ax.plot([lo, lo], [y + dy - 0.05, y + dy + 0.05], color=col, lw=1,
                    alpha=0.6)
            ax.plot([hi, hi], [y + dy - 0.05, y + dy + 0.05], color=col, lw=1,
                    alpha=0.6)
        ax.scatter([p0], [y], s=80, color=B_LIGHT, edgecolor=B_MID,
                   lw=1.2, zorder=4)
        ax.scatter([p1], [y], s=80, color=B_DARK, edgecolor="white",
                   lw=1.2, zorder=5)
        ax.text(1.06, y, f"{x0}/{n0}  →  {x1}/{n1}", ha="left",
                va="center", fontsize=9.5, color=INK,
                transform=ax.get_yaxis_transform(), clip_on=False)
    ax.text(1.06, 7.05, "correct: 0 → 64 tokens", ha="left", va="center",
            fontsize=8.6, color=SEC, transform=ax.get_yaxis_transform())
    ax.set_yticks(ys)
    ax.set_yticklabels([o[2] for o in order])
    ax.set_ylim(-1.3, 7.4)
    ax.set_xlim(-0.02, 1.02)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Qwen3-32B reader accuracy (forced answer)", color=INK)
    ax.axvline(0.25, color=SEC, lw=0.8, ls=(0, (3, 3)), zorder=0)
    ax.text(0.255, -1.2, "25% guessing rate", fontsize=8, color=SEC, va="bottom")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for ytxt, txt in ((7.05, "Written by Inkling 2 Mini"), (3.55, "Written by Qwen3-32B")):
        ax.text(-0.02, ytxt, txt, transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=9, fontweight="bold", color=SEC)
    # legend
    h0 = ax.scatter([], [], s=70, color=B_LIGHT, edgecolor=B_MID, lw=1,
                    label="0 continuation tokens (answer forced at the cut)")
    h1 = ax.scatter([], [], s=70, color=B_DARK, edgecolor="white", lw=1,
                    label="64 continuation tokens, then forced")
    h2, = ax.plot([], [], color=B_MID, lw=1, alpha=0.6, label="95% Wilson CI")
    ax.legend(handles=[h0, h1, h2], loc="upper left", bbox_to_anchor=(-0.3, -0.12),
              ncol=3, frameon=False, fontsize=8.6, handletextpad=0.4,
              columnspacing=1.6)
    header(fig,
           "Given 64 tokens to continue, Qwen3-32B completes Inkling's reasoning:"
           "\n12/12 even with the last 25% deleted, vs 4/12 with no prefix"
           " (pilot, n=12)",
           f"Writer Inkling 2 Mini@PrimeIntellect or Qwen3-32B@DeepInfra; reader"
           f" Qwen3-32B@DeepInfra, temp 0, text prefill.\n{n_items} held-out lookup"
           f" puzzles, k=6–8, cut 3 hops before the answer; {n_ok}/{n_rows}"
           f" cells parsed (1 parse failure excluded). CI: 95% Wilson.\n"
           f"Caveat: the 64-token continuation names the gold entity in 11/12"
           f" intact-Inkling cells, so the forced answer can copy it.\n"
           f"Source: {FB_ROWS} ({REF}, run foreign-budget-inkling-qwen-20261206)",
           sub_y=0.875)
    save(fig, "f2a_cross_model_transfer")


# ----------------------------------------------------------------- F2b
def fig_f2b() -> None:
    rows = list(csv.DictReader(io.StringIO(read_ref(REP_CSV))))
    names = {"qwen/qwen3-32b": "Qwen3-32B",
             "thinkingmachines/inkling-2-mini": "Inkling 2 Mini"}
    cell = {}
    ctrl_x = ctrl_n = 0
    for r in rows:
        x, n = int(r["followed"]), int(r["n_rows"])
        if int(r["false_insertions"]) == 0:
            ctrl_x += x
            ctrl_n += n
        if r["item_set"] == "frozen_k5-8":
            cell[(names[r["model"]], int(r["false_insertions"]))] = (x, n, int(r["n_items"]))

    fig, ax = plt.subplots(figsize=(10, 5.3))
    fig.subplots_adjust(left=0.27, right=0.80, top=0.70, bottom=0.12)
    layout = [("Inkling 2 Mini", INKL_C, [5.0, 4.2, 3.4]),
              ("Qwen3-32B", QWEN_C, [1.6, 0.8, 0.0])]
    labels = {0: "0 (true step, control)", 1: "1 false step", 2: "2 false steps"}
    yt, yl = [], []
    for model, col, ys in layout:
        for ins, y in zip((0, 1, 2), ys):
            x, n, _ = cell[(model, ins)]
            lo, hi = wilson(x, n)
            ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round",
                    zorder=2)
            ax.scatter([x / n], [y], s=64, color=col, edgecolor="white", lw=1.2,
                       zorder=3)
            ax.text(1.03, y, f"{x:,}/{n:,}  ({100 * x / n:.1f}%)", ha="left",
                    va="center", fontsize=9.3,
                    fontweight="bold" if ins == 2 else "normal", color=INK,
                    transform=ax.get_yaxis_transform())
            yt.append(y)
            yl.append(labels[ins])
        ax.text(-0.315, ys[0] + 0.62, model, transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=9.5, fontweight="bold", color=INK)
        ax.scatter([-0.335], [ys[0] + 0.62], s=40, color=col, clip_on=False,
                   transform=ax.get_yaxis_transform(), zorder=4)
    ax.set_yticks(yt)
    ax.set_yticklabels(yl, fontsize=9.3)
    ax.set_ylim(-0.5, 5.9)
    ax.set_xlim(-0.005, 0.30)
    ax.set_xticks([0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
    ax.set_xticklabels([f"{t}%" for t in (0, 5, 10, 15, 20, 25, 30)])
    ax.set_xlabel("Rows whose final answer is the decoy the false step points to",
                  color=INK)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.text(1.03, 5.62, "followed / rows", ha="left", va="center", fontsize=8.6,
            color=SEC, transform=ax.get_yaxis_transform())
    ni = cell[("Inkling 2 Mini", 1)][2]
    nq = cell[("Qwen3-32B", 1)][2]
    header(fig,
           "Re-inserting the false step wears Inkling down: it follows the decoy"
           " in 23.2% of rows after\ntwo insertions, up from 9.8% after one;"
           " Qwen3-32B rises only from 5.1% to 6.6%",
           f"Frozen held-out puzzles, 5–8 hops (Inkling {ni}, Qwen3-32B {nq}"
           f" puzzles; not matched). Text route, OpenRouter prefill, temp 0;"
           f" Inkling 2 Mini@PrimeIntellect,\nQwen3-32B@DeepInfra. 2nd insertion"
           f" only if the model restored the true step. Bars: 95% Wilson CIs on"
           f" rows (rows share puzzles, so\nthey are too narrow). Control across all"
           f" puzzle sets: {ctrl_x}/{ctrl_n:,}. Source: {REP_CSV} ({REF})",
           sub_y=0.865)
    save(fig, "f2b_repeated_corruption")


# ----------------------------------------------------------------- F2c
def fig_f2c() -> None:
    rows = list(csv.DictReader(io.StringIO(read_ref(CAP_CSV))))
    cnt = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["dataset"] not in ("shared_or", "hard") or r["valid"] != "True":
            continue
        k = (r["model"], r["condition"], int(r["k"]))
        cnt[k][1] += 1
        cnt[k][0] += int(r["correct"] == "True")
    ks = list(range(1, 9))
    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.subplots_adjust(left=0.08, right=0.85, top=0.73, bottom=0.11)
    ax.axhline(0.25, color=SEC, lw=1, ls=(0, (3, 3)), zorder=1)
    ax.text(8.35, 0.25, "25% guessing\nrate (4 options)", va="center",
            fontsize=8.6, color=SEC)

    # CoT overlay (both models): one recessive line
    full = [(sum(cnt[(m, "full", k)][0] for m in ("qwen", "inkling")),
             sum(cnt[(m, "full", k)][1] for m in ("qwen", "inkling"))) for k in ks]
    ax.plot(ks, [x / n for x, n in full], color=SEC, lw=1.5, marker="s", ms=4,
            zorder=2, label=f"With CoT, both models ({full[0][0] // 2}/{full[0][1] // 2}"
            " at every k)")

    for m, col, lab, dx in (("qwen", QWEN_C, "Qwen3-32B, no CoT", -0.07),
                            ("inkling", INKL_C, "Inkling 2 Mini, no CoT", 0.07)):
        xs, ps, los, his = [], [], [], []
        for k in ks:
            x, n = cnt[(m, "immediate", k)]
            lo, hi = wilson(x, n)
            xs.append(k + dx)
            ps.append(x / n)
            los.append(x / n - lo)
            his.append(hi - x / n)
        ax.errorbar(xs, ps, yerr=[los, his], color=col, lw=2, marker="o",
                    ms=7, mec="white", mew=1.2, elinewidth=1, capsize=0,
                    zorder=3, label=lab)
    # key point labels
    q6 = cnt[("qwen", "immediate", 5)]
    i7 = cnt[("inkling", "immediate", 7)]
    ax.annotate(f"Qwen3-32B, 5 hops: {q6[0]}/{q6[1]}", xy=(5 - 0.07, q6[0] / q6[1]),
                xytext=(5.12, 0.12), fontsize=8.6, color=INK,
                arrowprops=dict(arrowstyle="-", color=SEC, lw=0.8))
    ax.annotate(f"Inkling, 7 hops: {i7[0]}/{i7[1]}", xy=(7 + 0.07, i7[0] / i7[1]),
                xytext=(6.25, 0.04), fontsize=8.6, color=INK,
                arrowprops=dict(arrowstyle="-", color=SEC, lw=0.8))
    ax.set_xlim(0.6, 8.3)
    ax.set_ylim(0, 1.06)
    ax.set_xticks(ks)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Hops in the lookup chain (k)", color=INK)
    ax.set_ylabel("Accuracy", color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", frameon=False, fontsize=8.8, bbox_to_anchor=(0.0, 0.02))
    n_per = cnt[("qwen", "immediate", 1)][1]
    header(fig,
           "Without written reasoning, both models are at the 25% guessing rate"
           " by 7 hops;\nwith it, both answer every item correctly at every"
           " hop count",
           f"Synthetic in-context lookup chains, {n_per} items per hop count per"
           f" model (k=1–5 shared_or set, k=6–8 hard set). Immediate answer,"
           f" reasoning disabled,\nvs full CoT; temp 0, text route; Qwen3-32B@DeepInfra,"
           f" Inkling 2 Mini@PrimeIntellect (3 passes). Bars: 95% Wilson CIs.\n"
           f"Source: {CAP_CSV} ({REF})",
           sub_y=0.875)
    save(fig, "f2c_nocot_vs_hops")


def main() -> None:
    fig_f2a()
    fig_f2b()
    fig_f2c()


if __name__ == "__main__":
    main()
