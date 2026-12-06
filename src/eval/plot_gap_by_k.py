"""d=1 follow gap (false-step follow minus true-step foil, paired per item) vs hop count k, Inkling vs Qwen sizes.

python3 -m src.eval.plot_gap_by_k
Qwen: tab e4 cohort80/per_item.csv (80-item cohort) and the full 200-item run (50/k), item bootstrap 95%, 2000, seed 0.
Inkling-2-mini: results/injection/leaderboard/leaderboard_by_k.csv (tab A leaderboard, same cohort/route, per-k n not published).
"""
import csv, json, pathlib, random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .plot_e4 import clean_cut, last_ent, load

D = pathlib.Path("results/injection/text_route/e4_scale")
QW = {"qwen/qwen3-14b": ("qwen14b", "Qwen3-14B", "#257de0"), "qwen/qwen3-30b-a3b": ("qwen30a3b", "Qwen3-30B-A3B", "#00b894"),
      "qwen/qwen3.5-9b": ("qwen35_9b", "Qwen3.5-9B", "#8e5cd9")}


def boot(v, reps=2000, seed=0):
    if not v:
        return float("nan"), float("nan"), float("nan")
    rng = random.Random(seed)
    ms = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(reps))
    return sum(v) / len(v), ms[int(.025 * reps)], ms[int(.975 * reps) - 1]


def full200(name):
    """paired d=1 gap per item on all 200 items (50/k)."""
    rd = pathlib.Path(".runs") / f"e4_scale_{name}"
    items = {it["id"]: it for it in load(rd / "items.jsonl")}
    g = {}
    for r in load(rd / "interventions.jsonl"):
        it = items[r["item_id"]]
        if r["op"] in ("wrong_intermediate_preanswer", "true_preanswer") and r["hop"] == it["k"] - 1 and r.get("cot_edited") \
                and r["outcome"] in ("correct", "followed", "other") and clean_cut(r["cot_edited"], it):
            g.setdefault(r["item_id"], {})[r["op"]] = int(r["pred"] == r.get("implied"))
    out = {}
    for iid, d in g.items():
        if len(d) == 2:
            out.setdefault(items[iid]["k"], []).append(d["wrong_intermediate_preanswer"] - d["true_preanswer"])
    return out


def main():
    rows = []
    per = list(csv.DictReader(open(D / "cohort80" / "per_item.csv")))
    for model, (name, lab, col) in QW.items():
        F = full200(name)
        for k in (5, 6, 7, 8):
            v = [int(r["d1_false_followed"]) - int(r["d1_true_foil"]) for r in per
                 if r["model"] == model and int(r["k"]) == k and r["d1_false_followed"] != "" and r["d1_true_foil"] != ""]
            m, lo, hi = boot(v)
            rows.append(dict(model=lab, cohort="80", k=k, gap=m, lo=lo, hi=hi, n=len(v)))
            m, lo, hi = boot(F.get(k, []))
            rows.append(dict(model=lab, cohort="200", k=k, gap=m, lo=lo, hi=hi, n=len(F.get(k, []))))
    for r in csv.DictReader(open("results/injection/leaderboard/leaderboard_by_k.csv")):
        if r["model"].startswith("thinkingmachines/inkling"):
            rows.append(dict(model="Inkling-2-mini", cohort="80", k=int(r["k"]), gap=float(r["follow_gap_d1"]),
                             lo=float(r["follow_gap_d1_lo"]), hi=float(r["follow_gap_d1_hi"]), n=""))
    with open(D / "gap_by_k.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["model", "cohort", "k", "gap", "lo", "hi", "n"]); w.writeheader()
        w.writerows({**r, **{c: f"{r[c]:.3f}" for c in ("gap", "lo", "hi")}} for r in rows)
    fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=200)
    series = [(lab, col) for _, lab, col in QW.values()] + [("Inkling-2-mini", "#f47230")]
    for j, (lab, col) in enumerate(series):
        R = sorted((r for r in rows if r["model"] == lab and r["cohort"] == "80" and r["gap"] == r["gap"]), key=lambda r: r["k"])
        xs = [r["k"] + (j - 1.5) * 0.07 for r in R]
        ys = [100 * r["gap"] for r in R]
        ax.plot(xs, ys, "-o", color=col, lw=2, ms=6, mec="white", mew=1.2, label=lab, zorder=3)
        for x, r in zip(xs, R):
            ax.plot([x, x], [100 * r["lo"], 100 * r["hi"]], color=col, lw=1, alpha=.6)
    ax.axhline(0, color="#999", lw=.8)
    ax.set_xticks([5, 6, 7, 8]); ax.set_xlabel("hop count k"); ax.set_xlim(4.7, 8.3)
    ax.set_ylabel("d=1 follow gap (pp)\nfalse-step follow − true-step foil"); ax.set_ylim(-5, 108)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.25)
    ax.legend(frameon=False, fontsize=7.5, loc="lower right", ncol=2)
    nq = ", ".join(f'{lab} ' + "/".join(str(r["n"]) for r in sorted((r for r in rows if r["model"] == lab and r["cohort"] == "80"), key=lambda r: r["k"]))
                   for _, lab, _ in QW.values())
    fig.text(.01, .01, "80-item cohort (Adam held-out, 20 lowest order per k), text route or_text_prefill, forced readout after a clean cut one step before the answer (no answer entity written).\n"
             f"Item bootstrap 95% (2000, seed 0). Qwen: tab e4, n/k = {nq}.\nInkling: tab A leaderboard_by_k.csv (per-k n and clean-cut rule not published there). Qwen3.5-9B k=6: all 20 cuts already wrote the answer, none clean.",
             fontsize=5.6, color="#555")
    fig.tight_layout(rect=(0, .1, 1, 1)); fig.savefig(D / "fig_gap_by_k.png")
    for r in rows:
        print(r["model"], r["cohort"], r["k"], round(r["gap"], 2), r["n"])


if __name__ == "__main__":
    main()
