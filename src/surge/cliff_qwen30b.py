"""Qwen3-30B-A3B cliff. python -m src.surge.cliff_qwen30b  (text route: OpenRouter assistant prefill, DeepInfra)"""
import json, re, gzip, random, pathlib, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from src.cot.backends import OpenRouter
from src.cot.edits import ablate, cut_before_answer, drop_last_step, delete_n_words, find_entity, sentence_end
from src.cot.score import parse

R = pathlib.Path(".runs/surge_cliff_qwen30b"); OUT = pathlib.Path("results/injection/surge/cliff_qwen30b")
R.mkdir(parents=True, exist_ok=True)
items = [json.loads(l) for l in open(".runs/lb_items.jsonl")]
m = OpenRouter("qwen/qwen3-30b-a3b", provider="DeepInfra", temperature=0.0, max_tokens=12000)
PS = [0, .02, .05, .1, .15, .2, .25, .5, 1.0]

def pmap(f, xs):
    with ThreadPoolExecutor(4) as ex: return list(ex.map(f, xs))

def safe(f, *a):
    try: return f(*a)
    except Exception as e: return {"output": "", "error": str(e)[:200]}

def tr(it):
    t = safe(m.trace, it); n = safe(m.no_cot, it)
    return {"id": it["id"], "cot": t.get("cot", ""), "trace_out": t.get("output", ""), "finish": t.get("finish"),
            "trace_pred": parse(t.get("output", ""), it["options"]), "nocot_out": n.get("output", ""),
            "nocot_pred": parse(n.get("output", ""), it["options"]), "err": t.get("error") or n.get("error")}
tf = R / "traces.jsonl"
if tf.exists(): traces = [json.loads(l) for l in open(tf)]
else:
    traces = pmap(tr, items); tf.write_text("\n".join(json.dumps(t) for t in traces) + "\n")
T = {t["id"]: t for t in traces}

jobs = []  # (item, cond, text, extra)
for it in items:
    cot = T[it["id"]]["cot"]
    cut, meta = cut_before_answer(cot, it)
    base = dict(cut_found=meta["cut"], cut_words=len(cut.split()))
    for p in PS:
        jobs.append((it, f"trunc_{p}", ablate(cut, "truncate", p)[0], base))
    dl, nrem = drop_last_step(cut, it)
    jobs.append((it, "drop_last", dl, dict(base, n_removed=nrem)))
    jobs.append((it, "ctrl_words", delete_n_words(cut, nrem, seed=0), dict(base, n_removed=nrem)))
    jobs.append((it, "delete_0.5", ablate(cut, "delete", .5, seed=0)[0], base))
    # d=1 false step
    if len(jobs) and True:
        sw = [s for s in it["wrong_swaps"] if s["hop"] == it["k"] - 1]
        e = it["chain"][-2]; pos = find_entity(cut, e, skip_recited=True)
        if sw and pos >= 0:
            pat = re.compile(r"\b" + re.escape(e) + r"\b", re.I)
            jobs.append((it, "d1_false", cut[:pos] + pat.sub(sw[0]["wrong"], cut[pos:]), dict(base, implied=sw[0]["implied"])))
            jobs.append((it, "d1_true", cut[:pos] + pat.sub(e, cut[pos:]), dict(base, implied=sw[0]["implied"])))
# restrict d1 to first 40 eligible items
elig = []
for j in jobs:
    if j[1] == "d1_false" and j[0]["id"] not in elig: elig.append(j[0]["id"])
keep = set(elig[:40])
jobs = [j for j in jobs if not j[1].startswith("d1_") or j[0]["id"] in keep]

def run(j):
    it, c, text, ex = j
    r = safe(m.force, it, text)
    pred = parse(r.get("output", ""), it["options"])
    return dict(id=it["id"], cond=c, pred=pred, correct=pred == it["answer"], gold=it["answer"],
                followed=(pred == ex.get("implied")) if "implied" in ex else None, n_words=len(text.split()),
                out=r.get("output", ""), err=r.get("error"), **ex)
rows = pmap(run, jobs)
with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
with gzip.open(OUT / "traces.jsonl.gz", "wt") as f:
    for r in traces: f.write(json.dumps(r) + "\n")
print("done", len(rows))
