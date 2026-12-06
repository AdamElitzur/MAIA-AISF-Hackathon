"""Figure for the prompt-swap result: python src/loops/plot_prompt_swap.py -> results/loops/prompt_swap/fig_prompt_swap.png"""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.loads(Path("results/loops/prompt_swap/summary.json").read_text())
SERIES = [("Answer follows the changed prompt · 3 passes", "prompt", 3, "#257de0"),
          ("Answer follows the original reasoning · 3 passes", "cot", 3, "#f47230"),
          ("Answer follows the changed prompt · 1 pass", "prompt", 1, "#00b894")]
GROUPS = [("none", "No reasoning"), ("pre", "Reasoning cut\nbefore the answer"), ("full", "Full reasoning\n(states the answer)")]
PANELS = [("fact_swap", "Last fact edited to point at the decoy"), ("opt_shift", "Option letters rotated (A→B→C→D→A)")]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
w = 0.26
for ax, (pv, title) in zip(axes, PANELS):
    for gi, (cv, _) in enumerate(GROUPS):
        for si, (lab, key, L, col) in enumerate(SERIES):
            c = d[f"ps_{pv}_{cv}|{L}"]; v = c[key] / c["n"]
            x = gi + (si - 1) * (w + 0.02)
            ax.bar(x, v, w, color=col, edgecolor="white", linewidth=1.5, label=lab if gi == 0 and ax is axes[0] else None)
            ax.text(x, v + 0.015, f"{c[key]}", ha="center", va="bottom", fontsize=8, color="#333")
    ax.axhline(0.25, color="#999", lw=1, ls=":"); ax.text(2.55, 0.26, "chance", fontsize=8, color="#666", ha="right")
    ax.set_xticks(range(3)); ax.set_xticklabels([g[1] for g in GROUPS], fontsize=9)
    ax.set_title(title, fontsize=11, loc="left"); ax.set_ylim(0, 1.08)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
axes[0].set_ylabel("Share of answers (n = 80, hops 5–8)")
axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Keep Inkling's reasoning, change the prompt: a written conclusion wins; without one, the prompt wins",
             fontsize=12, x=0.01, ha="left")
fig.text(0.01, -0.07, "Native Inkling 2 Mini (exact tokens, B200), own 3-pass traces, forced A–D answer. Run prompt_swap-20261206-160307. "
         "Bar labels = count of 80. Fact swap: both chains end at the decoy, so no-reasoning already picks it 33/80.", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.06, 1, 0.95))
out = Path("results/loops/prompt_swap/fig_prompt_swap.png"); fig.savefig(out, dpi=180, bbox_inches="tight"); print(out)
