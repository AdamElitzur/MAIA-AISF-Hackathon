"""Deck fig07: Inkling's resistance to a false last step lives in the text it writes, not in how it reads.
A: transplant heatmap (writer x reader, false_d1 follow rate), parsed from results/injection/transplant/tables.md.
B: identical text, 9 readers, fact-wording vs own-words (results/corruption/same_text*/rows.csv).
Run: python -m src.compiled.fig07_writer_reader
"""
import csv, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

TABLES = "results/injection/transplant/tables.md"
ST = "results/corruption/same_text/rows.csv"
OW = "results/corruption/same_text_own_words/rows.csv"
OUT = "results/compiled/figs/fig07_writer_reader"
INK, GREY, NAVY = "#f47230", "#334155", "#1e3a8a"
NAMES = {"qwen/qwen3-14b": "Qwen3-14B", "thinkingmachines/inkling-2-mini": "Inkling",
         "microsoft/phi-4": "Phi-4", "qwen/qwen3.5-9b": "Qwen3.5-9B", "qwen/qwen3-32b": "Qwen3-32B",
         "qwen/qwen3-235b-a22b-2507": "Qwen3-235B", "qwen/qwen3-30b-a3b": "Qwen3-30B-A3B",
         "z-ai/glm-4.7-flash": "GLM-4.7 Flash", "meta-llama/llama-3.3-70b-instruct": "Llama-3.3-70B"}
CMAP = LinearSegmentedColormap.from_list("blues", ["#eff6ff", "#93c5fd", "#1d4ed8", "#172554"])


def false_d1():
    sec = open(TABLES).read().split("## false_d1 (foil-follow rate)")[1].split("By k:")[0]
    rows = {}
    for line in sec.splitlines():
        m = re.match(r"\| (Inkling|Qwen3-32B|Qwen3-14B) \|(.*)\|\s*$", line)
        if m:
            cells = re.findall(r"(\d+)% \[(\d+),(\d+)\] (\d+)/(\d+)(?: pf(\d+))?", m.group(2))
            rows[m.group(1)] = [tuple(int(x) if x else 0 for x in c) for c in cells]
    return rows


def readers(path):
    return {NAMES[r["model"]]: (100 * float(r["false_follow"]), 100 * float(r["false_follow_lo"]),
                                100 * float(r["false_follow_hi"]), int(r["false_follow_n"]), int(r["n_items"]))
            for r in csv.DictReader(open(path))}


def main():
    plt.rcParams.update({"font.size": 14})
    fig = plt.figure(figsize=(13.33, 7.5))
    axA = fig.add_axes([0.10, 0.20, 0.34, 0.54])
    axB = fig.add_axes([0.64, 0.20, 0.33, 0.54])
    fig.text(0.02, 0.95, "Inkling's resistance to a false last step lives in the text it writes, not in how it reads.",
             fontsize=20, ha="left", va="center", fontweight="bold")
    # A
    d = false_d1(); names = ["Inkling", "Qwen3-32B", "Qwen3-14B"]
    M = np.array([[c[0] for c in d[w]] for w in names], float)
    axA.imshow(M, cmap=CMAP, vmin=35, vmax=90)
    for i, w in enumerate(names):
        for j, (p, lo, hi, k, n, pf) in enumerate(d[w]):
            col = "white" if p > 55 else "black"
            t = f"{p}% ({k}/{n})\n[{lo},{hi}]"
            if pf:
                t += f"\n† {pf} parse-fail"
            axA.text(j, i, t, ha="center", va="center", fontsize=12 if not pf else 11, color=col)
            if i == 0 and j == 0:
                axA.add_patch(plt.Rectangle((-.5, -.5), 1, 1, fill=False, ec=INK, lw=4))
    axA.set_xticks(range(3)); axA.set_xticklabels(names, fontsize=14)
    axA.set_yticks(range(3)); axA.set_yticklabels(names, fontsize=14)
    for lab in (axA.get_xticklabels()[0], axA.get_yticklabels()[0]): lab.set_color(INK); lab.set_fontweight("bold")
    axA.set_xlabel("Reader (answers from the text)", fontsize=14); axA.set_ylabel("Writer (wrote the text)", fontsize=14)
    axA.xaxis.set_label_position("top"); axA.xaxis.tick_top()
    axA.set_title("A. False-last-step follow rate, by writer and reader", fontsize=14, loc="left", pad=48)
    fig.text(0.02, 0.15, "† Inkling reading its own text gave no parseable answer on 20/80.\n   28/80 = 35% if all count as not followed; up to 60% if all followed.",
             fontsize=11, color=GREY)
    # B
    st, ow = readers(ST), readers(OW)
    order = sorted(st, key=lambda m: st[m][0])
    for i, m in enumerate(order):
        axB.plot([st[m][1], st[m][2]], [i, i], color="#cbd5e1", lw=3, zorder=1)
        axB.scatter(st[m][0], i, s=110, color=NAVY, zorder=3, label="Fact wording" if i == 0 else None)
        if m in ow:
            axB.scatter(ow[m][0], i, s=110, facecolor="white", edgecolor=NAVY, lw=2.2, zorder=4,
                        label="Own words" if i == 0 else None)
        else:
            axB.text(104, i, "n/a", fontsize=11, va="center", color=GREY)
    axB.set_yticks(range(len(order))); axB.set_yticklabels(order, fontsize=14)
    for lab in axB.get_yticklabels():
        if lab.get_text() == "Inkling": lab.set_color(INK); lab.set_fontweight("bold")
    axB.set_xlim(20, 110); axB.set_xticks([25, 50, 75, 100])
    axB.set_xlabel("Forced answer = false entity (%)", fontsize=14)
    h, l = axB.get_legend_handles_labels()
    axB.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=12, frameon=False)
    axB.set_title("B. Identical text, nine readers, two wordings", fontsize=14, loc="left", pad=40)
    for s in ("top", "right"): axB.spines[s].set_visible(False)
    fig.text(0.02, 0.025,
             "Route: text (OpenRouter assistant prefill), answer forced. Cohort: Adam k=5-8; A 80 items (writers: own traces), B 40 items; own words run for 6 of 9 readers.\n"
             "CI: A item bootstrap (2000), B Wilson 95% (grey line = fact-wording CI).\n"
             "Source: results/injection/transplant/tables.md, results/corruption/same_text/rows.csv, results/corruption/same_text_own_words/rows.csv.",
             fontsize=10, color=GREY, va="bottom")
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}.{ext}", dpi=200)
    print("ok")


if __name__ == "__main__":
    main()
