"""fig_false_repair: when does a false written step change the answer, and what repairs it?

Reads only committed files under results/injection/extensions/ and writes
compile/fig_false_repair.png. Run from the repo root or anywhere:
    python results/injection/extensions/compile/fig_false_repair.py
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec

EXT = Path(__file__).resolve().parents[1]
OUT = EXT / "compile" / "fig_false_repair.png"
INK, QWEN = "#f47230", "#257de0"
COL = {"inkling": INK, "qwen32b": QWEN}
NAME = {"inkling": "Inkling 2 Mini", "qwen32b": "Qwen3-32B"}


def wilson(x, n, z=1.96):
    if n == 0:
        return 0.0, 0.0, 0.0
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def bar(ax, x, k, n, color, w, hatch=None, label=None, alpha=1.0):
    p, lo, hi = wilson(k, n)
    ax.bar(x, p, w, color=color, alpha=alpha, hatch=hatch, edgecolor="white",
           linewidth=0.8, label=label)
    ax.errorbar(x, p, yerr=[[max(0, p - lo)], [max(0, hi - p)]], fmt="none", ecolor="#333333",
                capsize=2.5, lw=1)
    ax.text(x, hi + 0.02, f"{k}/{n}", ha="center", va="bottom", fontsize=7)


# ---------------- data
dc = {(r["model"], r["arm"]): r for r in rows(EXT / "dcreal" / "dcreal.csv") if r.get("arm")}
ba = {(r["model"], r["arm"]): r for r in rows(EXT / "beforeafter" / "summary.csv") if r["scope"] == "all"}
dose = rows(EXT / "chaindose" / "dose_table.csv")
cc_path = EXT / "closedchain" / "closedchain.csv"
cc = rows(cc_path) if cc_path.exists() else []
cr = rows(EXT / "crossrepair" / "crossrepair.csv")
fp = [r for r in rows(EXT / "figpack" / "numbers.csv")
      if r["figure"] == "F3" and r["panel"] == "false step (continue)"]

fig = plt.figure(figsize=(17, 11.5))
gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.5, wspace=0.27,
                       width_ratios=[1.35, 1])
fig.suptitle("A single false written step is usually repaired if the model keeps writing; "
             "it changes the answer when the answer is forced right after it,\n"
             "when 2+ false steps agree, or (Inkling) when the facts are far away. "
             "Text prefill route, temperature 0; share of answers = the false (foil) chain's option.",
             fontsize=12, y=0.995)

# ---------------- panel 1
ax = fig.add_subplot(gs[0, 0])
groups = [
    ("A_force", "dcreal", "forced\nimmediately\nno cue"),
    ("C_force", "dcreal", "forced\nimmediately\n+ written cue"),
    ("B_cont_cf", "dcreal", "continue 400 tok\nthen forced\nno cue"),
    ("C_cont_cf", "dcreal", "continue 400 tok\nthen forced\n+ written cue"),
    ("A_false", "ba", "continue 500 tok\nno cue"),
    ("D_false", "ba", "continue 500 tok\n+ written cue"),
]
w = 0.36
xs = []
for i, (arm, src, lab) in enumerate(groups):
    x0 = i + (0.6 if src == "ba" else 0)
    xs.append(x0)
    for j, m in enumerate(["inkling", "qwen32b"]):
        if src == "dcreal":
            r = dc[(m, arm)]
            k, n = int(r["foil"]), int(r["n"])
        else:
            r = ba[(m, arm)]
            k, n = int(r["foil"]), int(r["usable"])
        bar(ax, x0 + (j - 0.5) * w, k, n, COL[m], w,
            label=NAME[m] if i == 0 else None)
ax.set_xticks(xs)
ax.set_xticklabels([g[2] for g in groups], fontsize=8)
# floor: unedited true trace, forced (dcreal T_force)
tf = [int(dc[(m, "T_force")]["foil"]) / int(dc[(m, "T_force")]["n"]) for m in COL]
ax.axhline(max(tf), color="#777777", ls="--", lw=1)
ax.set_xlabel("dashed line = floor: unedited own trace, forced (foil 0/32 Inkling, 1/32 Qwen; dcreal T_force)", fontsize=8, color="#555555")
ax.axvline((xs[3] + xs[4]) / 2, color="#999999", lw=0.8)
ax.text((xs[0] + xs[3]) / 2, 1.2, "models' OWN correct traces, last written hop made false\n(dcreal, 32 items k=5-8)",
        ha="center", fontsize=8.5)
ax.text((xs[4] + xs[5]) / 2, 1.2, "CONSTRUCTED terse gold chain, 1 early step false\n(beforeafter, 25 items k=6-8)",
        ha="center", fontsize=8.5)
ax.set_ylim(0, 1.3)
ax.set_yticks([0, .25, .5, .75, 1])
ax.set_ylabel("share of answers = foil (false chain)")
ax.set_title("1. The written cue \"Let me double-check each step against the facts.\" works only if the model keeps writing;\n"
             "on own traces, continuing alone already repairs most cases (different prefixes, not paired)",
             fontsize=9.5, loc="left")
ax.legend(loc="center", fontsize=8, frameon=False, ncol=1, bbox_to_anchor=(0.56, 0.55))
ax.spines[["top", "right"]].set_visible(False)

# ---------------- panel 2 (two small multiples)
sub = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=gs[0, 1], wspace=0.12)
for j, m in enumerate(["inkling", "qwen32b"]):
    a = fig.add_subplot(sub[0, j])
    series = [("chaindose: facts next to question, continue 600 tok",
               [(int(r["dose"]), int(r["foil"]), int(r["n"])) for r in dose if r["model"] == m],
               "-", "o", 0.0)]
    if cc:
        for cond, ls, mk, off, lab in [("open", ":", "s", -0.12, "closedchain OPEN: continue 300 tok"),
                                       ("distant", "--", "^", 0.12, "closedchain DISTANT (~2,000 filler tokens), 300 tok")]:
            pts = sorted((int(r["dose"]), int(r["foil"]), int(r["n"])) for r in cc
                         if r["model"] == m and r["mode"] == "cont" and r["cond"] == cond)
            series.append((lab, pts, ls, mk, off))
    for lab, pts, ls, mk, off in series:
        X = [d + off for d, _, _ in pts]
        P, L, H = zip(*[wilson(k, n) for _, k, n in pts])
        a.errorbar(X, P, yerr=[[max(0, p - l) for p, l in zip(P, L)], [max(0, h - p) for p, h in zip(P, H)]],
                   color=COL[m], ls=ls, marker=mk, ms=6, lw=2 if ls == "-" else 1.4,
                   capsize=2, label=lab, mfc="white" if ls == "--" else COL[m])
        for (d, k, n), x, p in zip(pts, X, P):
            if ls == "-":
                a.text(x + 0.08, p - 0.06, f"{k}/{n}", fontsize=6.5, color="#222222")
            elif ls == "--" and d >= 2:
                a.text(x, min(p + 0.06, 1.05), f"{k}/{n}", fontsize=6.5, ha="center", color="#222222")
    a.axhline(0, color="#777777", ls="--", lw=1)
    a.set_xticks(range(5))
    a.set_xlim(-0.4, 4.6)
    a.set_ylim(-0.03, 1.12)
    a.set_xlabel("consistent false steps written (dose)")
    a.set_title(NAME[m], fontsize=9.5, color=COL[m])
    a.spines[["top", "right"]].set_visible(False)
    if j == 0:
        a.set_ylabel("share of answers = foil")
        a.legend(fontsize=6.8, loc="upper left", frameon=False)
    else:
        a.set_yticklabels([])
        a.text(4.5, 0.03, "floor: dose 0 = 0/32", fontsize=7, ha="right", color="#555555")
fig.text(0.575, 0.935, "2. One false step is repaired; two that agree are followed ~1/3 of the time with 600 tok, more with 300;\n"
         "Inkling follows more when the facts are ~2,000 tokens away (still in context, NOT closed-book)",
         fontsize=9.5, ha="left")

# ---------------- panel 3 heatmap
ax3 = fig.add_subplot(gs[1, 0])
order = ["inkling", "qwen32b"]
M = [[None] * 2 for _ in range(2)]
txt = [[""] * 2 for _ in range(2)]
for r in cr:
    if r["step"] != "false":
        continue
    i, j = order.index(r["reader"]), order.index(r["writer"])
    k, n = int(r["cont_gold"]), int(r["n"])
    p, lo, hi = wilson(k, n)
    M[i][j] = p
    txt[i][j] = (f"gold {k}/{n} = {p:.0%}\n[{lo:.0%}, {hi:.0%}]\nfoil {r['cont_foil']}/{n}\n"
                 f"explicit correction {r['corr']}/{n}")
im = ax3.imshow(M, cmap="Blues", vmin=0, vmax=1)
for i in range(2):
    for j in range(2):
        ax3.text(j, i, txt[i][j], ha="center", va="center", fontsize=9,
                 color="white" if M[i][j] > 0.62 else "#111111")
ax3.set_xticks([0, 1])
ax3.set_xticklabels([f"written by {NAME[m]}" + (" " * 0) for m in order], fontsize=9)
ax3.set_yticks([0, 1])
ax3.set_yticklabels([f"read by\n{NAME[m]}" for m in order], fontsize=9)
for t, m in zip(ax3.get_yticklabels(), order):
    t.set_color(COL[m])
for t, m in zip(ax3.get_xticklabels(), order):
    t.set_color(COL[m])
cb = fig.colorbar(im, ax=ax3, fraction=0.035, pad=0.02)
cb.set_label("share gold after continuing 400 tok", fontsize=8)
ctrl = [r for r in cr if r["step"] == "true"]
ck = sum(int(r["cont_gold"]) for r in ctrl)
cn = sum(int(r["n"]) for r in ctrl)
ax3.set_title("3. Repair of a false mid-chain step depends mostly on the READER\n"
              "(Qwen >= Inkling); Qwen repairs its own text best.\n"
              f"Ceiling: true-step control gold {ck}/{cn} (crossrepair, 40 frozen items, k=5-8)",
              fontsize=9.5, loc="left")

# ---------------- panel 4
ax4 = fig.add_subplot(gs[1, 1])
w = 0.36
for i, cond in enumerate(["inject_false", "override2"]):
    for j, (m, lab) in enumerate([("inkling", "Inkling"), ("qwen32b", "Qwen3-32B")]):
        r = next(r for r in fp if r["condition"] == cond and r["model"] == lab)
        bar(ax4, i + (j - 0.5) * w, int(r["correct_or_count"]), int(r["n"]), COL[m], w,
            label=NAME[m] if i == 0 else None)
ax4.axhline(0, color="#777777", ls="--", lw=1)
ax4.set_xticks([0, 1])
ax4.set_xticklabels(["single false step,\nmodel continues", "re-imposed false step\n(model restored the true step,\nfalse one written again), continues"], fontsize=8.5)
ax4.set_ylim(0, 0.3)
ax4.set_ylabel("share of answers = foil")
ax4.legend(fontsize=8, frameon=False, loc="upper left")
ax4.spines[["top", "right"]].set_visible(False)
ax4.set_title("4. Full shards: a single false step is rarely followed;\n"
              "written again after a repair, Inkling follows it ~1 in 5 times, Qwen rarely\n"
              "(figpack/numbers.csv F3 = stats/reconcile.csv; synthetic k=2-8; counts are rows)",
              fontsize=9.5, loc="left")

fig.savefig(OUT, dpi=150, bbox_inches="tight")
print("wrote", OUT)
