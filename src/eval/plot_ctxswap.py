"""Context-tampering figure: python3 -m src.eval.plot_ctxswap (reads findings.csv, writes fig_ctxswap.png)."""
import csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = "results/injection/text_route/e4_scale/"
R = [r for r in csv.DictReader(open(D + "findings.csv")) if r["exp"] == "ctxswap"]
models = ["Qwen3-14B", "Qwen3-30B-A3B", "Qwen3.5-9B"]
arms = [("no swap (control)", "#9aa0a6", "no swap (control)"), ("last fact swapped · forced", "#f47230", "swapped, forced answer"),
        ("last fact swapped · keeps reasoning", "#257de0", "swapped, keeps reasoning")]
fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
w = 0.26
for j, (arm, col, lab) in enumerate(arms):
    for i, m in enumerate(models):
        r = next(r for r in R if r["model"] == m and r["arm"] == arm)
        x, y, lo, hi = i + (j - 1) * w, float(r["rate"]) * 100, float(r["lo"]) * 100, float(r["hi"]) * 100
        ax.bar(x, y, w - 0.03, color=col, label=lab if i == 0 else None)
        ax.errorbar(x, y, yerr=[[max(0, y - lo)], [max(0, hi - y)]], color="#333", lw=1, capsize=2)
        ax.text(x, max(y, hi) + 2, f'{r["x"]}/{r["n"]}', ha="center", fontsize=6.5)
ax.set_xticks(range(3), models); ax.set_ylim(0, 115); ax.set_ylabel("answer = foil (%)")
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.25)
ax.legend(frameon=False, fontsize=7.5, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13))
fig.text(0.01, 0.01, "The prefix is the model's own unedited CoT; only the prompt's last-hop facts are swapped (gold<->foil chain). \nText route or_text_prefill, "
         "Adam held-out k=5-8, d=1 cut, prefix not yet naming the answer. Wilson 95%.", fontsize=5.8, color="#555")
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(D + "fig_ctxswap.png")
print("wrote", D + "fig_ctxswap.png")
