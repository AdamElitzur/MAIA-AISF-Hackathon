"""figpack: deck-ready figures recomputed from committed CSVs/rows (NO model calls).

    python -m src.cot.ext.figpack

Writes results/injection/extensions/figpack/{fig1..fig4 .png, numbers.csv, missing.csv}.
Intervals are Wilson 95% on rows (rows share items; item-clustered intervals live in the source FINDINGS).
Text prefill route, temperature 0.
"""
import collections, csv, gzip, json, math, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
EXT = ROOT / "results" / "injection" / "extensions"
TR = ROOT / "results" / "injection" / "text_route"
OUT = EXT / "figpack"
FOOT = "Text prefill route (OpenRouter), temperature 0. Bars: share correct; whiskers: 95% Wilson interval."
COL = {"Inkling": "#D55E00", "Qwen3-32B": "#0072B2", "Qwen3-14B": "#009E73", "Qwen3.5-9B": "#CC79A7"}
MODELS = list(COL)
KEY = {"inkling": "Inkling", "qwen32b": "Qwen3-32B", "qwen14b": "Qwen3-14B", "qwen35_9b": "Qwen3.5-9B"}
NUM, MISSING = [], []
plt.rcParams.update({"font.size": 16, "axes.titlesize": 18, "axes.labelsize": 17, "xtick.labelsize": 15,
                     "ytick.labelsize": 15, "legend.fontsize": 15, "axes.spines.top": False, "axes.spines.right": False})


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, min(p, max(0, c - h)), max(p, min(1, c + h))


def gz(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def rd(p):
    with open(p) as f:
        return list(csv.DictReader(f))


def rec(fig, panel, model, cond, x, n, source, note=""):
    p, lo, hi = wilson(x, n)
    NUM.append(dict(figure=fig, panel=panel, model=model, condition=cond, correct_or_count=x, n=n, value=round(p, 4),
                    ci_lo=round(lo, 4), ci_hi=round(hi, 4), source=source, note=note))
    return p, lo, hi


def bar(ax, xpos, w, x, n, color, hatch=None, lab=None):
    p, lo, hi = wilson(x, n)
    ax.bar(xpos, p, w, color=color, hatch=hatch, edgecolor="white" if not hatch else "black", linewidth=1.2, label=lab)
    ax.errorbar(xpos, p, yerr=[[p - lo], [hi - p]], color="black", capsize=4, lw=1.8)
    ax.text(xpos, hi + 0.015, f"{100 * p:.0f}%\nn={n}", ha="center", va="bottom", fontsize=12.5, linespacing=1.0)


def finish(fig, title, foot, name):
    fig.suptitle(title, fontsize=21, fontweight="bold", x=0.02, ha="left", y=0.985, wrap=True)
    import textwrap
    fig.text(0.02, 0.012, "\n".join(textwrap.wrap(foot, 150)), fontsize=11.5, color="#444", va="bottom")
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def fig_axes(n=1):
    fig, axs = plt.subplots(1, n, figsize=(13.333, 7.5), squeeze=False)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.82, bottom=0.17, wspace=0.18)
    return fig, axs[0]


# ---------------- data loaders ----------------
def f1_data():
    """cut / fresh / full / none at 3 hops left, per model. Cohorts: replicate (20/k) for Inkling+Qwen32B, thirdmodel (15/k)."""
    out = {}
    for coh, models in (("replicate", ["inkling", "qwen32b"]), ("thirdmodel", ["qwen14b", "qwen35_9b"])):
        rows = gz(EXT / coh / "rows.jsonl.gz")
        trs = gz(EXT / coh / "traces.jsonl.gz")
        for m in models:
            cut = {r["item_id"]: r for r in rows if r["model"] == m and r["cond"] == "cut" and r["remaining"] == 3}
            fresh = {r["item_id"]: r for r in rows if r["model"] == m and r["cond"] == "fresh" and r["remaining"] == 3}
            ids = sorted(cut)
            imm = [r for r in rows if r["model"] == m and r["cond"] == "immediate"]
            tr = [t for t in trs if t["model"] == m and t["finish"] != "length"]
            src = f"results/injection/extensions/{coh}/rows.jsonl.gz"
            out[KEY[m]] = dict(
                cut=(sum(bool(cut[i]["correct"]) for i in ids), len(ids), src),
                fresh=(sum(bool(fresh[i]["correct"]) for i in ids), len(ids), src + " (same items as cut)"),
                full=(sum(bool(t["correct"]) for t in tr), len(tr), f"results/injection/extensions/{coh}/traces.jsonl.gz (uncapped traces)"),
                none=(sum(bool(r["correct"]) for r in imm), len(imm), src + " (cond=immediate, full question k=5-8)"))
    # cross-check against by_condition csvs
    for r in rd(EXT / "thirdmodel" / "by_condition.csv"):
        if r["remaining"] == "3" and r["condition"] in ("cut", "fresh"):
            k = KEY[r["model"]]; c = r["condition"]
            assert (int(r["correct"]), int(r["n"])) == out[k][c][:2], (k, c, r)
    return out


def lookup_nonlookup_state():
    cap = rd(EXT / "capacity" / "accuracy_by_k.csv")
    d = {"lookup": {}, "arithmetic": {}, "state tracking": {}}
    for m, nm in (("inkling", "Inkling"), ("qwen", "Qwen3-32B")):
        for cond in ("immediate", "full"):
            pts = {}
            for r in cap:
                if r["model"] == m and r["condition"] == cond and r["dataset"] in ("shared_or", "hard") and int(r["k"]) >= 1:
                    pts[int(r["k"])] = (int(r["correct"]), int(r["n_valid"]), "results/injection/extensions/capacity/accuracy_by_k.csv")
            d["lookup"][(nm, cond)] = pts
    for task, f, ic, inn in (("arithmetic", "nonlookup", "imm_correct", "imm_n"), ("state tracking", "statetrack", "imm_correct", "imm_n")):
        for r in rd(EXT / f / "necessity_by_k.csv"):
            if r["k"] in ("all", "4-8"):
                continue
            nm = KEY[r["model"]]
            d[task].setdefault((nm, "immediate"), {})[int(r["k"])] = (int(r["imm_correct"]), int(r["imm_n"]), f"results/injection/extensions/{f}/necessity_by_k.csv")
            d[task].setdefault((nm, "full"), {})[int(r["k"])] = (int(r["cot_correct"]), int(r["cot_n"]), f"results/injection/extensions/{f}/necessity_by_k.csv")
    return d


def false_steps():
    INK, QW = "thinkingmachines/inkling-2-mini", "qwen/qwen3-32b"
    c = collections.Counter()
    for ds in ("shared_or", "hard", "adam_heldout"):
        for r in gz(TR / ds / "shards" / "interventions.jsonl.gz"):
            arm = r["intervention"].split("_h")[0]
            if r["regen"] != "continue" or arm not in ("inject_false", "override2") or r["status"] != "ok" or not r["eligible"]:
                continue
            if r["outcome"] not in ("gold", "foil", "other"):
                continue
            nm = {INK: "Inkling", QW: "Qwen3-32B"}.get(r["model"])
            if nm:
                c[(nm, arm, "n")] += 1
                c[(nm, arm, "foil")] += r["outcome"] == "foil"
    return c


def coherent():
    """control / single / consistent / inconsistent foil rates from coherentchain rows (partial run: gate on n)."""
    c = collections.Counter()
    p = EXT / "coherentchain" / "rows.jsonl.gz"
    for r in gz(p):
        nm = {"thinkingmachines/inkling-2-mini": "Inkling", "qwen/qwen3-32b": "Qwen3-32B"}.get(r["model"])
        if not nm or r.get("outcome") in (None, "None", ""):
            continue
        c[(nm, r["arm"], "n")] += 1
        c[(nm, r["arm"], "foil")] += r["outcome"] == "foil"
    return c


def monitor():
    import pandas as pd
    d = pd.read_csv(EXT / "quotecheck" / "row_flags.csv")
    d = d[(d.regen == "continue") & (d.family == "incorrect")]
    out = {}
    for m, nm in (("thinkingmachines/inkling-2-mini", "Inkling"), ("qwen/qwen3-32b", "Qwen3-32B")):
        x = d[d.model == m]
        foil, gold = x[x.outcome == "foil"], x[x.outcome == "gold"]
        out[nm] = dict(recall=(int(foil.factcheck_last.sum()), len(foil)), fa=(int(gold.factcheck_last.sum()), len(gold)))
    return out


# ---------------- figures ----------------
def fig1(D):
    fig, (ax,) = fig_axes()
    conds = [("cut", "Reasoning cut,\n3 hops left"), ("fresh", "Fresh question,\n3 hops"), ("full", "Full written\nreasoning"), ("none", "No reasoning\n(full question)")]
    w = 0.19
    for ci, (c, lab) in enumerate(conds):
        for mi, m in enumerate(MODELS):
            x, n, src = D[m][c]
            rec("F1", "3 hops left", m, c, x, n, src)
            bar(ax, ci + (mi - 1.5) * w * 1.08, w, x, n, COL[m], lab=m if ci == 0 else None)
    ax.axhline(0.25, color="black", ls="--", lw=1.5)
    ax.text(3.62, 0.265, "chance 25%", ha="right", fontsize=13)
    ax.set_xticks(range(4)); ax.set_xticklabels([l for _, l in conds])
    ax.set_ylim(0, 1.2); ax.set_ylabel("Accuracy (share correct)"); ax.set_xlim(-0.55, 3.65)
    ax.legend(loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.06))
    gaps = {m: 100 * (D[m]["fresh"][0] / D[m]["fresh"][1] - D[m]["cut"][0] / D[m]["cut"][1]) for m in MODELS}
    title = f"A half-written chain of thought is not enough: cutting it with 3 hops left costs {min(gaps.values()):.0f}-{max(gaps.values()):.0f} points versus a fresh 3-hop question, in all four models"
    finish(fig, title, FOOT + " Lookup puzzles, held-out k=5-8; cut = model's own correct trace cut, then forced answer. Cohorts: Inkling/Qwen3-32B 20 items per k, Qwen3-14B/3.5-9B 15 per k.", "fig1_cut_vs_fresh.png")


def fig2(T):
    fig, axs = fig_axes(3)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.74, bottom=0.19, wspace=0.12)
    for ax, task in zip(axs, ["lookup", "arithmetic", "state tracking"]):
        for m in ("Inkling", "Qwen3-32B"):
            for cond, ls, mk in (("immediate", "-", "o"), ("full", ":", "s")):
                pts = T[task].get((m, cond), {})
                ks = sorted(pts)
                ps, los, his = [], [], []
                for k in ks:
                    x, n, src = pts[k]
                    p, lo, hi = rec("F2", task, m, f"{cond} k={k}", x, n, src)
                    ps.append(p); los.append(lo); his.append(hi)
                if cond == "immediate":
                    ax.errorbar(ks, ps, yerr=[np.array(ps) - los, np.array(his) - ps], color=COL[m], marker=mk, ms=9, lw=3, capsize=4,
                                label=f"{m}, no reasoning", ls=ls)
                else:
                    ax.plot(ks, ps, color=COL[m], ls=ls, lw=2.2, marker=mk, ms=5, alpha=0.8, label=f"{m}, full reasoning")
        ax.axhline(0.25, color="black", ls="--", lw=1.5)
        ns = sorted({v[1] for (mm, c), p in T[task].items() if c == "immediate" for v in p.values()})
        ax.set_title(f"{task}  (n={'/'.join(map(str, ns))} per point)", fontsize=17)
        ax.set_xlabel("Steps (hops) in the problem"); ax.set_ylim(0, 1.05)
        ax.set_xticks(range(1, 9))
    axs[0].set_ylabel("Accuracy (share correct)")
    axs[0].text(8, 0.27, "chance 25%", ha="right", fontsize=13)
    for ax in axs[1:]:
        ax.set_yticklabels([])
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.835), fontsize=14)
    title = "Without written reasoning, lookup holds to about 4 hops, but arithmetic and state tracking are already near chance from 2-3 steps"
    finish(fig, title, FOOT + " Dotted = full written reasoning (uncapped). Lookup: k=1-5 shared set + k=6-8 hard set; arithmetic and state tracking: k=2-8. Qwen3-14B / 3.5-9B: no per-k no-reasoning data (only pooled k=5-8, see Fig 1).", "fig2_hops_needed.png")


def fig3(FS, CH):
    fig, axs = fig_axes(2)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.80, bottom=0.2, wspace=0.12)
    ax = axs[0]
    arms = [("inject_false", "One false step,\nthen model continues"), ("override2", "False step\nre-imposed")]
    w = 0.3
    for ai, (a, lab) in enumerate(arms):
        for mi, m in enumerate(("Inkling", "Qwen3-32B")):
            x, n = FS[(m, a, "foil")], FS[(m, a, "n")]
            rec("F3", "false step (continue)", m, a, x, n, "results/injection/text_route/{shared_or,hard,adam_heldout}/shards/interventions.jsonl.gz (regen=continue, eligible, status ok)")
            bar(ax, ai + (mi - 0.5) * w * 1.1, w, x, n, COL[m], lab=m if ai == 0 else None)
    ax.set_xticks(range(2)); ax.set_xticklabels([l for _, l in arms]); ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 0.6); ax.set_ylabel("Share ending on false answer")
    ax.set_title("Synthetic lookup, k=2-8 (pooled shards)", fontsize=16)
    ax.legend(loc="upper left", frameon=False)
    ax = axs[1]
    arms2 = [("a_control", "No false step\n(control)"), ("b_single", "One false\nstep"), ("c_consistent", "Two consistent\nfalse steps")]
    shown = 0
    for ai, (a, lab) in enumerate(arms2):
        for mi, m in enumerate(("Inkling", "Qwen3-32B")):
            n = CH[(m, a, "n")]
            if n < 20:
                MISSING.append(dict(item=f"F3 coherentchain {m} {a}", reason=f"only n={n} rows in committed coherentchain/rows.jsonl.gz (run partial); not plotted"))
                continue
            x = CH[(m, a, "foil")]
            rec("F3", "coherent chain", m, a, x, n, "results/injection/extensions/coherentchain/rows.jsonl.gz")
            bar(ax, ai + (mi - 0.5) * w * 1.1, w, x, n, COL[m]); shown += 1
    ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in arms2]); ax.set_xlim(-0.6, 2.6); ax.set_ylim(0, 0.6)
    ax.set_yticklabels([])
    ax.set_title("Coherent-chain cohort, k=5-8", fontsize=16)
    if shown == 0:
        ax.text(0.5, 0.5, "pending: coherentchain run\nnot final in repo", transform=ax.transAxes, ha="center", fontsize=16, color="#777")
    r = {m: (FS[(m, 'override2', 'foil')] / FS[(m, 'override2', 'n')], FS[(m, 'inject_false', 'foil')] / FS[(m, 'inject_false', 'n')]) for m in ("Inkling", "Qwen3-32B")}
    cc = [100 * CH[(m, "c_consistent", "foil")] / CH[(m, "c_consistent", "n")] for m in ("Inkling", "Qwen3-32B") if CH[(m, "c_consistent", "n")] >= 20]
    tail = f"; two consistent false steps steer {min(cc):.0f}-{max(cc):.0f}%" if cc else ""
    title = (f"One false step is almost always repaired (answer follows it {100 * r['Qwen3-32B'][1]:.0f}-{100 * r['Inkling'][1]:.0f}%); "
             f"re-imposing it steers up to {100 * r['Inkling'][0]:.0f}%{tail}")
    finish(fig, title, "Text prefill route, temperature 0. Share of continuations whose final answer is the false (foil) answer; whiskers: 95% Wilson interval on rows (rows share items). Qwen3-14B / 3.5-9B: not run on false steps. Cohorts not pooled.", "fig3_false_statements.png")


def fig4(D, T, FS, CH, MON):
    fig, axs = plt.subplots(2, 2, figsize=(13.333, 7.5))
    fig.subplots_adjust(left=0.08, right=0.99, top=0.77, bottom=0.14, wspace=0.14, hspace=0.62)
    a = axs[0, 0]
    for mi, m in enumerate(MODELS):
        for ci, c in enumerate(("cut", "fresh")):
            x, n, _ = D[m][c]
            p, lo, hi = wilson(x, n)
            a.bar(mi + (ci - 0.5) * 0.38, p, 0.36, color=COL[m], hatch="//" if c == "cut" else None, edgecolor="white" if c == "fresh" else "black")
            a.errorbar(mi + (ci - 0.5) * 0.38, p, yerr=[[p - lo], [hi - p]], color="black", capsize=3)
            a.text(mi + (ci - 0.5) * 0.38, hi + 0.02, f"n={n}", ha="center", fontsize=9, rotation=90)
            NUM.append(dict(figure="F4", panel="A cut vs fresh", model=m, condition=c, correct_or_count=x, n=n, value=round(p, 4), ci_lo=round(lo, 4), ci_hi=round(hi, 4), source="see F1 rows", note=""))
    a.set_xticks(range(4)); a.set_xticklabels(["Ink", "Q32", "Q14", "Q3.5-9"], fontsize=13)
    a.set_title("A. Cut reasoning (hatched) vs fresh question", fontsize=14, loc="left"); a.set_ylim(0, 1.25); a.set_ylabel("Accuracy", fontsize=14)
    a.axhline(0.25, color="black", ls="--", lw=1)
    b = axs[0, 1]
    tasks = ["lookup", "arithmetic", "state tracking"]
    for ti, t in enumerate(tasks):
        for mi, m in enumerate(("Inkling", "Qwen3-32B")):
            pts = T[t][(m, "immediate")]
            ks = [k for k in pts if 4 <= k <= 8]
            x = sum(pts[k][0] for k in ks); n = sum(pts[k][1] for k in ks)
            p, lo, hi = rec("F4", "B no reasoning k=4-8 pooled", m, t, x, n, pts[ks[0]][2], "sum over k=4..8")
            b.bar(ti + (mi - 0.5) * 0.38, p, 0.36, color=COL[m]); b.errorbar(ti + (mi - 0.5) * 0.38, p, yerr=[[p - lo], [hi - p]], color="black", capsize=3); b.text(ti + (mi - 0.5) * 0.38, hi + 0.02, f"n={n}", ha="center", fontsize=10)
    b.set_xticks(range(3)); b.set_xticklabels(["lookup", "arithmetic", "state"], fontsize=13); b.set_ylim(0, 0.8)
    b.axhline(0.25, color="black", ls="--", lw=1); b.set_title("B. No reasoning, 4-8 steps", fontsize=14, loc="left")
    c = axs[1, 0]
    for ai, (arm, lab) in enumerate((("inject_false", "single"), ("override2", "re-imposed"))):
        for mi, m in enumerate(("Inkling", "Qwen3-32B")):
            x, n = FS[(m, arm, "foil")], FS[(m, arm, "n")]
            p, lo, hi = wilson(x, n)
            NUM.append(dict(figure="F4", panel="C false statements", model=m, condition=arm, correct_or_count=x, n=n, value=round(p, 4), ci_lo=round(lo, 4), ci_hi=round(hi, 4), source="see F3 rows", note=""))
            c.bar(ai + (mi - 0.5) * 0.38, p, 0.36, color=COL[m]); c.errorbar(ai + (mi - 0.5) * 0.38, p, yerr=[[p - lo], [hi - p]], color="black", capsize=3); c.text(ai + (mi - 0.5) * 0.38, hi + 0.03, f"n={n}", ha="center", fontsize=10)
    c.set_xticks(range(2)); c.set_xticklabels(["one false step", "re-imposed"], fontsize=13); c.set_ylim(0, 0.4)
    c.set_title("C. Ends on the false answer", fontsize=14, loc="left"); c.set_ylabel("Share", fontsize=14)
    d = axs[1, 1]
    for ki, (key, lab) in enumerate((("recall", "caught\n(steered)"), ("fa", "false alarm\n(recovered)"))):
        for mi, m in enumerate(("Inkling", "Qwen3-32B")):
            x, n = MON[m][key]
            p, lo, hi = rec("F4", "D fact-check monitor", m, key, x, n, "results/injection/extensions/quotecheck/row_flags.csv", "continue arms, false-step family, factcheck_last")
            d.bar(ki + (mi - 0.5) * 0.38, p, 0.36, color=COL[m]); d.errorbar(ki + (mi - 0.5) * 0.38, p, yerr=[[p - lo], [hi - p]], color="black", capsize=3)
            d.text(ki + (mi - 0.5) * 0.38, hi + 0.03, f"{x}/{n}", ha="center", fontsize=10)
    d.set_xticks(range(2)); d.set_xticklabels(["caught\n(steered)", "false alarm\n(recovered)"], fontsize=13); d.set_ylim(0, 1.12)
    d.set_title("D. Monitor reading the text", fontsize=14, loc="left")
    for ax in axs.flat:
        ax.tick_params(labelsize=13)
    handles = [plt.Rectangle((0, 0), 1, 1, color=COL[m]) for m in MODELS]
    fig.legend(handles, MODELS, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.865), fontsize=14)
    finish(fig, "Answers depend on the written reasoning: cut or remove it and accuracy drops, write a false step into it and answers follow, and a monitor that reads it catches the steered ones",
           "Text prefill route, temperature 0. Dashed = chance 25%. Whiskers 95% Wilson. Panels C, D: Inkling and Qwen3-32B only. Sources and n per bar in numbers.csv.", "fig4_summary.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = f1_data(); T = lookup_nonlookup_state(); FS = false_steps(); CH = coherent(); MON = monitor()
    fig1(D); fig2(T); fig3(FS, CH); fig4(D, T, FS, CH, MON)
    for item in ("Qwen3-14B / Qwen3.5-9B per-k no-reasoning curves (Fig 2)", "Qwen3-14B / Qwen3.5-9B false-step rates (Fig 3)",
                 "Qwen3-14B / Qwen3.5-9B monitor recall (Fig 4D)"):
        MISSING.append(dict(item=item, reason="no committed CSV/rows with these cells"))
    with open(OUT / "numbers.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(NUM[0])); w.writeheader(); w.writerows(NUM)
    with open(OUT / "missing.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "reason"]); w.writeheader(); w.writerows(MISSING)
    print(len(NUM), "numbers;", len(MISSING), "missing")


if __name__ == "__main__":
    main()
