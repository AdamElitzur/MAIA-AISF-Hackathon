"""Inkling accuracy grid: ablation x number of loop passes (Milly's native exact-token runs, B200).

    python3 -m src.eval.plot_loops_grid --out results/final/figs/fig_loops_grid.png
A  % of reasoning removed x passes (1/3/5), end-cut vs random deletion; the SAME 3-pass trace in every cell
   (results/loops/square/rows.jsonl, run square-20261206-154621).
B  perturbation type x passes (1/3); each pass count reads the reasoning IT wrote
   (results/loops/native/forced_pre_rows.jsonl, run forced-20261206-153542), hops 5-8, n=80 per cell.
C  writer x reader passes on the unedited pre-answer text (same file, identity + cross rows).
Forced single A-D token after a pre-answer cut; chance 25%.
"""
import argparse, collections, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

INK, INK2 = "#191919", "#666666"
SEQ = LinearSegmentedColormap.from_list("blue", ["#f3f8fe", "#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#c4362f", "#f2b8b3", "#efefef", "#9dc8f7", "#1757ac"])
NAMES = {"pre_identity": "unedited", "pre_one_line": "joined onto one line", "pre_lowercase": "lowercased",
         "pre_no_punct_one_line": "no punctuation, one line", "pre_punct_to_space": "punctuation → spaces",
         "pre_no_punct": "no punctuation", "pre_no_stopwords": "stopwords removed", "pre_punct_period": "all punctuation → '.'",
         "pre_delete_matched_punct": "delete words (matched count)", "pre_shuffle_words": "shuffle words in sentence",
         "pre_shuffle_sents": "shuffle sentences", "pre_mask_entities": "mask entity names", "pre_reverse_sents": "reverse sentence order",
         "pre_entities_only": "entity names only", "pre_empty": "empty reasoning", "forced_immediate": "no reasoning (answer at once)"}


def load(p):
    return [json.loads(l) for l in open(p)]


def text_col(v, vmax=100):
    return "white" if v / vmax > 0.55 else INK


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--square", default="results/loops/square/rows.jsonl")
    ap.add_argument("--forced", default="results/loops/native/forced_pre_rows.jsonl")
    ap.add_argument("--out", default="results/final/figs/fig_loops_grid.png")
    a = ap.parse_args()
    sq = collections.defaultdict(lambda: [0, 0])
    for r in load(a.square):
        if r.get("status", "ok") == "ok":
            c = sq[(r["arm"], r["passes"], float(r["p"]))]; c[0] += bool(r["correct"]); c[1] += 1
    fp = collections.defaultdict(lambda: [0, 0])
    for r in load(a.forced):
        if r["hop_count"] >= 5 and r["status"] == "ok":
            c = fp[(r["arm"], r["loop_count"])]; c[0] += bool(r["correct"]); c[1] += 1

    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "white"})
    fig = plt.figure(figsize=(14, 11.2))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 2.25], width_ratios=[1, 1, 0.62], hspace=0.38, wspace=0.28,
                          left=0.17, right=0.97, top=0.88, bottom=0.07)
    ps = sorted({k[2] for k in sq}); passes = [5, 3, 1]

    # A: two heatmaps
    for j, (arm, title) in enumerate([("sq_truncate", "A1  Cut the END of the reasoning"), ("sq_delete", "A2  Delete RANDOM words")]):
        ax = fig.add_subplot(gs[0, j])
        M = [[100 * sq[(arm, k, p)][0] / sq[(arm, k, p)][1] for p in ps] for k in passes]
        ax.imshow(M, cmap=SEQ, vmin=0, vmax=100, aspect="auto")
        for i, row in enumerate(M):
            for jj, v in enumerate(row):
                ax.text(jj, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5, color=text_col(v), fontweight="bold" if passes[i] == 3 else None)
        ax.set_xticks(range(len(ps))); ax.set_xticklabels([f"{100*p:.0f}" for p in ps], fontsize=8)
        ax.set_yticks(range(3)); ax.set_yticklabels([f"{k} pass{'es' if k > 1 else ''}" for k in passes])
        ax.set_xlabel("% of the written reasoning removed", fontsize=8.5, color=INK2)
        ax.set_title(title, loc="left", fontsize=10.5, color=INK); ax.tick_params(length=0)
    axn = fig.add_subplot(gs[0, 2]); axn.axis("off")
    axn.text(0, 0.95, "How to read A", fontsize=9.5, fontweight="bold", color=INK, va="top")
    axn.text(0, 0.80, "Every cell reads the SAME 3-pass reasoning,\ncut before its first answer claim, then\nshortened from the end (A1) or thinned at\n"
             "random (A2). Only the reader's passes vary.\n\n• 1 → 3 passes: 39% → 71% (+32.5 pp\n  [21, 45], paired item bootstrap)\n• 3 → 5 passes: no gain\n"
             "• 25% removed at 3 passes: end-cut 48%\n  vs random 65% (+17.5 pp [6, 29])\n• 1 pass stays at 25–40% under any edit",
             fontsize=8.3, color=INK2, va="top", linespacing=1.35)

    # B: perturbation x passes (+ delta)
    arms = [k for k in NAMES if (k, 3) in fp]
    arms.sort(key=lambda k: -fp[(k, 3)][0])
    ax = fig.add_subplot(gs[1, 0:2])
    M = [[100 * fp[(k, n)][0] / fp[(k, n)][1] for n in (1, 3)] for k in arms]
    D = [[m[1] - m[0]] for m in M]
    ax.imshow(M, cmap=SEQ, vmin=0, vmax=100, aspect="auto", extent=(-0.5, 1.5, len(arms) - 0.5, -0.5))
    ax.imshow(D, cmap=DIV, norm=TwoSlopeNorm(0, -50, 50), aspect="auto", extent=(1.62, 2.38, len(arms) - 0.5, -0.5))
    for i, k in enumerate(arms):
        for j, n in enumerate((1, 3)):
            x, t = fp[(k, n)]
            v = 100 * x / t
            ax.text(j, i, f"{x}/{t}  ({v:.0f}%)", ha="center", va="center", fontsize=8.3, color=text_col(v))
        d = D[i][0]
        ax.text(2.0, i, f"{d:+.0f}", ha="center", va="center", fontsize=8.5, color="white" if abs(d) > 30 else INK, fontweight="bold")
    ax.set_xlim(-0.5, 2.4); ax.set_ylim(len(arms) - 0.5, -0.5)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["1 pass", "3 passes", "3 − 1 (pp)"]); ax.xaxis.tick_top()
    ax.set_yticks(range(len(arms))); ax.set_yticklabels([NAMES[k] for k in arms])
    ax.tick_params(length=0)
    ax.set_title("B  Perturbation of the pre-answer reasoning × passes (each pass count reads the reasoning it wrote)", loc="left",
                 fontsize=10.5, color=INK, pad=22)

    # C: writer x reader
    ax = fig.add_subplot(gs[1, 2])
    cell = {(3, 3): ("pre_identity", 3), (3, 1): ("pre_cross_from3_identity", 1), (1, 3): ("pre_cross_from1_identity", 3), (1, 1): ("pre_identity", 1)}
    M = [[100 * fp[cell[(w, r)]][0] / fp[cell[(w, r)]][1] for r in (1, 3)] for w in (1, 3)]
    ax.imshow(M, cmap=SEQ, vmin=0, vmax=100, aspect="equal")
    for i, w in enumerate((1, 3)):
        for j, r in enumerate((1, 3)):
            x, t = fp[cell[(w, r)]]
            ax.text(j, i, f"{x}/{t}\n{100*x/t:.0f}%", ha="center", va="center", fontsize=10, color=text_col(100 * x / t), fontweight="bold")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["read at\n1 pass", "read at\n3 passes"]); ax.xaxis.tick_top()
    ax.set_yticks([0, 1]); ax.set_yticklabels(["written at\n1 pass", "written at\n3 passes"]); ax.tick_params(length=0)
    ax.set_title("C  Writer × reader passes\n(unedited pre-answer text)", loc="left", fontsize=10.5, color=INK, pad=30)
    ax.text(-0.5, 2.15, "Only the 3-pass reader on 3-pass text\nreaches 71%: both the extra writing and\nthe extra reading passes are needed.",
            fontsize=8.2, color=INK2, va="top")

    fig.suptitle("Inkling: accuracy by ablation and number of loop passes", x=0.012, ha="left", y=0.975,
                 fontsize=14, fontweight="bold", color=INK)
    fig.text(0.012, 0.935, "Inkling 2 Mini (varloop), native exact tokens on a B200 · held-out puzzles, hops 5–8, n = 80 per cell · pre-answer cut, "
             "one forced A–D token · chance 25% · cells: % correct (colour 0–100%)\n"
             "A: run square-20261206-154621 (results/loops/square/rows.jsonl) · B, C: run forced-20261206-153542 (results/loops/native/forced_pre_rows.jsonl) · "
             "3 passes is the trained setting; 1 and 5 are off-distribution", fontsize=8, color=INK2, va="top")
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200); fig.savefig(out.with_suffix(".pdf"))
    print("wrote", out)
    pct_only(sq, ps, out.with_name(out.stem + "_pct.png"))


def pct_only(sq, ps, out):
    """Standalone grid: % of reasoning removed (columns) x loop passes (rows), both ablation types, cells in %."""
    fig, axs = plt.subplots(2, 1, figsize=(11, 6.4))
    passes = [5, 3, 1]
    for ax, (arm, title) in zip(axs, [("sq_truncate", "Cut the END of the reasoning"), ("sq_delete", "Delete RANDOM words")]):
        M = [[100 * sq[(arm, k, p)][0] / sq[(arm, k, p)][1] for p in ps] for k in passes]
        ax.imshow(M, cmap=SEQ, vmin=0, vmax=100, aspect="auto")
        for i, row in enumerate(M):
            for j, v in enumerate(row):
                ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=10, color=text_col(v),
                        fontweight="bold" if passes[i] == 3 else None)
        ax.set_xticks(range(len(ps))); ax.set_xticklabels([f"{100*p:.0f}%" for p in ps])
        ax.set_yticks(range(3)); ax.set_yticklabels([f"{k} loop pass{'es' if k > 1 else ''}" for k in passes])
        ax.set_title(title, loc="left", fontsize=11, color=INK); ax.tick_params(length=0)
    axs[1].set_xlabel("% of the written reasoning removed (ablation)", color=INK2)
    fig.suptitle("Inkling accuracy: % of reasoning ablated × number of loop passes", x=0.01, ha="left", fontsize=13,
                 fontweight="bold", color=INK)
    fig.text(0.01, 0.905, "Same 3-pass reasoning in every cell, cut before its first answer claim; one forced A–D token; chance 25%\n"
             "Native exact tokens (B200), run square-20261206-154621 · 80 held-out items per cell, hops 5–8 · 3 passes is the trained setting",
             fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    fig.savefig(out, dpi=200); fig.savefig(out.with_suffix(".pdf"))
    print("wrote", out)


if __name__ == "__main__":
    main()
