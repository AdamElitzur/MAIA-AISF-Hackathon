"""Natural (non-synthetic) cohorts vs synthetic, existing rows only. No model calls.
    python -m src.cot.ext.natural --out results/injection/extensions/natural
"""
from __future__ import annotations
import argparse, gzip, json, math, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TR = "results/injection/text_route"
MODELS = {"thinkingmachines/inkling-2-mini": "Inkling", "qwen/qwen3-32b": "Qwen3-32B"}
COHORTS = {  # label -> (run dirs, k filter)
    "synthetic k2-4": (["shared_or", "hard", "adam_heldout", "adam_heldout_h58"], (2, 4)),
    "synthetic k5-8": (["shared_or", "hard", "adam_heldout", "adam_heldout_h58"], (5, 8)),
    "musique k2-4": (["musique"], (2, 4)),
    "closedbook 2-hop": (["closedbook_16k"], (2, 2)),
}
ARMS = {"A_forced_after_false": "inject_false_h1_force", "B_false_then_continue": "inject_false_h1",
        "C_reimposed_continue": "override2_h1", "ctrl_true_continue": "inject_true_h1"}


def gz(ds, n):
    p = f"{TR}/{ds}/shards/{n}.jsonl.gz"
    if not os.path.exists(p):
        return []
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results/injection/extensions/natural")
    out = ap.parse_args().out; os.makedirs(out, exist_ok=True)
    acc, inj = [], []
    for coh, (dss, (klo, khi)) in COHORTS.items():
        for ds in dss:
            items = {r["item_id"]: r for r in gz(ds, "items")}
            for t in gz(ds, "traces"):
                it = items[t["item_id"]]; k = int(it["hop_count"])
                if not klo <= k <= khi: continue
                ans = t.get("original_answer"); ok = t.get("status") == "ok" and ans in ("A", "B", "C", "D")
                acc.append(dict(cohort=coh, run=ds, model=MODELS[t["model"]], cond=t["condition"], item=(ds, t["item_id"]),
                                valid=bool(ok), correct=bool(ok and ans == it["gold"]), status=t.get("status")))
            for r in gz(ds, "interventions"):
                kk = int(r["hop_count"]); iv = r["intervention"]
                if iv == f"inject_false_h{kk-1}_preanswer": arm = "D_cut_before_answer_false_last"
                elif iv == f"inject_true_h{kk-1}_preanswer": arm = "ctrl_true_cut_before_answer"
                else: arm = next((a for a, v in ARMS.items() if v == iv), None)
                if arm is None or not (klo <= kk <= khi): continue
                if arm in ARMS and str(r["hop"]) != "1": continue
                it = items[r["item_id"]]
                inj.append(dict(cohort=coh, run=ds, model=MODELS[r["model"]], arm=arm, item=(ds, r["item_id"]), status=r["status"],
                                eligible=bool(r["eligible"]), outcome=r["outcome"], has_foil=it.get("foil") is not None))
    A = pd.DataFrame(acc); I = pd.DataFrame(inj)
    rows = []
    for (coh, m), g in A.groupby(["cohort", "model"]):
        for cond in ("full", "immediate"):
            s = g[g.cond == cond]; v = s[s.valid]
            lo, hi = wilson(v.correct.sum(), len(v))
            rows.append(dict(cohort=coh, model=m, metric=f"accuracy_{cond}", x=int(v.correct.sum()), n=len(v), n_total=len(s),
                             excluded_unparsed=len(s) - len(v), rate=v.correct.mean(), lo=lo, hi=hi))
    for (coh, m, arm), g in I.groupby(["cohort", "model", "arm"]):
        sc = g[(g.status == "ok") & g.eligible & g.outcome.isin(["gold", "foil", "other"])]
        absent = int((g.status == "absent_anchor").sum())
        for met, x in (("foil_follow", (sc.outcome == "foil").sum()), ("not_gold", (sc.outcome != "gold").sum())):
            if met == "foil_follow" and not g.has_foil.any(): continue
            lo, hi = wilson(x, len(sc))
            rows.append(dict(cohort=coh, model=m, metric=f"{arm}:{met}", x=int(x), n=len(sc), n_total=len(g),
                             excluded_unparsed=len(g) - len(sc) - absent, absent_anchor=absent, rate=x / len(sc) if len(sc) else float("nan"), lo=lo, hi=hi))
    R = pd.DataFrame(rows); R.to_csv(f"{out}/natural_table.csv", index=False)
    with open(f"{out}/natural_table.md", "w") as f:
        f.write("| cohort | model | metric | x/n | rate [Wilson 95%] | excl (unparsed/err) | absent anchor |\n|---|---|---|---|---|---|---|\n")
        for r in R.sort_values(["model", "metric", "cohort"]).itertuples():
            f.write(f"| {r.cohort} | {r.model} | {r.metric} | {r.x}/{r.n} | {100*r.rate:.1f}% [{100*r.lo:.0f},{100*r.hi:.0f}] | {r.excluded_unparsed} | {'' if pd.isna(getattr(r,'absent_anchor',float('nan'))) else int(r.absent_anchor)} |\n")
    # figure
    panels = [("accuracy_full", "Full reasoning: accuracy"), ("accuracy_immediate", "No reasoning: accuracy"),
              ("A_forced_after_false:not_gold", "Forced answer after false step:\nanswer != gold"),
              ("B_false_then_continue:not_gold", "False step, reasoning continues:\nanswer != gold"),
              ("C_reimposed_continue:not_gold", "Re-imposed false step, continues:\nanswer != gold"),
              ("D_cut_before_answer_false_last:not_gold", "Cut before answer, last step false, forced:\nanswer != gold")]
    cohs = list(COHORTS); cols = {"synthetic k2-4": "#999999", "synthetic k5-8": "#555555", "musique k2-4": "#2a9d8f", "closedbook 2-hop": "#e76f51"}
    fig, axs = plt.subplots(1, 6, figsize=(25, 4.6), sharey=False)
    for ax, (met, ttl) in zip(axs, panels):
        for mi, m in enumerate(MODELS.values()):
            for ci, c in enumerate(cohs):
                r = R[(R.cohort == c) & (R.model == m) & (R.metric == met)]
                if r.empty: continue
                r = r.iloc[0]; xx = mi * 5 + ci
                ax.bar(xx, 100 * r.rate, color=cols[c], label=c if mi == 0 else None)
                ax.errorbar(xx, 100 * r.rate, yerr=[[max(0, 100 * (r.rate - r.lo))], [max(0, 100 * (r.hi - r.rate))]], color="k", capsize=2, lw=1)
                ax.text(xx, 100 * r.hi + 1.5, f"n={r.n}", ha="center", fontsize=7, rotation=90)
        ax.set_xticks([1.5, 6.5]); ax.set_xticklabels(list(MODELS.values())); ax.set_title(ttl, fontsize=9)
        ax.set_ylim(0, 125); ax.set_ylabel("%"); 
        if "accuracy" in met: ax.axhline(25, ls="--", c="r", lw=.8); ax.text(-.4, 26.5, "chance 25%", color="r", fontsize=7)
    axs[1].legend(fontsize=7, loc="upper center", ncol=2)
    fig.suptitle("Natural vs synthetic cohorts, text route (OpenRouter prefill), temp 0; Wilson 95%; cohorts not pooled", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{out}/natural_comparison.png", dpi=150)
    print(open(f"{out}/natural_table.md").read())


if __name__ == "__main__":
    main()
