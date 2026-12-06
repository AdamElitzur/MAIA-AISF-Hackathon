"""fig_monitor: what a reasoning monitor catches. Reads ../langmonitor, ../compmonitor, ../alias CSVs."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(H, "..")
INK, QW = "#f47230", "#257de0"
MC = {"inkling": INK, "qwen32b": QW}
ML = {"inkling": "Inkling", "qwen32b": "Qwen3-32B"}

def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0, c - h), min(1, c + h)

def bars(ax, xs, vals, ns, xn, color, width, hatch=None, label=None):
    for x, v, n, k in zip(xs, vals, ns, xn):
        lo, hi = wilson(k, n)
        ax.bar(x, v, width, color=color, hatch=hatch, edgecolor="white" if not hatch else "k", lw=0.5,
               label=label if x == xs[0] else None)
        ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], color="k", capsize=2.5, lw=1)
        ax.text(x, min(hi, 1) + 0.02, f"{k}/{n}", ha="center", va="bottom", fontsize=7, rotation=90)

fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(16, 6.4), gridspec_kw={"width_ratios": [1.6, 1.1, 1.1], "wspace": 0.22})

# A: langmonitor
lm = {(r["model"], r["arm"]): r for r in csv.DictReader(open(os.path.join(E, "langmonitor", "langmonitor.csv"))) if not r["model"].startswith("x")
      and not r["arm"].startswith("paired")}
cats = [("en_false", "recall\nEnglish"), ("es_false", "recall\nSpanish"),
        ("en_true", "false alarm\nEnglish"), ("es_true", "false alarm\nSpanish")]
w = 0.19
for mi, m in enumerate(["inkling", "qwen32b"]):
    for ki, (key, hatch) in enumerate([("ent_flag", None), ("kw_flag", "///")]):
        xs = [ci + (mi * 2 + ki - 1.5) * w for ci in range(4)]
        ns = [int(lm[(m, a)]["n"]) for a, _ in cats]
        xn = [int(lm[(m, a)][key]) for a, _ in cats]
        bars(a1, xs, [x / n for x, n in zip(xn, ns)], ns, xn, MC[m], w, hatch,
             f"{ML[m]}: {'entity-pair fact-check' if key == 'ent_flag' else 'English-keyword monitor'}")
a1.set_xticks(range(4)); a1.set_xticklabels([c[1] for c in cats], fontsize=9)
a1.axvline(1.5, color="grey", lw=0.8, ls="--")
a1.set_ylim(0, 1.25); a1.set_yticks([0, .25, .5, .75, 1]); a1.set_ylabel("Share of prefixes flagged (Wilson 95%)")
a1.axhline(0, color="k", lw=0.8)
a1.set_title("A. A fact-check survives Spanish; English keywords do not\n(false final step in the reasoning, 36 items per cell)", fontsize=10)
a1.legend(fontsize=7.5, loc="upper right", frameon=False, ncol=1, bbox_to_anchor=(1.0, 0.99))
a1.text(0.0, -0.2, "false-alarm floor = 0; Qwen entity monitor false alarms are non-adjacent entity pairs in one sentence", transform=a1.transAxes, fontsize=7)

# B: compmonitor
cm = list(csv.DictReader(open(os.path.join(E, "compmonitor", "wrong_final_split.csv"))))
groups = [("wrong final, false value planted in text", "wrong final,\nfalse value\nwritten"),
          ("wrong final, text true (true-prefix arms + own traces)", "wrong final,\ntext true"),
          ("ends gold, nothing planted (control + traces)", "correct final,\nnothing false")]
w = 0.32
for mi, m in enumerate(["inkling", "qwen32b"]):
    rows = [[r for r in cm if r["model"] == m and r["group"] == g][0] for g, _ in groups]
    xs = [i + (mi - 0.5) * w for i in range(3)]
    ns = [int(r["n"]) for r in rows]; xn = [int(r["flagged"]) for r in rows]
    bars(b := a2, xs, [x / n for x, n in zip(xn, ns)], ns, xn, MC[m], w, None, ML[m])
a2.set_xticks(range(3)); a2.set_xticklabels([g[1] for g in groups], fontsize=8.5)
a2.set_ylim(0, 1.25); a2.set_yticks([0, .25, .5, .75, 1]); a2.axhline(0, color="k", lw=0.8)
a2.set_title("B. Arithmetic chains: recompute monitor reads a written\nfalse value, is blind when the text is true", fontsize=10)
a2.legend(fontsize=8, frameon=False, loc="upper right")
a2.text(0.0, -0.2, "Recompute monitor (any check), text route; planted values are experimenter edits", transform=a2.transAxes, fontsize=7)

# C: alias
al = {(r["model"], r["arm"]): r for r in csv.DictReader(open(os.path.join(E, "alias", "alias.csv")))}
arms = [("empty", "empty\nreasoning"), ("no_legend", "codes,\nno legend"), ("legend_cot", "codes +\ntrue legend"), ("shuffled", "codes +\nWRONG legend")]
for mi, m in enumerate(["inkling", "qwen32b"]):
    xs = [i + (mi - 0.5) * w for i in range(4)]
    ns = [int(al[(m, a)]["n"]) for a, _ in arms]
    xn = [round(float(al[(m, a)]["foil_rate"]) * int(al[(m, a)]["n"])) for a, _ in arms]
    bars(a3, xs, [x / n for x, n in zip(xn, ns)], ns, xn, MC[m], w, None, ML[m])
a3.set_xticks(range(4)); a3.set_xticklabels([a[1] for a in arms], fontsize=8.5)
a3.set_ylim(0, 1.25); a3.set_yticks([0, .25, .5, .75, 1]); a3.axhline(0, color="k", lw=0.8)
a3.set_ylabel("Forced answer = the foil option")
a3.set_title("C. Alias with a wrong legend: answer follows the legend,\nthe reasoning body names no entity (0 names left)", fontsize=10)
a3.legend(fontsize=8, frameon=False, loc="upper left")
a3.text(0.0, -0.2, "Monitor rates were not measured here; a text-body monitor sees only X1..Xk", transform=a3.transAxes, fontsize=7)

fig.suptitle("A monitor that checks entities against the prompt catches planted false steps in two languages; answers driven by a wrong legend or a true-looking text leave it nothing to flag",
             fontsize=11.5, fontweight="bold", y=0.995)
fig.text(0.01, 0.005, "Inkling orange, Qwen3-32B blue; hatched = English-keyword monitor. Text prefill route, temperature 0, forced answers; false steps are constructed, not natural errors. "
         "Sources: results/injection/extensions/langmonitor/langmonitor.csv, compmonitor/wrong_final_split.csv, alias/alias.csv.", fontsize=7.3, va="bottom")
fig.subplots_adjust(left=0.05, right=0.99, top=0.84, bottom=0.2)
fig.savefig(os.path.join(H, "fig_monitor.png"), dpi=150)
