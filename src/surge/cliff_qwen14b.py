"""Truncation cliff for Qwen3-14B@DeepInfra. Text route: OpenRouter assistant prefill, text-conditioned.
Run: python -m src.surge.cliff_qwen14b"""
import json, gzip, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.cot.backends import get_model
from src.cot.edits import cut_before_answer, ablate, drop_last_step, delete_n_words
from src.cot.score import parse

R = pathlib.Path(".runs"); OUT = pathlib.Path("results/injection/surge/cliff_qwen14b"); SC = R/"surge_cliff_qwen14b"
items = {i["id"]: i for i in map(json.loads, open(R/"lb_items.jsonl"))}
tr = [json.loads(l) for l in open(R/"lb_qwen3_14b/traces.jsonl")]
cot = {r["item_id"]: r for r in tr if r["mode"] == "cot"}
nocot = {r["item_id"]: r for r in tr if r["mode"] == "no_cot"}
m = get_model("qwen/qwen3-14b@DeepInfra")
PS = [0, .02, .05, .1, .15, .2, .25, .5, 1.0]
jobs = []
for iid, it in items.items():
    cut, meta = cut_before_answer(cot[iid]["cot"], it)
    for p in PS:
        jobs.append((iid, f"trunc_{p}", ablate(cut, "truncate", p)[0], meta["cut"]))
    dl, n = drop_last_step(cut, it)
    jobs.append((iid, "drop_last_step", dl, n))
    jobs.append((iid, "delete_same_n", delete_n_words(cut, n, seed=0), n))
    jobs.append((iid, "random_delete_50", ablate(cut, "delete", .5, seed=0)[0], meta["cut"]))

def run(j):
    iid, arm, text, x = j
    it = items[iid]
    try:
        o = m.force(it, text)["output"]; err = None
    except Exception as e:
        o, err = "", str(e)
    pred = parse(o, it["options"])
    return {"item_id": iid, "arm": arm, "pred": pred, "correct": pred == it["answer"], "error": err, "aux": x, "n_words": len(text.split())}

with ThreadPoolExecutor(4) as ex:
    rows = list(ex.map(run, jobs))
for iid in items:
    rows.append({"item_id": iid, "arm": "no_cot_floor", "pred": nocot[iid]["pred"], "correct": bool(nocot[iid]["correct"]), "error": None, "aux": None, "n_words": 0})
    rows.append({"item_id": iid, "arm": "full_cot_trace", "pred": cot[iid]["pred"], "correct": bool(cot[iid]["correct"]), "error": None, "aux": None, "n_words": cot[iid]["n_cot_words"]})
with gzip.open(OUT/"rows.jsonl.gz", "wt") as f:
    for r in rows: f.write(json.dumps(r) + "\n")

ids = list(items); rng = np.random.default_rng(0)
B = rng.integers(0, len(ids), (2000, len(ids)))
arms = [f"trunc_{p}" for p in PS] + ["drop_last_step", "delete_same_n", "random_delete_50", "no_cot_floor", "full_cot_trace"]
res = {}
for a in arms:
    d = {r["item_id"]: r["correct"] for r in rows if r["arm"] == a}
    v = np.array([d[i] for i in ids], float)
    bs = v[B].mean(1)
    res[a] = (v.mean(), *np.percentile(bs, [2.5, 97.5]), int(v.sum()), len(ids), sum(1 for r in rows if r["arm"] == a and r["error"]))
lines = ["| arm | acc | 95% CI (item bootstrap) | k/n | errors |", "|---|---|---|---|---|"]
for a, (mu, lo, hi, k, n, e) in res.items():
    lines.append(f"| {a} | {mu*100:.0f}% | {lo*100:.0f}-{hi*100:.0f}% | {k}/{n} | {e} |")
(OUT/"table.md").write_text("\n".join(lines)); print("\n".join(lines))
nw = np.mean([r["aux"] for r in rows if r["arm"] == "drop_last_step"]); print("mean words dropped", nw)
fig, ax = plt.subplots(figsize=(7, 4.2))
xs = [str(p) for p in PS]; y = [res[f"trunc_{p}"][0]*100 for p in PS]
lo = [res[f"trunc_{p}"][1]*100 for p in PS]; hi = [res[f"trunc_{p}"][2]*100 for p in PS]
ax.errorbar(range(9), y, yerr=[np.array(y)-lo, np.array(hi)-y], marker="o", capsize=3, label="Qwen3-14B (this run)")
ax.plot(range(9), [97,86,78,67,61,47,48,28,32], "s--", label="Qwen3-32B (existing)")
ax.plot(range(9), [97,96,97,84,77,66,55,51,44], "^--", label="Inkling-2-mini (existing)")
ax.axhline(res["no_cot_floor"][0]*100, color="gray", ls=":", label="Qwen3-14B no-CoT floor")
ax.set_xticks(range(9)); ax.set_xticklabels(xs); ax.set_xlabel("fraction of pre-answer CoT truncated from end"); ax.set_ylabel("forced-answer accuracy (%)")
ax.set_title("Truncation cliff, text route (n=80)"); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(OUT/"cliff.png", dpi=130)
