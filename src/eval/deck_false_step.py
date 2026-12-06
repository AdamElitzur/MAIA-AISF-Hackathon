"""Deck figure: a false LAST written step steers the forced answer (text route, or_text_prefill).
Left: each model reading ITS OWN reasoning (leak-filtered Table B, Adam held-out k=5-8, item bootstrap).
Right: 9 readers on IDENTICAL text (Adam same_text, 40 items k=5-8, Wilson).
Run: python -m src.eval.deck_false_step  -> results/injection/deck/fig_false_last_step.png
"""
import csv, io, subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OWN = [  # TABLE_B_CLEAN.md (follow %, lo, hi, n) ; control %
    ("Qwen3.5-9B", 100, 100, 100, 32, 0), ("Qwen3-30B-A3B", 98, 92, 100, 40, 0),
    ("Qwen3-32B", 98, 95, 100, 62, 0), ("Qwen3-14B", 92, 85, 100, 40, 0),
    ("Inkling 2 Mini", 69, 55, 83, 42, 2)]
NAMES = {"qwen/qwen3-14b": "Qwen3-14B", "thinkingmachines/inkling-2-mini": "Inkling 2 Mini",
         "microsoft/phi-4": "Phi-4", "qwen/qwen3.5-9b": "Qwen3.5-9B", "qwen/qwen3-32b": "Qwen3-32B",
         "qwen/qwen3-235b-a22b-2507": "Qwen3-235B", "qwen/qwen3-30b-a3b": "Qwen3-30B-A3B",
         "z-ai/glm-4.7-flash": "GLM-4.7 Flash", "meta-llama/llama-3.3-70b-instruct": "Llama-3.3-70B"}
INK, OTHER, CTRL = "#c2410c", "#64748b", "#cbd5e1"


def same_text():
    txt = subprocess.run(["git", "show", "origin/adam/data:results/corruption/same_text/rows.csv"],
                         capture_output=True, text=True).stdout
    rows = [(NAMES.get(r["model"], r["model"]), 100 * float(r["false_follow"]), 100 * float(r["false_follow_lo"]),
             100 * float(r["false_follow_hi"]), int(r["n_items"]), 100 * float(r["true_follow"]))
            for r in csv.DictReader(io.StringIO(txt))]
    return sorted(rows, key=lambda r: -r[1])


def panel(ax, rows, title):
    y = range(len(rows))[::-1]
    for yi, (m, f, lo, hi, n, c) in zip(y, rows):
        col = INK if m.startswith("Inkling") else OTHER
        ax.barh(yi, f, color=col, height=.62)
        ax.errorbar(f, yi, xerr=[[f - lo], [hi - f]], color="black", capsize=3, lw=1.2)
        ax.barh(yi, max(c, .8), color=CTRL, height=.62)
        ax.text(102, yi, f"{f:.0f}%  (n={n})", va="center", fontsize=12)
    ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], fontsize=13)
    ax.set_xlim(0, 125); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("forced answer = the false entity (%)", fontsize=12)
    ax.set_title(title, fontsize=14, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw={"width_ratios": [5, 9]})
    panel(axes[0], OWN, "A. Each model reads its OWN reasoning\n(leak-filtered, Adam held-out k=5-8)")
    panel(axes[1], same_text(), "B. Nine readers, IDENTICAL reasoning text\n(Adam same_text, 40 items k=5-8)")
    fig.suptitle("Swap the last written intermediate for a wrong entity: the forced answer follows it",
                 fontsize=16, x=.01, ha="left")
    fig.text(.01, .005, "Text route (OpenRouter prefill, pinned providers), pre-answer cut, forced A-D. Grey stub = same edit with the TRUE entity (0-2%). "
             "Bars: 95% CI (A item bootstrap, B Wilson).\nPanel A only: earlier-step edits (d>=2) <=2%. Panel B prefix = puzzle fact sentences; "
             "own-words control (same 40 items): Inkling 37/40, Qwen3-32B 34/40, Phi-4 38/40, Llama-3.3-70B 15/40.", fontsize=10, color="#334155")
    fig.tight_layout(rect=(0, .06, 1, .93))
    for ext in ("png", "pdf"):
        fig.savefig(f"results/injection/deck/fig_false_last_step.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
