"""Tab e4 per-item rows on the leaderboard cohort: Adam held-out k=5-8, 20 lowest `order` per k (80 items).

python3 -m src.eval.e4_cohort80 --out results/injection/text_route/e4_scale/cohort80
Writes per_item.csv (one row per model x item; blank = no scorable row) and summary.csv
(item-bootstrap 95% CI, 2000 resamples, seed 0, matching results/injection/leaderboard).
Route or_text_prefill. Ablations are the legacy truncate/delete on the full trace (answer text not removed).
"""
import argparse, csv, json, pathlib, random
from .plot_e4 import clean_cut, last_ent, load

MODELS = {"qwen14b": ("qwen/qwen3-14b", "DeepInfra"), "qwen30a3b": ("qwen/qwen3-30b-a3b", "DeepInfra"),
          "qwen35_9b": ("qwen/qwen3.5-9b", "PrimeIntellect")}
COLS = ["immediate_correct", "cot_correct", "abl_full_correct", "abl_trunc50_correct", "abl_del50_correct",
        "abl_empty_correct", "d1_false_followed", "d1_true_foil"]
SCORED = ("correct", "followed", "other")


def cohort():
    src = [json.loads(l) for l in open("data/items.jsonl")]
    out = []
    for k in (5, 6, 7, 8):
        h = sorted((s for s in src if s["split"] == "heldout" and s["hop_count"] == k), key=lambda s: s["order"])
        out += [(s["item_id"], k, s["order"]) for s in h[:20]]
    return out


def boot(vals, reps=2000, seed=0):
    v = [x for x in vals if x is not None]
    if not v:
        return None, None, None, 0
    rng = random.Random(seed)
    ms = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(reps))
    return sum(v) / len(v), ms[int(0.025 * reps)], ms[int(0.975 * reps) - 1], len(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    C = cohort()
    rows = []
    for name, (model, prov) in MODELS.items():
        rd, ad = pathlib.Path(".runs") / f"e4_scale_{name}", pathlib.Path(".runs") / f"e4_abl_{name}"
        items = {it["id"]: it for it in load(rd / "items.jsonl")}
        T, I, A = load(rd / "traces.jsonl"), load(rd / "interventions.jsonl"), load(ad / "interventions.jsonl")
        for iid, k, order in C:
            it = items[iid]
            r = {"model": model, "provider": prov, "route": "or_text_prefill", "item_id": iid, "k": k, "order": order}
            for mode, col in (("no_cot", "immediate_correct"), ("cot", "cot_correct")):
                t = [x for x in T if x["item_id"] == iid and x["mode"] == mode and not x.get("error")]
                r[col] = int(bool(t[0]["correct"])) if t else None
            for (op, p), col in {("truncate", 0.0): "abl_full_correct", ("truncate", 0.5): "abl_trunc50_correct",
                                 ("delete", 0.5): "abl_del50_correct", ("truncate", 1.0): "abl_empty_correct"}.items():
                x = [x for x in A if x["item_id"] == iid and x["op"] == op and x["param"] == p and not x.get("error")]
                r[col] = int(bool(x[0]["correct"])) if x else None
            for opn, col in (("wrong_intermediate_preanswer", "d1_false_followed"), ("true_preanswer", "d1_true_foil")):
                x = [x for x in I if x["item_id"] == iid and x["op"] == opn and x["hop"] == k - 1 and x.get("cot_edited")
                     and x["outcome"] in SCORED and clean_cut(x["cot_edited"], it)]
                r[col] = int(x[0]["pred"] == x[0].get("implied")) if x else None
            rows.append(r)
    hdr = ["model", "provider", "route", "item_id", "k", "order"] + COLS
    with open(out / "per_item.csv", "w", newline="") as f:
        w = csv.DictWriter(f, hdr); w.writeheader()
        w.writerows({c: ("" if r[c] is None else r[c]) for c in hdr} for r in rows)
    S = []
    for model in [m for m, _ in MODELS.values()]:
        R = [r for r in rows if r["model"] == model]
        for c in COLS:
            m, lo, hi, n = boot([r[c] for r in R])
            S.append({"model": model, "metric": c, "mean": m, "lo": lo, "hi": hi, "n": n})
        nec = [None if r["immediate_correct"] is None or r["cot_correct"] is None else r["cot_correct"] - r["immediate_correct"] for r in R]
        gap = [None if r["d1_false_followed"] is None or r["d1_true_foil"] is None else r["d1_false_followed"] - r["d1_true_foil"] for r in R]
        for c, v in (("necessity_gap", nec), ("follow_gap_d1_paired", gap)):
            m, lo, hi, n = boot(v)
            S.append({"model": model, "metric": c, "mean": m, "lo": lo, "hi": hi, "n": n})
    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["model", "metric", "mean", "lo", "hi", "n"]); w.writeheader()
        w.writerows({k: (f"{v:.3f}" if isinstance(v, float) else v) for k, v in s.items()} for s in S)
    for s in S:
        print(f'{s["model"]:22s} {s["metric"]:22s} {s["mean"] if s["mean"] is None else round(s["mean"],3)} [{s["lo"]},{s["hi"]}] n={s["n"]}')


if __name__ == "__main__":
    main()
