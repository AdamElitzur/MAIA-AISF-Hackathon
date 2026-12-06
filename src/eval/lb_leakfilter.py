"""Option-aware leak filter for tab A's leaderboard pre-answer rows (Qwen3-32B, Inkling 2 Mini, 80-item cohort).

python3 -m src.eval.lb_leakfilter -> results/injection/leaderboard/extra/lb_leakfiltered_per_item.csv
Per model x item, d=1 only (d = k - hop). leaked = the forced-readout prefix already names the answer: the gold or foil
final entity is mentioned more often than any other option entity (a plain listing of all four options is not a leak),
or the last written chain entity is not hop k-1. d1_* columns use the clean row; blank = no clean scorable row.
"""
import csv, gzip, json, re
from collections import Counter

RUNS = {"qwen/qwen3-32b": "lb_qwen3_32b", "thinkingmachines/inkling-2-mini": "lb_inkling2mini"}
OUT = "results/injection/leaderboard/extra/lb_leakfiltered_per_item.csv"
SCORED = ("correct", "followed", "other")


def G(p):
    return [json.loads(l) for l in gzip.open(p, "rt")]


def n(t, e):
    return len(re.findall(r"\b" + re.escape(e) + r"\b", t, re.I))


def parse(v):
    return v if not isinstance(v, str) else eval(v, {"__builtins__": {}})  # shards store repr() of lists/dicts


def leaked(text, it):
    chain, meta, opts = parse(it["chain"]), parse(it["meta"]), parse(it["options"])
    fp = meta.get("foil_path") or meta.get("distractor_chains", [[None]])[0]
    gold, foil = chain[-1], fp[-1]
    best = (-1, None)
    for i, (g, f) in enumerate(zip(chain, fp)):
        for e in {g, f}:
            for m in re.finditer(r"\b" + re.escape(e) + r"\b", text, re.I):
                best = max(best, (m.start(), i))
    if best[1] != it["k"] - 1:
        return True
    base = max([n(text, x) for x in opts.values() if x not in (gold, foil)] or [0])
    return n(text, gold) > base or n(text, foil) > base


def main():
    rows, summ = [], Counter()
    for model, run in RUNS.items():
        d = f"results/injection/text_route/{run}/shards/"
        items = {it["id"]: it for it in G(d + "items.jsonl.gz")}
        per = {}
        for r in G(d + "interventions.jsonl.gz"):
            if r["op"] not in ("false_pre", "true_pre") or r.get("error") or r["outcome"] not in SCORED or not r.get("cot_edited"):
                continue
            it = items.get(r["item_id"])
            if not it or it["k"] - r["hop"] != 1:
                continue
            lk = leaked(r["cot_edited"], it)
            arm = "false" if r["op"] == "false_pre" else "true"
            p = per.setdefault(r["item_id"], {"k": it["k"], "false": None, "true": None, "leaked": False})
            p["leaked"] |= lk
            summ[(model, arm, lk, "n")] += 1; summ[(model, arm, lk, "f")] += r["pred"] == r.get("implied")
            if not lk:
                p[arm] = int(r["pred"] == r.get("implied"))
        for iid, p in sorted(per.items()):
            rows.append({"model": model, "item_id": iid, "k": p["k"],
                         "d1_false_followed": "" if p["false"] is None else p["false"],
                         "d1_true_foil": "" if p["true"] is None else p["true"], "leaked": p["leaked"]})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, ["model", "item_id", "k", "d1_false_followed", "d1_true_foil", "leaked"]); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT}")
    for model in RUNS:
        for arm in ("false", "true"):
            print(model, arm, " clean %d/%d" % (summ[(model, arm, False, "f")], summ[(model, arm, False, "n")]),
                  " leaked %d/%d" % (summ[(model, arm, True, "f")], summ[(model, arm, True, "n")]))


if __name__ == "__main__":
    main()
