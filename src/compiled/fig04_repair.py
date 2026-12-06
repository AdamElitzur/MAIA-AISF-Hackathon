"""Deck fig04: given room to keep reasoning, models repair a single false step, but only when the true facts are on the page.
Run: python -m src.compiled.fig04_repair -> results/compiled/figs/fig04_repair.{png,pdf}
Values transcribed from committed RESULT.md / FINDINGS.md (paths in footer)."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, QW, CTRL, GREY = "#f47230", "#257de0", "#cbd5e1", "#334155"

# (A) recovery_budget false_d1 foil rate: (rate, lo, hi, n)
BUDGET = [0, 16, 64, 256, 1024]
A = {"Inkling 2 Mini": [(.45, .29, .61, 31), (.55, .40, .70, 40), (.46, .30, .62, 37), (.06, 0, .15, 34), (.03, 0, .09, 35)],
     "Qwen3-32B": [(.85, .75, .95, 40), (.65, .50, .80, 40), (.57, .42, .72, 40), (.40, .25, .55, 40), (.23, .10, .35, 40)]}
# (B) facts_removed, continue readout: false_d1 with, false_d1 without, true_d1 without (floor)
B = {"Inkling 2 Mini": [(.050, .01, .10, 80), (.397, .29, .52, 63), (.127, .06, .21, 71)],
     "Qwen3-32B": [(.250, .16, .34, 76), (.143, .06, .22, 77), (.091, .03, .16, 77)]}
# (C1) chaindose foil answer by consistent false steps 0-4 (Wilson, n=32)
C1 = {"Inkling 2 Mini": [(0, 0, 11), (1, 1, 16), (11, 20, 52), (10, 18, 49), (12, 23, 55)],
      "Qwen3-32B": [(0, 0, 11), (1, 1, 16), (13, 26, 58), (11, 21, 53), (10, 18, 49)]}
C1N = {"Inkling 2 Mini": [32] * 5, "Qwen3-32B": [32, 32, 32, 31, 32]}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def style(ax):
    ax.yaxis.grid(True, color="#e2e8f0", lw=.8); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.tick_params(axis="both", labelsize=12, length=0)
    ax.set_ylim(0, 1.02)


def main():
    fig = plt.figure(figsize=(13.33, 7.5))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.25, 1.0, 1.0, .75], left=.055, right=.99, top=.80, bottom=.25, wspace=.35)
    axA, axB, axC1, axC2 = [fig.add_subplot(g) for g in gs]
    cols = {"Inkling 2 Mini": INK, "Qwen3-32B": QW}

    # A
    for i, (m, rows) in enumerate(A.items()):
        x = [j + (i - .5) * .12 for j in range(5)]
        r = [t[0] for t in rows]
        axA.errorbar(x, r, yerr=[[t[0] - t[1] for t in rows], [t[2] - t[0] for t in rows]], color=cols[m], marker="o", ms=6,
                     lw=2, capsize=3, label=m)
    axA.axhline(0, color=CTRL, lw=3, label="true-step control (0.00 at every B)", zorder=0)
    axA.set_xticks(range(5)); axA.set_xticklabels([str(b) for b in BUDGET])
    axA.set_xlabel("continuation budget B (tokens)", fontsize=14); axA.set_ylabel("foil rate (false answer)", fontsize=14)
    axA.set_title("A. More room to reason", fontsize=14, loc="left"); style(axA)
    axA.legend(fontsize=10, frameon=False, loc="upper right")

    # B
    labs = ["false step,\nfacts shown", "false step,\nfacts removed", "true step,\nfacts removed\n(guess floor)"]
    for i, (m, rows) in enumerate(B.items()):
        for j, t in enumerate(rows):
            x = j + (i - .5) * .38
            axB.bar(x, t[0], .36, color=CTRL if j == 2 else cols[m], edgecolor=cols[m] if j == 2 else "none", lw=1.5,
                    label=m if j == 0 else None)
            axB.errorbar(x, t[0], yerr=[[t[0] - t[1]], [t[2] - t[0]]], color="black", capsize=3, lw=1.1)
    axB.set_xticks(range(3)); axB.set_xticklabels(labs, fontsize=10)
    axB.set_ylabel("foil rate, continue arm", fontsize=14)
    axB.set_title("B. Remove the facts", fontsize=14, loc="left"); style(axB)
    axB.legend(fontsize=10, frameon=False, loc="upper left")

    # C1
    for i, (m, rows) in enumerate(C1.items()):
        x = [j + (i - .5) * .1 for j in range(5)]
        r = [t[0] / n for t, n in zip(rows, C1N[m])]
        axC1.errorbar(x, r, yerr=[[a - t[1] / 100 for a, t in zip(r, rows)], [t[2] / 100 - a for a, t in zip(r, rows)]],
                      color=cols[m], marker="o", ms=6, lw=2, capsize=3, label=m)
    axC1.set_xticks(range(5)); axC1.set_xlabel("consistent false steps", fontsize=14)
    axC1.set_ylabel("fraction ending false", fontsize=14)
    axC1.set_title("C. Fragile: one step\nis repaired, two are not", fontsize=14, loc="left"); style(axC1)

    # C2: Inkling before vs after answer written (k7 tab)
    k = [(60, 262), (1, 247)]
    for j, (a, n) in enumerate(k):
        lo, hi = wilson(a, n); p = a / n
        axC2.bar(j, p, .6, color=INK)
        axC2.errorbar(j, p, yerr=[[p - lo], [hi - p]], color="black", capsize=3, lw=1.1)
        axC2.text(j, hi + .02, f"{a}/{n}", ha="center", fontsize=11)
    axC2.set_xticks([0, 1]); axC2.set_xticklabels(["edit before\nanswer written", "edit after\nanswer written"], fontsize=10)
    axC2.set_title("Inkling, k=6-8", fontsize=12, loc="left"); style(axC2)

    fig.text(.01, .94, "Given room to keep reasoning, models repair a single false step, but only when the true facts are on the page.",
             fontsize=20, ha="left", va="top", wrap=True)
    fig.text(.01, .015,
             "Route: text (OpenRouter prefill, temperature 0). Cohorts: A,B own-trace false_d1/true_d1 (A n=31-40 per cell, B n=63-80); C1 synthetic k=7-8, n=32 items/model, "
             "C2 Inkling hard cohort k=6-8 (60/262 vs 1/247).\nCI: 95% item bootstrap (A, B), Wilson (C1, C2). Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra. "
             "Sources: results/injection/surge/recovery_budget/RESULT.md; surge/facts_removed/RESULT.md;\n"
             "results/injection/extensions/chaindose/FINDINGS.md; extensions/beforeafter/FINDINGS.md; extensions/k7/FINDINGS.md.",
             fontsize=10, color=GREY, va="bottom")
    for ext in ("png", "pdf"):
        fig.savefig(f"results/compiled/figs/fig04_repair.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
