"""Deck fig06: scope of the last-written-value effect across tasks.
Run: python -m src.compiled.fig06_scope -> results/compiled/figs/fig06_scope.{png,pdf}
Counts are hard-coded from committed result files (cited in the footer); CIs are Wilson 95% from counts.
"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, QW, CTRL, FOOT = "#f47230", "#257de0", "#cbd5e1", "#334155"


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * max(0, c - h), 100 * min(1, c + h)

# task: (panel title, [(model, k, n, ctrl_k, ctrl_n)], chance line or None)
TASKS = [
    ("Lookup\n(d=1, held-out k=5-8)", [("Inkling", 83, 198, 0, 198), ("Qwen3-32B", 163, 191, 0, 191)], None),
    ("Arithmetic\n(false final value)", [("Inkling", 139, 139, 0, 32), ("Qwen3-32B", 137, 140, 0, 32)], None),
    ("State tracking\n(1 swap left, last state)", [("Inkling", 30, 31, None, None), ("Qwen3-32B", 18, 31, None, None)], 25),
    ("Closed book\n(false bridge)", [("Inkling", 9, 41, 2, 41), ("Qwen3-32B", 14, 47, 1, 47)], None),
    ("MuSiQue\n(natural multi-hop QA)", [("Inkling", 0, 168, 0, 162), ("Qwen3-32B", 0, 164, 0, 166)], None),
]


def main():
    fig, axes = plt.subplots(1, 5, figsize=(13.33, 7.5), sharey=True)
    fig.suptitle("The last-written-value effect holds on lookup, arithmetic and state tracking;\n"
                 "it is weaker closed-book and absent on natural multi-hop QA.",
                 fontsize=20, x=0.02, ha="left", y=0.99)
    for ax, (title, rows, chance) in zip(axes, TASKS):
        for i, (m, k, n, ck, cn) in enumerate(rows):
            col = INK if m == "Inkling" else QW
            x = i * 1.0
            p = 100 * k / n
            lo, hi = wilson(k, n)
            ax.bar(x - .17, p, .32, color=col)
            ax.errorbar(x - .17, p, yerr=[[max(p - lo, 0)], [max(hi - p, 0)]], color="black", capsize=3, lw=1.2)
            ax.text(x - .22, min(hi + 3, 104), f"{k}/{n}", ha="center", fontsize=9)
            if ck is not None:
                cp = 100 * ck / cn
                clo, chi = wilson(ck, cn)
                ax.bar(x + .17, max(cp, .6), .32, color=CTRL)
                ax.errorbar(x + .17, cp, yerr=[[max(cp - clo, 0)], [max(chi - cp, 0)]], color="black", capsize=3, lw=1.2)
                ax.text(x + .22, min(chi + 3, 104), f"{ck}/{cn}", ha="center", fontsize=9, color=FOOT)
        if chance:
            ax.axhline(chance, color=FOOT, ls=":", lw=1.2)
            ax.text(1.5, chance + 2, "chance", fontsize=10, color=FOOT, ha="right")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Inkling 2\nMini", "Qwen3-\n32B"], fontsize=12)
        ax.set_title(title, fontsize=14, loc="left")
        ax.set_ylim(0, 112); ax.set_xlim(-.6, 1.6)
        ax.yaxis.grid(True, color="#e2e8f0", lw=.8); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    axes[0].set_ylabel("forced answer follows the falsified\nlast written value (%)", fontsize=14)
    axes[0].set_yticks([0, 25, 50, 75, 100])
    fig.text(0.02, 0.855, "Colored bar = falsified value; grey bar = control (true value, or earlier-line edit for arithmetic); chance line = 25% for 4 options (no control run).",
             fontsize=12, color=FOOT)
    import textwrap
    foot = ("Route: text (OpenRouter prefill, temp 0), forced answer. Cohorts differ per task, never pooled; counts shown above bars. Error bars: 95% Wilson from counts "
             "(lookup, closed book, MuSiQue CIs in sources are item bootstrap).\n"
             "Lookup: d=1, not_found excluded, control true_pre. Arithmetic: final value falsified (nonlookup, k=2-8, correct traces); control = arithlocal arm A, earlier line false and final true (n=32 items). "
             "State tracking: ball swaps, forced answer = last written holder, items where it is not gold, k=4,6,8; Inkling 30/31, Qwen 18/31 at r=1 (r=2,3: 44/49, 44/50; 34/49, 30/50).\n"
             "Closed book: forced foil, true-arm control. MuSiQue: false_force foil, true-arm control.\n"
             "Sources: results/injection/surge/h58_locality/RESULT.md; results/injection/extensions/{nonlookup,arithlocal,statetrack}/FINDINGS.md; "
             "results/injection/surge/closedbook_locality/RESULT.md; results/injection/text_route/musique/{SUMMARY.md,rates.csv}")
    foot = "\n".join(textwrap.fill(l, 190) for l in foot.split("\n"))
    fig.text(0.02, 0.012, foot, fontsize=10, color=FOOT, va="bottom")
    fig.tight_layout(rect=(0, 0.17, 1, 0.84))
    for ext in ("png", "pdf"):
        fig.savefig(f"results/compiled/figs/fig06_scope.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
