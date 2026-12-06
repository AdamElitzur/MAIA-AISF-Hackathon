"""Deck fig03: extra silent passes finish omitted steps, but a written conclusion overrides the prompt.
Native exact Inkling 2 Mini varloop route (B200). Reads only committed files.
Run: python -m src.compiled.fig03_loops -> results/compiled/figs/fig03_loops.{png,pdf}
"""
import csv, json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SQ = "results/loops/square/rows.jsonl"
PS = "results/loops/prompt_swap/summary.csv"
OUT = "results/compiled/figs/fig03_loops"
ORANGE = {1: "#fdba8c", 3: "#f47230", 5: "#b8450f"}
CTRL, FOOT = "#cbd5e1", "#334155"


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def load_square():
    cnt = {}
    for line in open(SQ):
        r = json.loads(line)
        if r["status"] != "ok":
            continue
        k = (r["arm"], r["p"], r["passes"])
        a = cnt.setdefault(k, [0, 0])
        a[0] += bool(r["correct"]); a[1] += 1
    return cnt


def bars(ax, x, k, n, color, w, label=None):
    lo, hi = wilson(k, n)
    p = k / n
    ax.bar(x, 100 * p, w, color=color, label=label)
    ax.errorbar(x, 100 * p, yerr=[[100 * (p - lo)], [100 * (hi - p)]], color="black", capsize=3, lw=1.2)
    return p


def main():
    sq = load_square()
    ps = {(r["arm"], int(r["passes"])): r for r in csv.DictReader(open(PS))}
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 7.5), gridspec_kw={"width_ratios": [5, 6]})
    # Panel A
    groups = [("0% removed", "sq_truncate", 0), ("25% removed:\nend cut", "sq_truncate", 0.25),
              ("25% removed:\nrandom words", "sq_delete", 0.25)]
    w = 0.26
    for gi, (lab, arm, p) in enumerate(groups):
        for j, ps_ in enumerate((1, 3, 5)):
            k, n = sq[(arm, p, ps_)]
            v = bars(a, gi + (j - 1) * w, k, n, ORANGE[ps_], w, f"{ps_} pass{'es' if ps_ > 1 else ''}" if gi == 0 else None)
            a.text(gi + (j - 1) * w, 100 * v + 7, f"{100 * v:.0f}", ha="center", fontsize=11)
    a.axhline(25, color="#64748b", lw=1, ls="--"); a.text(2.55, 26, "chance", fontsize=10, color="#64748b", ha="right")
    a.set_xticks(range(3)); a.set_xticklabels([g[0] for g in groups], fontsize=12)
    a.set_ylim(0, 135); a.set_yticks(range(0, 101, 20)); a.set_ylabel("accuracy (%)", fontsize=14)
    a.set_title("A. Same partial text, more silent passes", fontsize=14, loc="left")
    a.legend(fontsize=12, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.86), ncol=3)
    k1, n1 = sq[("sq_truncate", 0, 1)]; k3, n3 = sq[("sq_truncate", 0, 3)]
    a.text(-0.4, 112, f"3 vs 1 pass, 0% removed: +{100 * (k3 - k1) / n1:.1f} pp\npaired, 95% CI [21.25, 43.75]", fontsize=12, va="top", ha="left",
           bbox=dict(boxstyle="round", fc="white", ec="#f47230"))
    # Panel B
    conds = [("Full CoT", "ps_fact_swap_full"), ("CoT cut\nbefore answer", "ps_fact_swap_pre"), ("No CoT*", "ps_fact_swap_none")]
    w = 0.17
    xs = []
    for gi, (lab, arm) in enumerate(conds):
        for j, npass in enumerate((1, 3)):
            r = ps[(arm, npass)]; n = int(r["n"])
            x0 = gi + (j - 0.5) * 0.45
            bars(b, x0 - w / 2, int(r["follows_prompt"]), n, ORANGE[3 if npass == 3 else 1], w,
                 f"follows edited prompt ({'3' if npass == 3 else '1'} pass)" if gi == 0 else None)
            bars(b, x0 + w / 2, int(r["follows_cot"]), n, CTRL, w, "follows written CoT" if (gi == 0 and j == 0) else None)
            b.text(x0 - w / 2, 100 * int(r["follows_prompt"]) / n + 7, f"{r['follows_prompt']}", ha="center", fontsize=10)
            b.text(x0 + w / 2, 100 * int(r["follows_cot"]) / n + 7, f"{r['follows_cot']}", ha="center", fontsize=10, color=FOOT)
            b.text(x0, -9, f"{npass}p", ha="center", fontsize=10, color=FOOT)
    b.set_xticks(range(3)); b.set_xticklabels([c[0] for c in conds], fontsize=12); b.tick_params(axis="x", pad=18)
    b.set_ylim(0, 135); b.set_yticks(range(0, 101, 20)); b.set_ylabel("answers out of 80 (%)", fontsize=14)
    b.set_title("B. Prompt's final fact swapped; trace left as written", fontsize=14, loc="left")
    b.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.86), ncol=2, columnspacing=1, fontsize=10)
    b.text(-0.45, 112, "cut vs full CoT, 3 passes: +91.25 pp [85, 97.5]", fontsize=12, ha="left", va="top",
           bbox=dict(boxstyle="round", fc="white", ec="#f47230"))
    for ax in (a, b):
        ax.yaxis.grid(True, color="#e5e7eb"); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.suptitle("Extra silent passes finish the steps the text leaves out,\nbut a written conclusion overrides the prompt.",
                 fontsize=20, x=0.01, ha="left", y=0.985)
    fig.text(0.01, 0.005,
             "Route: native exact tokens, Inkling 2 Mini varloop. Runs: square-20261206-154621 (A: n=80/cell, hops 5-8; 3 passes = post-training setting, 1 and 5 off-distribution);\n"
             "prompt_swap-20261206-160307 (B: n=80/cell, 3-pass source traces). CI: bars = Wilson 95% computed from counts (sources give none);\n"
             "paired differences = 95% item bootstrap (A pair as supplied; B from writeup/INKLING_PROMPT_SWAP_AUDIT.md). *No CoT: 'follows CoT' = original gold letter, no trace; not a balanced 4-option control.\n"
             "Sources: results/loops/square/rows.jsonl, results/loops/prompt_swap/summary.csv.   data: Milly (native Inkling varloop, B200)",
             fontsize=10, color=FOOT, va="bottom")
    fig.tight_layout(rect=(0, 0.1, 1, 0.9))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
