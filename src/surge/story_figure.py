"""Composite 2x2 story figure. Analysis only; reads existing CSV/JSONL.
Run: python -m src.surge.story_figure   (needs origin/milly/loops fetched for panel D)"""
import subprocess, io
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUT = "results/injection/surge/story_figure/"
plt.rcParams.update({"font.size": 16, "axes.titlesize": 17, "axes.labelsize": 16,
                     "xtick.labelsize": 16, "ytick.labelsize": 16, "legend.fontsize": 15,
                     "axes.spines.top": False, "axes.spines.right": False})
QW, IK, Q17 = "#0072B2", "#E69F00", "#CC79A7"   # Okabe-Ito
GREY = "#555555"

# ---- A
tr = pd.concat([pd.read_json(f".runs/{d}/traces.jsonl", lines=True) for d in ("shared_or", "hard")])
tr["k"] = tr.item_id.str.extract(r"k(\d+)")[0].astype(int)
tr["m"] = tr.model.map({"qwen/qwen3-32b": "Qwen3-32B", "thinkingmachines/inkling-2-mini": "Inkling 2 Mini"})
A = tr.groupby(["m", "mode", "k"]).correct.agg(["mean", "size"]).reset_index()

# ---- B
h = pd.read_csv("results/injection/headline/headline.csv")
h = h[(h.figure == 1) & h.cohort.isin(["pooled3", "heldout_k3-5_22items"])]

# ---- C
cl = pd.read_csv("results/injection/cliff/cliff_table.csv")
cl = cl[~cl.model.str.contains("k=")]

# ---- D
raw = subprocess.check_output(["git", "show", "origin/milly/loops:results/loops/native/forced_pre_rows.jsonl"]).decode()
d = pd.read_json(io.StringIO(raw), lines=True)
d = d[(d.hop_count >= 5) & (d.status == "ok")]
def cnt(arm, lc):
    s = d[(d.arm == arm) & (d.loop_count == lc)]
    return int(s.correct.sum()), len(s)
D = {  # series -> {reader passes: (c, n)}
    "Written by 3 passes": {1: cnt("pre_cross_from3_identity", 1), 3: cnt("pre_identity", 3)},
    "Written by 1 pass": {1: cnt("pre_identity", 1), 3: cnt("pre_cross_from1_identity", 3)},
    "No reasoning": {1: cnt("forced_immediate", 1), 3: cnt("forced_immediate", 3)},
}

fig, ax = plt.subplots(2, 2, figsize=(20, 13.5))

# A
a = ax[0, 0]
for m, c in (("Qwen3-32B", QW), ("Inkling 2 Mini", IK)):
    s = A[(A.m == m) & (A["mode"] == "no_cot")]
    a.plot(s.k, s["mean"] * 100, "o--", color=c, lw=3, ms=10, label=f"{m}, no CoT")
a.plot(range(1, 9), [100] * 8, "o-", color=GREY, lw=3, ms=9, label="Full CoT (both models)")
a.axvspan(4.5, 8.5, color="#eeeeee", zorder=0)
a.set_xlabel("Hops needed (k)"); a.set_ylabel("Accuracy (%)"); a.set_ylim(0, 108); a.set_xticks(range(1, 9))
a.set_title("A. Written reasoning is needed from ~5 hops", loc="left", fontweight="bold")
a.legend(loc="lower left", frameon=False)
a.text(0.99, 0.58, "text route, OpenRouter prefill\nsynthetic hop puzzles, 4-way MC\nn=30 items per point", transform=a.transAxes, ha="right", va="top", fontsize=16, color=GREY)

# B
b = ax[0, 1]
arms = [("false_d1", "False step\nat d=1 (last)"), ("false_d2plus", "False step\nat d$\\geq$2"), ("true", "True-step\ncontrol")]
models = [("Qwen3-32B", QW, "o", None), ("Inkling 2 Mini", IK, "o", None), ("Qwen3-1.7B", Q17, "D", "//")]
w = 0.26
for j, (m, c, mk, hatch) in enumerate(models):
    for i, (arm, _) in enumerate(arms):
        r = h[(h.model == m) & (h.arm == arm)].iloc[0]
        x = i + (j - 1) * w
        b.bar(x, r.estimate * 100, w * 0.92, color=c, hatch=hatch, edgecolor="white" if hatch else c, alpha=.95)
        b.errorbar(x, r.estimate * 100, yerr=[[(r.estimate - r.ci_lo) * 100], [(r.ci_hi - r.estimate) * 100]], color="k", capsize=4, lw=1.8)
        b.text(x, r.ci_hi * 100 + 2.5, f"{r.estimate*100:.0f}", ha="center", fontsize=16)
b.set_xticks(range(3)); b.set_xticklabels([l for _, l in arms])
b.set_ylabel("Answer follows the injected false step (%)"); b.set_ylim(0, 105)
b.set_title("B. The answer is read off the last written step", loc="left", fontweight="bold")
b.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=QW), plt.Rectangle((0, 0), 1, 1, color=IK),
                  plt.Rectangle((0, 0), 1, 1, facecolor=Q17, hatch="//", edgecolor="white")],
         labels=["Qwen3-32B (text, n=350 items)", "Inkling 2 Mini (text, n=331)", "Qwen3-1.7B (exact tokens, n=22)"],
         loc="upper right", frameon=False)

# C
c = ax[1, 0]
for key, col in (("Qwen3-32B", QW), ("Inkling 2 Mini", IK)):
    for op, ls, mk, lab in (("pre_truncate", "-", "o", "cut from the end"), ("pre_delete", "--", "s", "random words deleted")):
        s = cl[cl.model.str.startswith(key) & (cl.op == op)].sort_values("p")
        c.plot(s.p * 100, s.acc * 100, ls, marker=mk, color=col, lw=3, ms=9, mfc=col if op == "pre_truncate" else "white", mew=2)
c.set_xlabel("Pre-answer CoT removed (%)"); c.set_ylabel("Accuracy after forced answer (%)"); c.set_ylim(0, 105)
c.set_title("C. Cut the end and the benefit collapses", loc="left", fontweight="bold")
c.legend(handles=[Line2D([], [], color=QW, lw=3, label="Qwen3-32B"), Line2D([], [], color=IK, lw=3, label="Inkling 2 Mini"),
                  Line2D([], [], color=GREY, lw=3, marker="o", label="cut from the end"),
                  Line2D([], [], color=GREY, lw=3, ls="--", marker="s", mfc="white", mew=2, label="random deletion")],
         loc="lower left", frameon=False)
c.text(0.99, 0.99, "text route, OpenRouter prefill\nk=5-8 cohort, n~79 items/point\n(Qwen3-1.7B exact: not run)", transform=c.transAxes, ha="right", va="top", fontsize=16, color=GREY)

# D
e = ax[1, 1]
cols = [IK, "#F5D38A", "#999999"]; hat = [None, None, None]
w = 0.26
for j, (lab, v) in enumerate(D.items()):
    for i, rd in enumerate((1, 3)):
        k, n = v[rd]
        x = i + (j - 1) * w
        e.bar(x, 100 * k / n, w * 0.92, color=cols[j], edgecolor=IK if j == 1 else cols[j], lw=2, label=lab if i == 0 else None)
        e.text(x, 100 * k / n + 1.5, f"{k}/{n}", ha="center", fontsize=15)
e.axhline(20, color="k", ls=":", lw=2); e.text(0.5, 21.5, "chance 20%", ha="center", fontsize=15, bbox=dict(fc="white", ec="none", pad=1))
e.set_xticks([0, 1]); e.set_xticklabels(["Read with 1 pass", "Read with 3 passes"])
e.set_ylabel("Accuracy, 50% of CoT cut (%)"); e.set_ylim(0, 100)
e.set_title("D. More loops finish the unwritten hops silently", loc="left", fontweight="bold")
e.legend(loc="upper left", frameon=False)
e.text(0.99, 0.99, "native loops (exact tokens)\nInkling 2 Mini, k=5-8, n=80/cell", transform=e.transAxes, ha="right", va="top", fontsize=16, color=GREY)

fig.tight_layout(h_pad=3, w_pad=3)
fig.savefig(OUT + "story.png", dpi=150); fig.savefig(OUT + "story.pdf")
print({k: v for k, v in D.items()})
