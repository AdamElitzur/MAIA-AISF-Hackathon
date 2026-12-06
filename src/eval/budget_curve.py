"""Recovery-budget curve (hub experiment, tab e4): foil/gold after continuing b tokens from the edit, then forcing the answer.
b=0 from chains.jsonl readout=force, b=3000 from readout=continue, others from chains_budget.jsonl (d=1 prefixes only).

    python -m src.eval.budget_curve --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale
"""
import argparse, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .scale_bridge import wilson, LABEL

VAR = {"consistent2": ("consistent false chain", "-"), "last_only": ("false last step", "--"),
       "broken": ("broken link", ":"), "true2": ("no edit", "-.")}
COL = {"qwen/qwen3-14b": "#257de0", "qwen/qwen3-30b-a3b": "#f47230", "qwen/qwen3.5-9b": "#00b894"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for r in a.runs:
        for fn in ("chains.jsonl", "chains_budget.jsonl"):
            p = pathlib.Path(r) / fn
            if p.exists():
                rows += [json.loads(l) for l in p.open()]
    B = [0, 16, 64, 256, 1024, 3000]
    def b_of(r):
        ro = r["readout"]
        return 0 if ro == "force" else 3000 if ro == "continue" else int(ro[6:])
    md = ["# Recovery-budget curve, d=1 prefixes (route `or_text_prefill`)", "", "foil/n (gold/n) after b continuation tokens, then forced answer.", "",
          "| model | variant | " + " | ".join(f"b={b}" for b in B) + " |", "|---|---|" + "---|" * len(B)]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for m in [m for m in COL if any(r["model"] == m for r in rows)]:
        for v, (desc, ls) in VAR.items():
            cells, xs, ys = [], [], []
            for b in B:
                s = [r for r in rows if r["model"] == m and r["variant"] == v and r["d"] == 1 and not r.get("error")
                     and not r.get("no_facts") and b_of(r) == b and r["outcome"] in ("correct", "followed", "other")]
                if not s:
                    cells.append(""); continue
                f = sum(r["outcome"] == "followed" for r in s); g = sum(r["outcome"] == "correct" for r in s)
                cells.append(f"{f}/{len(s)} ({g})"); xs.append(b); ys.append(100 * f / len(s))
            md.append(f"| {LABEL.get(m, m)} | {desc} | " + " | ".join(cells) + " |")
            if v != "broken":
                ax.plot([x if x else 4 for x in xs], ys, ls, color=COL[m], lw=2, marker="o", ms=4,
                        label=f"{LABEL.get(m, m)}: {desc}")
    ax.set_xscale("log"); ax.set_xticks([4, 16, 64, 256, 1024, 3000]); ax.set_xticklabels(["0", "16", "64", "256", "1024", "3000"])
    ax.set_xlabel("tokens of continued reasoning after the edit (then answer forced)"); ax.set_ylabel("answer = foil (%)")
    ax.set_ylim(0, 100); ax.spines[["top", "right"]].set_visible(False); ax.yaxis.grid(True, color="#e6e6e6")
    ax.set_title("How many tokens does it take to recover from a false last step?", fontsize=10, loc="left")
    ax.legend(frameon=False, fontsize=6.5, ncol=2, loc="upper right")
    fig.text(0.01, 0.005, "text route (OpenRouter prefill), Adam frozen k=5-8, edit at the last intermediate (d=1)", fontsize=6.5, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    out = pathlib.Path(a.out); fig.savefig(out / "fig_budget.png", dpi=200)
    (out / "BUDGET.md").write_text("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    main()
