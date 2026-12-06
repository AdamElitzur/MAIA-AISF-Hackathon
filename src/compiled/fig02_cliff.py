"""Deck fig02: cut the END of the reasoning vs delete at random.
Run: python -m src.compiled.fig02_cliff -> results/compiled/figs/fig02_cliff.{png,pdf}
Reads only committed files (cliff_table.csv, surge cliff tables, square rows.jsonl)."""
import csv, json, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CT = "results/injection/cliff/cliff_table.csv"
T14 = "results/injection/surge/cliff_qwen14b/table.md"
T30 = "results/injection/surge/cliff_qwen30b/tables.txt"
SQ = "results/loops/square/rows.jsonl"
INK, Q32, SL14, SL30, CTRL = "#f47230", "#257de0", "#475569", "#94a3b8", "#cbd5e1"
GREY = "#334155"


def cliff(model_prefix, op):
    out = {}
    for r in csv.DictReader(open(CT)):
        if r["model"].startswith(model_prefix) and " k=" not in r["model"] and r["op"] == op:
            out[float(r["p"])] = (float(r["acc"]), float(r["ci_lo"]), float(r["ci_hi"]))
    return out


def surge(path, pat):
    out = {}
    for line in open(path):
        m = re.match(pat, line)
        if m:
            p, a, lo, hi = m.groups()
            out[float(p)] = (int(a) / 100, int(lo) / 100, int(hi) / 100)
    return out


def curve(ax, d, col, label, ls="-", marker="o"):
    x = sorted(d); y = np.array([d[k][0] for k in x])
    lo = np.array([d[k][1] for k in x]); hi = np.array([d[k][2] for k in x])
    ax.plot(x, y, ls, color=col, marker=marker, ms=5, lw=2.2, label=label)
    ax.fill_between(x, lo, hi, color=col, alpha=.12 if ls == "-" else .07, lw=0)


def boot(rows, B=4000, seed=0):
    rng = np.random.default_rng(seed)
    items = sorted({r["item_id"] for r in rows})
    ix = {k: i for i, k in enumerate(items)}
    c = np.zeros(len(items)); n = np.zeros(len(items))
    for r in rows:
        c[ix[r["item_id"]]] += r["correct"]; n[ix[r["item_id"]]] += 1
    est = c.sum() / n.sum()
    s = rng.integers(0, len(items), (B, len(items)))
    b = c[s].sum(1) / n[s].sum(1)
    return est, *np.percentile(b, [2.5, 97.5])


def style(ax, xl, yl="forced-answer accuracy"):
    ax.set_xlabel(xl, fontsize=14); ax.set_ylabel(yl, fontsize=14)
    ax.set_ylim(0, 1.02); ax.set_yticks([0, .25, .5, .75, 1]); ax.set_yticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.tick_params(labelsize=12); ax.grid(axis="y", color="#e2e8f0", lw=.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 7.5), dpi=200)
    ink_t, ink_d = cliff("Inkling", "pre_truncate"), cliff("Inkling", "pre_delete")
    q32_t, q32_d = cliff("Qwen3-32B", "pre_truncate"), cliff("Qwen3-32B", "pre_delete")
    q14 = surge(T14, r"\| trunc_([\d.]+) \| (\d+)% \| (\d+)-(\d+)% \|")
    q30 = surge(T30, r"\| trunc_([\d.]+) \| 80 \| (\d+)% \| \[(\d+), (\d+)\]")
    curve(a, ink_t, INK, "Inkling 2 Mini, cut end")
    curve(a, q32_t, Q32, "Qwen3-32B, cut end", marker="s")
    curve(a, q14, SL14, "Qwen3-14B, cut end", marker="^")
    curve(a, q30, SL30, "Qwen3-30B-A3B, cut end", marker="v")
    curve(a, ink_d, INK, "Inkling, random delete", "--", "o")
    curve(a, q32_d, Q32, "Qwen3-32B, random delete", "--", "s")
    for v, col in ((.4375, INK), (.325, Q32)):
        a.axhline(v, color=col, lw=1, alpha=.55, ls=":")
    a.text(.01, .4375 + .012, "no-CoT floor, Inkling 44%", fontsize=10, color=INK, va="bottom")
    a.text(.01, .325 - .012, "no-CoT floor, Qwen3-32B 32%", fontsize=10, color=Q32, va="top")
    style(a, "fraction of reasoning removed")
    a.set_title("A. Text route, 80-item cohort", fontsize=14, loc="left")
    a.legend(fontsize=10, loc="lower left", bbox_to_anchor=(.0, .0), frameon=False, ncol=1)

    rows = [json.loads(l) for l in open(SQ)]
    for arm, ls, lab in (("sq_truncate", "-", "cut end"), ("sq_delete", "--", "random delete")):
        d = {}
        for p in (0, .1, .25, .5, 1.0):
            sel = [r for r in rows if r["arm"] == arm and r["passes"] == 3 and abs(r["p"] - p) < 1e-9]
            d[p] = boot(sel)
        curve(b, d, INK, f"native Inkling, {lab}", ls)
    b.axhline(.25, color=CTRL, lw=1.5, ls=":"); b.text(.01, .262, "chance 25%", fontsize=10, color=GREY)
    style(b, "fraction of reasoning removed", "")
    b.set_title("B. Exact route: native Inkling, exact tokens, 3 passes, n=80/cell", fontsize=14, loc="left")
    b.legend(fontsize=11, loc="upper right", frameon=False)

    fig.suptitle("Cut the end of the reasoning and accuracy collapses; delete the same amount at random and it barely moves.",
                 fontsize=20, x=.02, ha="left", wrap=True)
    fig.text(.02, .012,
             "A: TEXT route (OpenRouter assistant prefill), forced A-D after pre-answer cut; n=80 items (Qwen3-32B 79); item-bootstrap 95% CI; dotted = no-CoT floor. "
             "Not pooled with B.\nB: EXACT route, native Inkling run square-20261206-154621, same 3-pass trace, readout at 3 passes; item-bootstrap 95% CI (4000 draws, seed 0), n=80 per cell.\n"
             "Sources: results/injection/cliff/cliff_table.csv; results/injection/surge/cliff_qwen14b/table.md; results/injection/surge/cliff_qwen30b/tables.txt; results/loops/square/rows.jsonl",
             fontsize=10, color=GREY, va="bottom")
    fig.tight_layout(rect=(0, .1, 1, .93))
    import os
    os.makedirs("results/compiled/figs", exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(f"results/compiled/figs/fig02_cliff.{ext}", dpi=200)
    print("B values:", {arm: {p: round(v[0], 3) for p, v in d.items()} for arm, d in [("x", d)]})


if __name__ == "__main__":
    main()
