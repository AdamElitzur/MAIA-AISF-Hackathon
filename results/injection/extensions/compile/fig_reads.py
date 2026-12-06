"""What does the answer read from the written reasoning? Makes fig_reads.png,
fig_reads_twohop.png and fig_reads.md from committed CSVs. Run: python compile/fig_reads.py"""
import csv, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.dirname(HERE)
COL = {"inkling": "#f47230", "qwen32b": "#257de0"}
NAME = {"inkling": "Inkling", "qwen32b": "Qwen3-32B"}

def wilson(x, n, z=1.96):
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)

def load(study, fname=None):
    return list(csv.DictReader(open(os.path.join(EXT, study, fname or study + ".csv"))))

def get(rows, model, key, val, mcol="model", acol="arm", extra=None):
    for r in rows:
        if r[mcol] == model and r[acol] == val and (extra is None or all(r[k] == v for k, v in extra.items())):
            return int(r["correct"]), int(r["n"])
    raise KeyError((model, val))

punct = [r for r in load("punct") if r["part"] == "A"]
lang, arith, which, alias, last = load("lang"), load("arithsym"), load("whichname"), load("alias"), load("lastent")

# (group, label, study, arm column value, baseline arm)
SPEC = [
 ("SURFACE (nothing the answer needs changes)", [
  ("punctuation removed", "punct", punct, "no_punct", "unedited"),
  ("punctuation shuffled", "punct", punct, "punct_shuffled", "unedited"),
  ("Spanish dictionary words", "lang", lang, "es_dict", "en"),
  ("Spanish full text", "lang", lang, "es_full", "en"),
  ("Chinese dictionary words", "lang", lang, "zh_dict", "en"),
  ("operators removed", "arithsym", arith, "3_operators_removed", "1_unedited"),
  ("numbers as words", "arithsym", arith, "5_all_numbers_words", "1_unedited"),
 ]),
 ("POINTER (names or digits the answer points to)", [
  ("last name only reversed", "whichname", which, "last_cot", "unedited"),
  ("earlier names only reversed", "whichname", which, "earlier_cot", "unedited"),
  ("all names reversed (reasoning only)", "whichname", which, "all_cot", "unedited"),
  ("all names reversed (reasoning + context)", "whichname", which, "all_both", "unedited"),
  ("code words + legend in reasoning", "alias", alias, "legend_cot", "unedited"),
  ("code words, no legend", "alias", alias, "no_legend", "unedited"),
  ("code words, wrong legend", "alias", alias, "shuffled", "unedited"),
  ("one entity only: last name", "lastent", last, "e1", None),
  ("one entity only: a false name", "lastent", last, "wrong", None),
  ("all digits removed", "arithsym", arith, "7_digits_removed", "1_unedited"),
 ]),
 ("FLOORS (reasoning empty)", [
  ("empty (lang items)", "lang", lang, "empty", "en"),
  ("empty (whichname items)", "whichname", which, "empty", "unedited"),
  ("empty (alias items)", "alias", alias, "empty", "unedited"),
  ("empty (lastent items)", "lastent", last, "empty", None),
  ("empty (arithsym items)", "arithsym", arith, "8_empty", "1_unedited"),
 ]),
]

def cell(rows, model, arm):
    return get(rows, model, "arm", arm)

# build rows, order inside group by mean accuracy (high to low)
table = []
for g, items in SPEC:
    its = []
    for lab, st, rows, arm, base in items:
        vals = {m: cell(rows, m, arm) for m in COL}
        bases = {m: cell(rows, m, base) if base else None for m in COL}
        its.append((lab, st, arm, vals, bases))
    its.sort(key=lambda t: -sum(v[0] / v[1] for v in t[3].values()))
    table.append((g, its))

fig, axes = plt.subplots(1, 2, figsize=(13, 10.5), sharey=True)
y = 0; yt = []; yl = []; heads = []
ypos = []
for g, its in table:
    heads.append((y, g)); y += 1
    for it in its:
        ypos.append((y, it)); yt.append(y); yl.append(f"{it[0]}  [{it[1]}]"); y += 1
    y += 0.6
for ax, m in zip(axes, COL):
    for yy, (lab, st, arm, vals, bases) in ypos:
        x, n = vals[m]; lo, hi = wilson(x, n); p = x / n
        ax.errorbar(p, yy, xerr=[[p - lo], [hi - p]], fmt="o", color=COL[m], ms=6, capsize=2, lw=1.5, zorder=3)
        ax.text(1.03, yy, f"{x}/{n}", va="center", fontsize=8, color="#333")
        if bases[m]:
            bx, bn = bases[m]
            ax.plot([bx / bn] * 2, [yy - 0.35, yy + 0.35], color="#555", lw=1.6, zorder=2)
    for yy, g in heads:
        ax.text(0.0, yy, g, fontsize=9.5, fontweight="bold", va="center", color="#222")
        ax.axhline(yy + 0.5, color="#ddd", lw=0.6)
    ax.axvline(0.25, color="#888", ls="--", lw=1)
    ax.set_xlim(-0.02, 1.15); ax.set_xticks([0, .25, .5, .75, 1])
    ax.set_xlabel("forced-answer accuracy (Wilson 95%)"); ax.set_title(NAME[m], color=COL[m], fontsize=13, fontweight="bold")
    ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
axes[0].set_yticks(yt); axes[0].set_yticklabels(yl, fontsize=8.5); axes[0].invert_yaxis()
fig.suptitle("The answer reads which entity the reasoning points to, not its wording or punctuation", fontsize=13, fontweight="bold", y=0.985)
fig.text(0.5, 0.012, "Dot = accuracy with x/n at right; bar = Wilson 95%. Grey tick = that study's own unedited baseline (cohorts differ: n and items vary by study; "
         "lastent has none, its floor is the empty row).\nDashed line = 25% chance. Forced answer after the partial reasoning, text prefill, temperature 0. "
         "Mostly 1 hop left; arithsym is arithmetic, the rest are lookup puzzles.", ha="center", fontsize=8, color="#444")
fig.tight_layout(rect=(0, 0.045, 1, 0.965))
fig.savefig(os.path.join(HERE, "fig_reads.png"), dpi=150)

# ---------------- twohop
two = load("twohop")
EDITS = [("unedited", "unedited"), ("no_punct", "punctuation removed"), ("es_full", "Spanish full text"), ("ent_rev", "all names reversed"), ("empty", "empty")]
fig, axs = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True, sharey=True)
for i, mode in enumerate(["force", "cont"]):
    for j, left in enumerate(["2", "3"]):
        ax = axs[i][j]
        for k, (a, lab) in enumerate(EDITS):
            for off, m in zip((-0.15, 0.15), COL):
                for r in two:
                    if r["model"] == m and r["left"] == left and r["mode"] == mode and r["arm"] == a:
                        x, n = int(r["correct"]), int(r["n"]); lo, hi = wilson(x, n); p = x / n
                        ax.errorbar(p, k + off, xerr=[[p - lo], [hi - p]], fmt="o", color=COL[m], ms=5, capsize=2)
                        ax.text(1.03, k + off, f"{x}/{n}", fontsize=7.5, va="center")
        ax.axvline(0.25, color="#888", ls="--", lw=1)
        ax.set_yticks(range(len(EDITS))); ax.set_yticklabels([e[1] for e in EDITS])
        ax.set_xlim(-0.02, 1.15)
        ax.set_title(f"{'forced answer' if mode == 'force' else 'continued (free generation)'}, {left} hops left", fontsize=10)
        ax.grid(axis="x", color="#eee")
axs[0][0].invert_yaxis()
for m in COL: axs[0][0].plot([], [], "o", color=COL[m], label=NAME[m])
axs[0][0].legend(loc="upper left", bbox_to_anchor=(0.0, -0.0), fontsize=8, ncol=2, frameon=False) if False else fig.legend(*axs[0][0].get_legend_handles_labels(), loc="upper right", bbox_to_anchor=(0.995,0.93), fontsize=8, ncol=2, frameon=False)
fig.suptitle("With 2 hops left, reversed names fall to the floor and punctuation does not; at 3 hops even unedited is low", fontsize=11.5, fontweight="bold")
fig.text(0.5, 0.01, "Wilson 95%, x/n at right (n=30 per cell). Dashed = 25% chance. Continued runs count unparsed as wrong (see fig_reads.md).\nQwen continued-unedited is mostly unparsed (23/30, 24/30): an output-format artifact, not a reading effect.", ha="center", fontsize=8, color="#444")
fig.tight_layout(rect=(0, 0.05, 1, 0.95))
fig.savefig(os.path.join(HERE, "fig_reads_twohop.png"), dpi=150)

# ---------------- markdown
SRC = {"punct": "punct/punct.csv (part A)", "lang": "lang/lang.csv", "arithsym": "arithsym/arithsym.csv", "whichname": "whichname/whichname.csv",
       "alias": "alias/alias.csv", "lastent": "lastent/lastent.csv"}
L = ["# fig_reads: what does the answer read from the written reasoning?", "",
     "Figure: `fig_reads.png` (script `fig_reads.py`, reads the committed CSVs). All cells are forced answers after the model's own correct partial reasoning, edited; text prefill, temperature 0. "
     "Accuracy = x/n with Wilson 95% interval. Every study has its own items and baseline, so cohorts differ: compare an edit with its own study's unedited row, not across studies. "
     "lastent has no unedited row; its reference is the empty row. 25% chance. Hops left: 1 except twohop and the lastent e2/e3 arms (not plotted).", "",
     "| group | edit | study (source) | model | x/n | acc [Wilson 95%] | study unedited baseline x/n |", "|---|---|---|---|---|---|---|"]
for g, its in table:
    for lab, st, arm, vals, bases in its:
        for m in COL:
            x, n = vals[m]; lo, hi = wilson(x, n)
            b = f"{bases[m][0]}/{bases[m][1]}" if bases[m] else "none (see empty row)"
            L.append(f"| {g.split(' (')[0]} | {lab} (`{arm}`) | {st} ({SRC[st]}) | {NAME[m]} | {x}/{n} | {x/n:.2f} [{lo:.2f}, {hi:.2f}] | {b} |")
L += ["", "## Two-hop panel (`fig_reads_twohop.png`, source twohop/twohop.csv)", "",
      "Same edits with 2 or 3 hops left. `force` = forced answer; `cont` = continued generation (unparsed counted as wrong, shown in the last column).", "",
      "| model | hops left | mode | edit | x/n | acc [Wilson 95%] | unparsed |", "|---|---|---|---|---|---|---|"]
for r in two:
    x, n = int(r["correct"]), int(r["n"]); lo, hi = wilson(x, n)
    L.append(f"| {NAME[r['model']]} | {r['left']} | {r['mode']} | {r['arm']} | {x}/{n} | {x/n:.2f} [{lo:.2f}, {hi:.2f}] | {r['unparsed']} |")
L += ["", "## Notes and limits",
      "- twohop cont, Qwen unedited: 7/30 and 6/30 correct with 23 and 24 unparsed, while punctuation-removed gets 25/30 with 5 unparsed. Treat Qwen continued cells as format-limited, not as evidence about reading.",
      "- Small n (15 to 70 items per cell); differences under about 10 points are not resolved. Intervals are recomputed here from x/n and may differ in the third decimal from the study CSVs.",
      "- punct part A uses n=20 items (its arithmetic part B is at chance and is not plotted). lastent: n=30, k=5-8, no unedited arm.",
      "- arithsym digits removed: Qwen had 23 of 70 unparsed, counted as wrong. alias no-legend: Qwen 17 of 36 unparsed, Inkling 4.",
      "- 'All digits removed' is on arithmetic items, not lookup puzzles. Digits removed: Inkling 20/70, Qwen 18/70; empty reasoning: Inkling 21/70, Qwen 23/70 (arithsym.csv)."]
open(os.path.join(HERE, "fig_reads.md"), "w").write("\n".join(L) + "\n")
