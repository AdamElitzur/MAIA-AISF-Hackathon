"""Combined summary figure + cross-check numbers for results/injection/extensions/.

No model calls. Reads the sub-studies' CSVs and gzipped rows and writes
results/injection/extensions/summary/{fig_summary.png, numbers.json, derived_by_remaining.csv, panel_c.csv}.

    python -m src.cot.ext.summary

Panel (b) is recomputed from remaining_hops/rows.jsonl.gz keeping only "derived" cuts: the cut prefix
(rebuilt with remaining_hops.cuts from the stored full-CoT trace) names every chain entity up to hop j.
All inputs are text route (OpenRouter assistant prefill, not exact token replay).
"""
import collections, csv, gzip, json, math, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.cot.ext.remaining_hops import ROOT, SETS, cuts, word

EXT = ROOT / "results" / "injection" / "extensions"
OUT = EXT / "summary"
INK, QW = "thinkingmachines/inkling-2-mini", "qwen/qwen3-32b"
NAME = {INK: "Inkling 2 Mini", QW: "Qwen3-32B"}
COL = {INK: "#0072B2", QW: "#D55E00"}          # Okabe-Ito blue / vermillion, same per model in all panels
MARK = {INK: "o", QW: "s"}
INKC, GRID = "#222222", "#DDDDDD"
CHANCE = 0.25


def wilson(x, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 2
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def rows_of(name):
    with gzip.open(EXT / name / "rows.jsonl.gz", "rt") as f:
        return [json.loads(l) for l in f]


def derived_flags():
    """{(model, item_id, j): (names chain[1..j], names chain[0..j])} for every cut of a correct full-CoT trace."""
    items, flags = {}, {}
    for fx in SETS.values():
        for line in open(ROOT / fx):
            it = json.loads(line)
            items[it["id"]] = it
    for name in SETS:
        for line in gzip.open(ROOT / "results/injection/text_route" / name / "shards/traces.jsonl.gz", "rt"):
            t = json.loads(line)
            it = items.get(t["item_id"])
            if not it or t["model"] not in NAME or t["condition"] != "full" or t["status"] != "ok":
                continue
            if t["original_answer"] != it["answer"]:
                continue
            for j, pre in cuts(t["reasoning_text"], it["chain"]).items():
                has = [bool(word(e).search(pre)) for e in it["chain"][:j + 1]]
                flags[(t["model"], it["id"], j)] = (all(has[1:]), all(has))
    return flags


def compute():
    N = {}
    # ---- (a) capacity: observed immediate accuracy + M2 probit fit ----
    fit = {}
    for r in csv.DictReader(open(EXT / "capacity" / "capacity_fits.csv")):
        if r["fit"].startswith("M2"):
            fit[r["model"]] = {k: float(r[k]) for k in ("par1", "par2", "k50", "k50_lo", "k50_hi")}
    obs = collections.defaultdict(dict)
    for r in csv.DictReader(open(EXT / "capacity" / "fit_curve.csv")):
        if r["observed_n"]:
            obs[r["model"]][int(r["k"])] = (int(r["observed_correct"]), int(r["observed_n"]))
    N["capacity"] = {"fit": fit, "immediate": {m: {k: list(v) for k, v in d.items()} for m, d in obs.items()}}
    imm = {INK: obs["inkling"], QW: obs["qwen"]}
    fits = {INK: fit["inkling"], QW: fit["qwen"]}

    # ---- (b) remaining hops, derived cuts only ----
    flags = derived_flags()
    rh = rows_of("remaining_hops")
    missing = [r["key"] for r in rh if (r["model"], r["item_id"], r["j"]) not in flags]
    tab = collections.defaultdict(lambda: [0, 0])      # (model, remaining, kind) -> [correct, n]
    for r in rh:
        if r["k"] < 5 or r["j"] < 1 or (r["model"], r["item_id"], r["j"]) not in flags:
            continue
        d1, d0 = flags[(r["model"], r["item_id"], r["j"])]
        for kind, ok in (("derived", d1), ("factlist", not d1), ("derived_incl_start", d0), ("all", True)):
            if ok:
                c = tab[(r["model"], r["remaining"], kind)]
                c[0] += int(r["correct"]); c[1] += 1
    with open(OUT / "derived_by_remaining.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "hops_left", "subset", "correct", "n", "acc", "ci_lo", "ci_hi", "immediate_correct", "immediate_n"])
        for (m, rem, kind), (x, n) in sorted(tab.items()):
            lo, hi = wilson(x, n)
            ic, i_n = imm[m].get(rem, ("", ""))
            w.writerow([NAME[m], rem, kind, x, n, round(x / n, 3), round(lo, 3), round(hi, 3), ic, i_n])
    N["remaining_hops"] = {"rows": len(rh), "rows_without_trace_match": len(missing),
                           "cells": {f"{NAME[m]}|{rem}|{kind}": v for (m, rem, kind), v in sorted(tab.items())}}

    # ---- (c) mechanism at 3 hops left: the cells that have every arm (reduction subset) ----
    mech = rows_of("mechanism")
    by = collections.defaultdict(dict)                 # (model, cond) -> {(item, j): correct}
    for r in mech:
        if r["remaining"] == 3:
            by[(r["model"], r["cond"])][(r["item_id"], r["j"])] = int(r["correct"])
    for r in rh:                                       # the cut-trace arm is not re-run in mechanism; it is the remaining_hops row
        if r["remaining"] == 3 and r["k"] >= 5 and r["j"] >= 1:
            by[(r["model"], "cut_mid")][(r["item_id"], r["j"])] = int(r["correct"])
    arms = [("cut_mid", "Cut trace\n(own reasoning so far)"),
            ("restate_only", "Restatement only\n(\"So far: … is <entity>\")"),
            ("restate_reduce", "+ reduction sentence (\"So\nthe question reduces to …\")"),
            ("cont_full", "Cut trace + short own\ncontinuation (≤100 tokens)"),
            ("fresh_sub", "Fresh 3-hop sub-question\n(immediate answer)")]
    pc = {}
    with open(OUT / "panel_c.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "condition", "cells", "correct", "n", "acc", "ci_lo", "ci_hi"])
        for m in (INK, QW):
            sub = set(by[(m, "restate_reduce")])
            for cells, keep in (("reduction subset", sub),
                                ("reduction subset, derived cuts", {c for c in sub if flags.get((m, c[0], c[1]), (False,))[0]}),
                                ("all 3-left cells", None)):
                for cond, _ in arms + [("cont_w25", ""), ("cont_w8", ""), ("fresh_sub_force", ""), ("cut_sentence", "")]:
                    d = by[(m, cond)]
                    v = [x for c, x in d.items() if keep is None or c in keep]
                    lo, hi = wilson(sum(v), len(v))
                    w.writerow([NAME[m], cond, cells, sum(v), len(v), round(sum(v) / len(v), 3), round(lo, 3), round(hi, 3)])
                    pc[(m, cond, cells)] = (sum(v), len(v))
    N["mechanism_3_left"] = {f"{NAME[m]}|{c}|{s}": list(v) for (m, c, s), v in pc.items()}
    json.dump(N, open(OUT / "numbers.json", "w"), indent=1, sort_keys=True)
    return imm, fits, tab, arms, pc


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#888888")
    ax.tick_params(colors="#444444", labelsize=9, length=3)
    ax.set_axisbelow(True)


def pct(ax, axis="y"):
    t = [0, .25, .5, .75, 1]
    (ax.set_yticks if axis == "y" else ax.set_xticks)(t)
    (ax.set_yticklabels if axis == "y" else ax.set_xticklabels)([f"{int(v * 100)}%" for v in t])


def figure(imm, fits, tab, arms, pc):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "text.color": INKC, "axes.labelcolor": "#444444"})
    fig = plt.figure(figsize=(12.8, 4.8))
    Y0, H = 0.27, 0.50
    a, b, c = fig.add_axes([0.048, Y0, 0.245, H]), fig.add_axes([0.345, Y0, 0.245, H]), fig.add_axes([0.752, Y0, 0.238, H])

    # (a)
    style(a)
    ks = np.linspace(1, 8, 300)
    for m in (INK, QW):
        f = fits[m]
        a.plot(ks, [CHANCE + (1 - CHANCE) * (1 - phi((k - f["par1"]) / f["par2"])) for k in ks], color=COL[m], lw=2, zorder=3)
        x = sorted(imm[m])
        y = [imm[m][k][0] / imm[m][k][1] for k in x]
        ci = [wilson(*imm[m][k]) for k in x]
        a.errorbar(x, y, yerr=[[v - l for v, (l, h) in zip(y, ci)], [h - v for v, (l, h) in zip(y, ci)]], fmt=MARK[m],
                   color=COL[m], ms=6, mec="white", mew=1, elinewidth=1, capsize=0, zorder=4)
        a.plot([f["k50"]] * 2, [0, 0.625], color=COL[m], lw=1, ls=":", zorder=2)
        a.plot([f["k50_lo"], f["k50_hi"]], [0.035 if m == INK else 0.075] * 2, color=COL[m], lw=3, solid_capstyle="butt", zorder=3)
    a.axhline(0.625, color="#BBBBBB", lw=0.8, ls=":", zorder=1)
    a.text(1.0, 0.64, "halfway to chance (62.5%)", fontsize=8, color="#666666", va="bottom")
    fi, fq = fits[INK], fits[QW]
    a.text(5.9, 0.86, f"Inkling 2 Mini\nk50 = {fi['k50']:.1f} hops\n[{fi['k50_lo']:.2f}, {fi['k50_hi']:.2f}]", fontsize=9, va="center")
    a.text(2.15, 0.40, f"Qwen3-32B\nk50 = {fq['k50']:.2f} hops\n[{fq['k50_lo']:.2f}, {fq['k50_hi']:.2f}]", fontsize=9, va="center")
    a.plot([5.85, 5.2], [0.82, 0.72], color=COL[INK], lw=0.8); a.plot([3.75, 4.5], [0.44, 0.62], color=COL[QW], lw=0.8)
    a.set_xlabel("hops in the question (k)")
    a.set_title("(a) Without written reasoning, accuracy\nholds to 3–4 hops, then falls to chance", fontsize=10.5, loc="left", fontweight="bold")
    a.text(0, -0.2, "Immediate answers; n = 30 items per point per model.\nBars: 95% Wilson. Curve: probit capacity fit, floor 25%.\nk50 = halfway to chance; thick bar on axis = its 95% CI.",
           transform=a.transAxes, fontsize=8, color="#555555", va="top")

    # (b)
    style(b)
    rems = [1, 2, 3, 4, 5, 6, 7]
    ns = {}
    for m in (INK, QW):
        cells = [tab[(m, r, "derived")] for r in rems]
        y = [x / n for x, n in cells]
        ci = [wilson(x, n) for x, n in cells]
        ns[m] = [n for _, n in cells]
        b.errorbar(rems, y, yerr=[[v - l for v, (l, h) in zip(y, ci)], [h - v for v, (l, h) in zip(y, ci)]], fmt=MARK[m] + "-",
                   color=COL[m], lw=2, ms=6, mec="white", mew=1, elinewidth=1, zorder=4)
        b.plot(rems, [imm[m][r][0] / imm[m][r][1] for r in rems], MARK[m] + "--", color=COL[m], lw=1.3, ms=4.5, mfc="white", zorder=3)
    b.set_xlabel("hops left unwritten\n(immediate answer: hops in the question)")
    b.set_title("(b) Finishing a part-written chain is harder\nthan answering a short question outright", fontsize=10.5, loc="left", fontweight="bold")
    b.text(0, -0.2, f"Cut traces: k = 5–8 pooled, derived cuts only. n per point:\nInkling {min(ns[INK][:4])}–{max(ns[INK][:4])} at 1–4 left, {min(ns[INK][4:])}–{max(ns[INK][4:])} at 5–7; "
           f"Qwen {min(ns[QW][:4])}–{max(ns[QW][:4])}, {min(ns[QW][4:])}–{max(ns[QW][4:])}.\nImmediate: n = 30. Bars: 95% Wilson over rows.",
           transform=b.transAxes, fontsize=8, color="#555555", va="top")

    for ax in (a, b):
        ax.axhline(CHANCE, color="#777777", lw=1, ls="--", zorder=1)
        ax.set_ylim(0, 1.04); pct(ax)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_ylabel("answers correct")
    a.set_xlim(0.7, 8.3); a.set_xticks(range(1, 9))
    a.text(0.8, CHANCE - 0.015, "chance 25%", fontsize=8, color="#555555", ha="left", va="top")
    b.set_xlim(0.7, 7.3); b.set_xticks(rems)
    b.text(0.8, CHANCE - 0.015, "chance 25%", fontsize=8, color="#555555", ha="left", va="top")
    return fig, (a, b, c), ns


def finish(fig, axes, arms, pc, tab, imm):
    a, b, c = axes
    # direct labels for (b), placed after looking at the render
    def acc(m, r):
        x, n = tab[(m, r, "derived")]; return x / n
    for y, ls, lw, lab in ((0.135, "-", 2, "trace cut, this many hops unwritten"), (0.055, "--", 1.3, "immediate answer, no reasoning")):
        b.plot([2.0, 2.55], [y, y], ls, color="#555555", lw=lw)
        b.text(2.7, y, lab, fontsize=8.5, va="center")

    # (c) dot plot with Wilson CIs
    style(c)
    SUB = "reduction subset"
    for i, (cond, lab) in enumerate(arms):
        for m, dy in ((INK, -0.16), (QW, 0.16)):
            x, n = pc[(m, cond, SUB)]
            lo, hi = wilson(x, n)
            c.plot([lo, hi], [i + dy] * 2, color=COL[m], lw=2, solid_capstyle="butt", zorder=3)
            c.plot([x / n], [i + dy], MARK[m], color=COL[m], ms=7, mec="white", mew=1, zorder=4)
            right = hi < 0.83
            c.text(hi + 0.02 if right else lo - 0.02, i + dy, f"{x}/{n}", fontsize=8.5, va="center", ha="left" if right else "right")
    c.set_yticks(range(len(arms))); c.set_yticklabels([l for _, l in arms], fontsize=8.5, color=INKC)
    c.set_ylim(len(arms) - 0.5, -0.75)
    c.axvline(CHANCE, color="#777777", lw=1, ls="--", zorder=1)
    c.text(CHANCE - 0.015, -0.7, "chance\n25%", fontsize=8, color="#555555", ha="right", va="top")
    c.set_xlim(0, 1.04); pct(c, "x"); c.grid(axis="x", color=GRID, lw=0.6)
    c.tick_params(axis="y", length=0)
    c.set_xlabel("answers correct, 3 hops left")
    c.set_title("(c) The 3 hops are within silent reach: one sentence\nre-posing the question recovers most of the loss", fontsize=10.5, loc="left", fontweight="bold", x=-0.6)
    ni, nq = pc[(INK, "cut_mid", SUB)][1], pc[(QW, "cut_mid", SUB)][1]
    c.text(-0.6, -0.2, f"Same cells in every row: n = {ni} (Inkling), {nq} (Qwen); k = 5–8,\neven-numbered items. Bars: 95% Wilson. "
           "Restatement and reduction\nsentences are our text, not the model's.", transform=c.transAxes, fontsize=8, color="#555555", va="top")
    # legend (identity is also direct-labelled in a, b)
    h = [plt.Line2D([], [], color=COL[m], marker=MARK[m], mec="white", ms=7, lw=2, label=NAME[m] + (" (3 passes)" if m == INK else "")) for m in (INK, QW)]
    fig.legend(handles=h, loc="upper right", bbox_to_anchor=(0.995, 1.0), ncol=2, frameon=False, fontsize=9.5)
    fig.text(0.008, 0.985, "Text route (OpenRouter assistant prefill, not exact token replay) · synthetic multi-hop lookups · temperature 0",
             fontsize=9, color="#444444", va="top", ha="left")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    imm, fits, tab, arms, pc = compute()
    fig, axes, _ = figure(imm, fits, tab, arms, pc)
    finish(fig, axes, arms, pc, tab, imm)
    fig.savefig(OUT / "fig_summary.png", dpi=150, metadata={"Software": None})
    print("wrote", OUT / "fig_summary.png")


if __name__ == "__main__":
    main()
