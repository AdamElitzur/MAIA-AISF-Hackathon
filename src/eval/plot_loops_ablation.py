"""Inkling loop passes x % of reasoning removed (Milly's native square, exact tokens, B200).

    python3 -m src.eval.plot_loops_ablation --rows results/loops/square/rows.jsonl \
        --out results/final/figs/fig_loops_ablation.png
Reads run square-20261206-154621 rows; Wilson 95% bands per cell (n=80); paired item-bootstrap
(10,000 resamples, seed 0) for the two headline contrasts.
"""
import argparse, collections, json, math, pathlib, random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
PASS_COL = {1: "#84b9f3", 3: "#257de0", 5: "#0f4a96"}   # ordinal blue ramp, validated
PASS_MK = {1: "o", 3: "s", 5: "D"}
ARMS = [("sq_truncate", "A  Cut the END of the reasoning"), ("sq_delete", "B  Delete RANDOM words")]


def wilson(x, n, z=1.96):
    if not n:
        return 0, 0
    p = x / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def paired_boot(a, b, reps=10000, seed=0):
    """mean(a - b) over items common to both dicts, percentile CI."""
    ids = sorted(set(a) & set(b)); rng = random.Random(seed)
    d = [a[i] - b[i] for i in ids]
    ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(reps))
    return sum(d) / len(d), ms[int(0.025 * reps)], ms[int(0.975 * reps) - 1], len(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="results/loops/square/rows.jsonl")
    ap.add_argument("--out", default="results/final/figs/fig_loops_ablation.png")
    a = ap.parse_args()
    R = [json.loads(l) for l in open(a.rows)]
    cell = collections.defaultdict(dict)   # (arm, passes, p) -> {item: 0/1}
    for r in R:
        cell[(r["arm"], r["passes"], float(r["p"]))][r["item_id"]] = int(bool(r["correct"]))
    ps = sorted({k[2] for k in cell})
    c31 = paired_boot(cell[("sq_truncate", 3, 0.0)], cell[("sq_truncate", 1, 0.0)])
    crt = paired_boot(cell[("sq_delete", 3, 0.25)], cell[("sq_truncate", 3, 0.25)])

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(11, 5.0), sharey=True)
    for ax, (arm, title) in zip(axs, ARMS):
        ax.spines[["top", "right"]].set_visible(False); ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.axhline(25, color=INK2, lw=1, ls=":"); ax.text(60, 22.5, "chance (25%)", fontsize=7.5, color=INK2, va="top")
        for k in (1, 3, 5):
            xs, ys, lo, hi = [], [], [], []
            for p in ps:
                d = cell.get((arm, k, p))
                if not d:
                    continue
                x, n = sum(d.values()), len(d); l, h = wilson(x, n)
                xs.append(100 * p); ys.append(100 * x / n); lo.append(100 * l); hi.append(100 * h)
            ax.fill_between(xs, lo, hi, color=PASS_COL[k], alpha=0.09, lw=0)
            ax.plot(xs, ys, color=PASS_COL[k], lw=2, marker=PASS_MK[k], ms=4.5, mec="white", mew=1,
                    label=f"{k} pass{'es' if k > 1 else ''}" + (" (trained setting)" if k == 3 else ""))
            if arm == "sq_truncate":   # direct labels at the left end, where lines separate
                ax.text(-2, ys[0] + (3 if k == 5 else -6 if k == 3 else 0), f"{k}×", ha="right", va="center",
                        fontsize=8.5, color=INK, fontweight="bold")
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.set_xlabel("% of the written reasoning removed"); ax.set_xlim(-8, 108); ax.set_ylim(0, 100)
        ax.set_xticks([0, 10, 25, 50, 75, 100])
    axs[0].set_ylabel("forced answer correct (%)")
    axs[1].legend(frameon=False, fontsize=8, loc="lower left", title="Inkling reads the same text at", title_fontsize=8)
    # headline contrasts
    axs[0].text(30, 80, f"nothing removed, 3× vs 1× (left edge):\n+{100*c31[0]:.1f} pp [{100*c31[1]:.1f}, {100*c31[2]:.1f}]",
                fontsize=8, color=INK)
    t3 = 100 * sum(cell[("sq_truncate", 3, 0.25)].values()) / 80
    d3 = 100 * sum(cell[("sq_delete", 3, 0.25)].values()) / 80
    axs[1].annotate(f"25% removed at 3 passes:\nrandom {d3:.0f}% vs end-cut {t3:.0f}%\n+{100*crt[0]:.1f} pp [{100*crt[1]:.1f}, {100*crt[2]:.1f}]",
                    xy=(25, d3), xytext=(36, 82), fontsize=8, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    fig.suptitle("Loops let Inkling finish unwritten hops, but only the END of the written reasoning is load-bearing",
                 x=0.01, ha="left", fontsize=11.5, color=INK, fontweight="bold", y=0.995)
    fig.text(0.01, 0.915, "Inkling 2 Mini, native exact tokens (B200), run square-20261206-154621 · the SAME 3-pass trace for every cell, "
             "cut before the first answer claim\n80 held-out items, hops 5–8 · one forced A–D token · Wilson 95% bands; "
             "paired item bootstrap (10,000, seed 0) in brackets",
             fontsize=7.3, color=INK2)
    fig.text(0.01, 0.01, "Note: at 0% removed the two arms should be identical; 3 of 240 item readouts differ between arms at 1 and 5 passes "
             "(non-determinism);\neach arm is plotted from its own rows. 1 and 5 passes are off the post-training setting (3).",
             fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.06, 1, 0.90))
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200); fig.savefig(out.with_suffix(".pdf"))
    print("wrote", out, "| 3-1 pass", c31, "| random-end @25% 3 pass", crt)


if __name__ == "__main__":
    main()
