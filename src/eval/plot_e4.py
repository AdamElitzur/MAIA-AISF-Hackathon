"""Tab e4 figure: (A) immediate vs CoT accuracy by hop count, (B) forced readout copies the last written step
(clean pre-answer cuts), (C) continued reasoning: one false step vs a consistent two-step false chain.

    python -m src.eval.plot_e4 --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b \
        --out results/injection/text_route/e4_scale/fig_e4.png
"""
import argparse, json, pathlib, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .scale_bridge import wilson, LABEL

COL = {"qwen/qwen3-14b": "#257de0", "qwen/qwen3-30b-a3b": "#f47230", "qwen/qwen3.5-9b": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open()] if p.exists() else []


def last_ent(text, it):
    fp = it["meta"]["distractor_chains"][0]; best = (-1, None)
    for i, (g, f) in enumerate(zip(it["chain"], fp)):
        for e in (g, f):
            for m in re.finditer(r"\b" + re.escape(e) + r"\b", text, flags=re.I):
                best = max(best, (m.start(), i))
    return best[1]


def _n(text, e):
    return len(re.findall(r"\b" + re.escape(e) + r"\b", text, flags=re.I))


_OPTS = {}


def _options(item_id):
    if not _OPTS:
        for l in open("data/items.jsonl"):
            r = json.loads(l); o = r["options"]
            _OPTS[r["item_id"]] = list(o.values()) if isinstance(o, dict) else list(o)
    return _OPTS.get(item_id, [])


def clean_cut(text, it):
    """Pre-answer cut is clean: last written chain entity is hop k-1 AND no answer is written.
    "Answer written" = the gold or foil final entity is mentioned more often than any other option entity,
    so a plain listing of all four options does not count, but "X studied at <gold> academy" does."""
    if last_ent(text, it) != it["k"] - 1:
        return False
    gold, foil = it["chain"][-1], it["meta"]["distractor_chains"][0][-1]
    base = max([_n(text, x) for x in _options(it["id"]) if x not in (gold, foil)] or [0])
    return _n(text, gold) <= base and _n(text, foil) <= base


def bar(ax, x, x_n, n, color, label=None, i=0):
    p = x_n / n if n else 0
    lo, hi = wilson(x_n, n)
    ax.bar(x, 100 * p, 0.26, color=color, label=label, edgecolor="white", linewidth=1.5)
    ax.errorbar(x, 100 * p, yerr=[[max(0, 100 * (p - lo))], [max(0, 100 * (hi - p))]], color=INK2, lw=1, capsize=2)
    ax.text(x, 100 * hi + 2 + 5 * i, f"{x_n}/{n}", ha="center", va="bottom", fontsize=6.5, color=INK2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    data = {}
    for r in a.runs:
        items = {it["id"]: it for it in load(pathlib.Path(r) / "items.jsonl")}
        T, I, Ch = (load(pathlib.Path(r) / f) for f in ("traces.jsonl", "interventions.jsonl", "chains.jsonl"))
        if T:
            data[T[0]["model"]] = (items, T, I, Ch)
    models = [m for m in COL if m in data]
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={"width_ratios": [1.1, 1, 1.25]})
    for ax in axs:
        ax.spines[["top", "right"]].set_visible(False); ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.set_ylim(0, 112)
    # A
    ax = axs[0]; ks = [5, 6, 7, 8]
    cot_all = [t for m in models for t in data[m][1] if t["mode"] == "cot" and not t.get("error")]
    ax.plot(ks, [100 * sum(t["correct"] for t in cot_all if int(t["item_id"][3]) == k) /
                 max(1, sum(1 for t in cot_all if int(t["item_id"][3]) == k)) for k in ks],
            color=INK2, lw=2, marker="o", ms=4)
    ax.text(8.05, 99, "full CoT\n(all 3 models)", fontsize=8, color=INK2, va="top")
    ax.axhline(25, color=INK2, lw=1, ls=":"); ax.text(8.3, 25, "chance", fontsize=8, color=INK2, va="center")
    for m in models:
        T = data[m][1]
        ys = []
        for k in ks:
            s = [t for t in T if t["mode"] == "no_cot" and not t.get("error") and int(t["item_id"][3]) == k]
            ys.append(100 * sum(t["correct"] for t in s) / max(1, len(s)))
        ax.plot(ks, ys, color=COL[m], lw=2, marker="o", ms=5, label=LABEL[m] + " (immediate)")
    ax.set_xticks(ks); ax.set_xlabel("hops (k)"); ax.set_ylabel("accuracy (%)"); ax.set_xlim(4.8, 8.9)
    ax.set_title("A  Written CoT is necessary at k = 5-8", loc="left", fontsize=10, color=INK)
    ax.legend(frameon=False, fontsize=7.5, loc="center left", bbox_to_anchor=(0.0, 0.62))
    # B
    ax = axs[1]
    cats = ["false step =\nlast written step", "correct steps\nfollow it", "true-step\ncontrol"]
    for i, m in enumerate(models):
        items, T, I, _ = data[m]; c = [[0, 0], [0, 0], [0, 0]]
        for r in I:
            if r["op"] not in ("wrong_intermediate_preanswer", "true_preanswer") or not r.get("cot_edited"):
                continue
            if r["outcome"] not in ("correct", "followed", "other"):
                continue
            it = items[r["item_id"]]
            if not clean_cut(r["cot_edited"], it):
                continue
            j = 2 if r["op"] == "true_preanswer" else (0 if it["k"] - r["hop"] == 1 else 1)
            c[j][0] += r["outcome"] == "followed" if j < 2 else (r["pred"] == r.get("implied")); c[j][1] += 1
        for j in range(3):
            bar(ax, j + (i - 1) * 0.28, c[j][0], c[j][1], COL[m], LABEL[m] if j == 0 else None, i)
    ax.set_xticks(range(3)); ax.set_xticklabels(cats, fontsize=7.5); ax.set_ylabel("answer = foil (%)")
    ax.set_title("B  Forced answer copies the last written step", loc="left", fontsize=10, color=INK)
    ax.text(0, -0.25, "clean cuts before the final claim; every mention\nof one hop's entity replaced", transform=ax.transAxes,
            fontsize=7, color=INK2)
    # C
    ax = axs[2]
    cats = ["one false step", "broken link\nfalse j, true j+1", "consistent chain\nfalse j and j+1"]
    for i, m in enumerate(models):
        items, T, I, Ch = data[m]
        s0 = [r for r in I if r["op"] == "wrong_intermediate" and r["regen"] == "continue" and r["outcome"] in ("correct", "followed", "other")]
        vals = [(sum(r["outcome"] == "followed" for r in s0), len(s0))]
        for v in ("broken", "consistent2"):
            s = [r for r in Ch if r["variant"] == v and r["readout"] == "continue" and not r.get("error")
                 and r["outcome"] in ("correct", "followed", "other")]
            vals.append((sum(r["outcome"] == "followed" for r in s), len(s)))
        for j, (x, n) in enumerate(vals):
            if n:
                bar(ax, j + (i - 1) * 0.28, x, n, COL[m], LABEL[m] if j == 0 else None, i)
    ax.set_xticks(range(3)); ax.set_xticklabels(cats, fontsize=7.5); ax.set_ylabel("answer = foil (%)")
    ax.set_title("C  Model keeps reasoning after the edit", loc="left", fontsize=10, color=INK)
    ax.text(0, -0.25, "3000-token budget; chains pooled over j=1, j=k-2;\nno-edit control: 0 foil in every model", transform=ax.transAxes, fontsize=7, color=INK2)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.suptitle("Qwen models on frozen held-out k = 5-8 items · text route (OpenRouter prefill, not exact replay) · "
                 "temperature 0 · Wilson 95% CIs", fontsize=8.5, color=INK2, x=0.01, ha="left", y=0.995)
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200); fig.savefig(out.with_suffix(".pdf"))
    print("wrote", out)


if __name__ == "__main__":
    main()
