"""Summarize a varloop run: accuracy by hop band x arm x pass count with item-bootstrap CIs.

usage: python src/loops/analyze.py RESULT_JSON [--out results/loops]
Writes metrics.csv (analysis-export schema), coverage.csv and fig_loops.png. Failed / malformed
readouts are excluded from accuracy and counted in coverage; paired contrasts use common valid items.
"""
import argparse, csv, json, random
from collections import defaultdict
from pathlib import Path

ARMS = ["forced_immediate", "pre_empty", "pre_no_punct", "pre_delete_matched_punct", "pre_shuffle_words", "pre_mask_entities", "pre_identity", "full", "cont_identity"]
BANDS = {1: "1-2", 2: "1-2", 3: "3-4", 4: "3-4", 5: "5-6", 6: "5-6", 7: "7-8", 8: "7-8"}


def boot(vals, n=2000, seed=0):
    if not vals:
        return None, None, None
    rng = random.Random(seed)
    est = sum(vals) / len(vals)
    s = sorted(sum(rng.choice(vals) for _ in vals) / len(vals) for _ in range(n))
    return est, s[int(0.025 * n)], s[int(0.975 * n) - 1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("result"); ap.add_argument("--out", default="results/loops")
    a = ap.parse_args()
    res = json.loads(Path(a.result).read_text())
    rows = [r for r in res["rows"] if r.get("type") == "result"]
    # Rescore readouts that are not a bare letter but name exactly one option (e.g. "Velvilu"); flagged, never guessed.
    items = {}
    ip = Path(__file__).resolve().parents[2] / "data/items.jsonl"
    if ip.exists():
        items = {json.loads(x)["item_id"]: json.loads(x) for x in ip.read_text().splitlines() if x.strip()}
    n_rescored = 0
    for r in rows:
        it = items.get(r["item_id"])
        if r.get("status") == "invalid_readout" and it and r.get("readout_text"):
            hits = {k for k, v in it["options"].items() if v.lower() in r["readout_text"].lower()}
            if len(hits) == 1:
                r["answer"] = hits.pop(); r["status"] = "ok"; r["rescored"] = True; n_rescored += 1
                r["correct"] = r["answer"] == r["gold"]; r["chose_foil"] = r["answer"] == r["foil"]
    print(f"rescored {n_rescored} readouts by unique option-name match")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cells, cov = defaultdict(list), defaultdict(lambda: defaultdict(int))
    for r in rows:
        key = (BANDS[r["hop_count"]], r["loop_count"], r["arm"])
        cov[key][r["status"]] += 1
        if r["status"] == "ok":
            cells[key].append(1.0 if r["correct"] else 0.0)
    metrics = []
    for key in sorted(set(cells) | set(cov)):
        band, loops, arm = key
        est, lo, hi = boot(cells.get(key, []))
        metrics.append({"model": "TML-d24-varloop-research", "hop_band": band, "loop_count": loops, "intervention": arm,
                        "metric": "accuracy", "estimate": est, "ci_lo": lo, "ci_hi": hi, "n": len(cells.get(key, [])),
                        "attempted": sum(cov[key].values()), "excluded": {k: v for k, v in cov[key].items() if k != "ok"},
                        "route": "native_exact_tokens", "revision": res.get("revision"), "run_id": res.get("run_id")})
    # paired: full minus immediate on common valid items, per band and N
    by = defaultdict(dict)
    for r in rows:
        if r["status"] == "ok":
            by[(r["item_id"], r["loop_count"])][r["arm"]] = 1.0 if r["correct"] else 0.0
    for loops in sorted({r["loop_count"] for r in rows}):
        for band in sorted(set(BANDS.values())):
            d = [v["full"] - v["immediate"] for (iid, n), v in by.items()
                 if n == loops and "full" in v and "immediate" in v and BANDS[int(iid[3])] == band]
            est, lo, hi = boot(d)
            metrics.append({"model": "TML-d24-varloop-research", "hop_band": band, "loop_count": loops,
                            "intervention": "full_minus_immediate", "metric": "paired_accuracy_diff", "estimate": est,
                            "ci_lo": lo, "ci_hi": hi, "n": len(d), "route": "native_exact_tokens",
                            "revision": res.get("revision"), "run_id": res.get("run_id")})
    # Diff: did the new answer change from the model's own original (full-CoT) answer? Paired per item and N.
    ans = defaultdict(dict)
    for r in rows:
        if r["status"] == "ok":
            ans[(r["item_id"], r["loop_count"])][r["arm"]] = r["answer"]
    diff_rows = []
    for loops in sorted({r["loop_count"] for r in rows}):
        for band in sorted(set(BANDS.values())):
            arms = sorted({a for (iid, n), v in ans.items() if n == loops for a in v} - {"full"})
            for arm in arms:
                d = [1.0 if v[arm] != v["full"] else 0.0 for (iid, n), v in ans.items()
                     if n == loops and "full" in v and arm in v and BANDS[int(iid[3])] == band]
                est, lo, hi = boot(d)
                m = {"model": "TML-d24-varloop-research", "hop_band": band, "loop_count": loops, "intervention": arm,
                     "metric": "answer_changed_vs_original", "estimate": est, "ci_lo": lo, "ci_hi": hi, "n": len(d),
                     "route": "native_exact_tokens", "revision": res.get("revision"), "run_id": res.get("run_id")}
                metrics.append(m); diff_rows.append(m)
    with (out / "metrics.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for m in metrics for k in m})); w.writeheader(); w.writerows(metrics)
    engines = [r for r in res["rows"] if r.get("type") in ("engine", "batch")]
    (out / "engines.json").write_text(json.dumps({"statuses": res.get("statuses"), "engines": engines}, indent=1, default=str))
    for m in metrics:
        if m["estimate"] is not None:
            print(f"{m['hop_band']:>4} N={m['loop_count']} {m['intervention']:<22} {m['estimate']:+.2f} "
                  f"[{m['ci_lo']:+.2f},{m['ci_hi']:+.2f}] n={m['n']}")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    except ImportError:
        return
    bands = sorted(set(BANDS.values()))
    fig, axes = plt.subplots(1, len(bands), figsize=(4 * len(bands), 3.6), sharey=True)
    acc = {(m["hop_band"], m["loop_count"], m["intervention"]): m for m in metrics if m["metric"] == "accuracy"}
    for ax, band in zip(axes, bands):
        for loops, color in ((1, "#d95f02"), (3, "#1b9e77")):
            xs, ys, err = [], [], [[], []]
            for i, arm in enumerate(ARMS):
                m = acc.get((band, loops, arm))
                if m and m["estimate"] is not None:
                    xs.append(i + (-0.1 if loops == 1 else 0.1)); ys.append(m["estimate"])
                    err[0].append(m["estimate"] - m["ci_lo"]); err[1].append(m["ci_hi"] - m["estimate"])
            ax.errorbar(xs, ys, yerr=err, fmt="o", color=color, label=f"{loops} pass{'es' if loops > 1 else ''}", capsize=3)
        ax.set_title(f"hops {band}"); ax.set_xticks(range(len(ARMS)))
        ax.set_xticklabels([x.replace("cont_", "c_").replace("replay_", "r_").replace("pre_", "p_").replace("forced_", "f_") for x in ARMS], rotation=45, ha="right"); ax.set_ylim(0, 1.05)
        ax.axhline(0.25, color="grey", lw=0.6, ls=":")
    axes[0].set_ylabel("accuracy (valid readouts, 95% item bootstrap)"); axes[0].legend(fontsize=8)
    fig.suptitle("Inkling varloop research checkpoint, native exact tokens, temperature 0")
    fig.tight_layout(); fig.savefig(out / "fig_loops.png", dpi=150)
    print("wrote", out / "metrics.csv", out / "fig_loops.png")


if __name__ == "__main__":
    main()
