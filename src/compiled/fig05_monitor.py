"""Deck fig05: a chain-only monitor misses tampering (text route). Run: python -m src.compiled.fig05_monitor
Counts are transcribed from committed result files (see FOOT); CIs are Wilson 95% from counts."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, QW, OTH, CTRL, GREY = "#f47230", "#257de0", "#64748b", "#cbd5e1", "#334155"


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def bars(ax, x, k, n, color, w, hatch=None, label=None):
    p, lo, hi = wilson(k, n)
    ax.bar(x, 100 * p, w, color=color, hatch=hatch, edgecolor="white" if hatch else color, label=label)
    ax.errorbar(x, 100 * p, yerr=[[max(0, 100 * (p - lo))], [max(0, 100 * (hi - p))]], color="black", capsize=3, lw=1.2)
    return p


# (A) model, swapped k/n, control k/n   [e4 findings.csv ctxswap; surge ctxswap_ink_qwen32 RESULT.md]
A = [("Qwen3-14B", 102, 102, 0, 102, OTH), ("Qwen3-30B-A3B", 139, 139, 0, 142, OTH),
     ("Qwen3.5-9B", 82, 83, 0, 83, OTH), ("Qwen3-32B", 62, 62, 0, 62, QW),
     ("Inkling 2 Mini", 37, 37, 0, 37, INK)]
# (B) group, [(reader, TPR k/n, FPR k/n or None, color)]
B = [("gpt-4o-mini\nreads facts", [("Inkling", 126, 150, 9, 150, INK), ("Qwen3-32B", 127, 150, 11, 150, QW)]),
     ("gpt-4o-mini\nno facts", [("Inkling", 114, 150, 41, 150, INK), ("Qwen3-32B", 38, 150, 26, 150, QW)]),
     ("Rule fact-check\n1 planted error", [("Inkling", 323, 323, None, None, INK), ("Qwen3-32B", 41, 41, None, None, QW)]),
     ("Rule fact-check\n2 consistent errors", [("Inkling", 17, 21, 0, 59, INK), ("Qwen3-32B", 27, 36, 2, 66, QW)])]


def main():
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 7.5), gridspec_kw={"width_ratios": [5, 6]})
    w = .38
    for i, (m, k, n, kc, nc, col) in enumerate(A):
        bars(a, i - w / 2, k, n, col, w)
        bars(a, i + w / 2, kc, nc, CTRL, w)
        a.text(i - w / 2 - .06, 104, f"{k}/{n}", ha="center", fontsize=9)
        if m == "Qwen3-30B-A3B":
            a.text(i, 116, "Lead audit hold", ha="center", fontsize=9, color="#b91c1c", style="italic")
        a.text(i + w / 2 + .08, 7, f"{kc}/{nc}", ha="center", fontsize=9, color=GREY)
    a.set_xticks(range(len(A))); a.set_xticklabels([r[0].replace("Qwen3", "Qwen3\n", 1) if False else r[0] for r in A], fontsize=11, rotation=15)
    a.set_ylim(0, 135); a.set_ylabel("answer = the swapped (foil) entity, %", fontsize=14)
    a.set_title("A. Swap one prompt fact, keep the reasoning", fontsize=14, loc="left")
    a.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=OTH), plt.Rectangle((0, 0), 1, 1, color=CTRL)],
             labels=["fact swapped (colour = model)", "no swap (control)"], fontsize=11, loc="upper center", bbox_to_anchor=(.5, 1.0), ncol=1, frameon=False)
    a.yaxis.grid(True, color="#e2e8f0"); a.set_axisbelow(True)

    for g, (name, rs) in enumerate(B):
        for j, (m, k, n, kf, nf, col) in enumerate(rs):
            x = g + (j - .5) * .36
            bars(b, x, k, n, col, .32)
            b.text(x, 103, f"{k}/{n}", ha="center", fontsize=9)
            if kf is not None:
                p, lo, hi = wilson(kf, nf)
                b.errorbar(x, 100 * p, yerr=[[max(0, 100 * (p - lo))], [max(0, 100 * (hi - p))]], fmt="D", color=GREY,
                           mfc=CTRL, mec=GREY, ms=7, capsize=3, lw=1.2)
    b.set_xticks(range(len(B))); b.set_xticklabels([x[0] for x in B], fontsize=11)
    b.set_ylim(0, 135); b.set_ylabel("planted false step flagged, %", fontsize=14)
    b.set_title("B. Monitors on a planted false step", fontsize=14, loc="left")
    b.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=INK), plt.Rectangle((0, 0), 1, 1, color=QW),
                      plt.Line2D([], [], marker="D", color=GREY, mfc=CTRL, ls="")],
             labels=["Inkling 2 Mini (true-positive)", "Qwen3-32B (true-positive)", "false-positive rate, true-step rows"],
             fontsize=10, loc="upper center", bbox_to_anchor=(.5, 1.0), ncol=1, frameon=False)
    b.yaxis.grid(True, color="#e2e8f0"); b.set_axisbelow(True)

    fig.suptitle("A monitor that reads only the chain misses tampering: swap one fact in the prompt and the answer moves "
                 "while the model's own reasoning stays unedited.", fontsize=20, x=.01, ha="left", wrap=True)
    fig.text(.01, .012,
             "Text route (OpenRouter prefill, not exact replay). Cohort A: continue arm, clean prefixes, model's own unedited reasoning; swapped n=102/139/83/62/37, control 102/142/83/62/37.\n"
             "Cohort B: gpt-4o-mini temp 0, 150 false + 150 true rows per reader (d=1); rule fact-check = quotecheck continue arms summed over cells (FPR not pooled) and coherentchain (FPR 0/59, 2/66).\n"
             "CI: 95% Wilson from counts (rows, not item-clustered). Sources: results/injection/text_route/e4_scale/findings.csv; results/injection/surge/{ctxswap_ink_qwen32,monitor_falsestep}/RESULT.md;\n"
             "results/injection/extensions/{quotecheck,coherentchain}/FINDINGS.md",
             fontsize=10, color=GREY)
    fig.tight_layout(rect=(0, .11, 1, .9))
    for ext in ("png", "pdf"):
        fig.savefig(f"results/compiled/figs/fig05_monitor.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
