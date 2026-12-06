"""Distractor-load test (Q1): is the immediate-answer hop threshold a property of the model or of 4 parallel chains?

Builds lookup items with 2, 4, 8 parallel chains (always 4 options), k=3..7, 15 items/cell, seed 0, shuffled
facts. Immediate answers (no_cot) for both models; full CoT on first 5 items per cell. Text route.

    python -m src.cot.ext.distractors gen
    python -m src.cot.ext.distractors run [--threads 8]
    python -m src.cot.ext.distractors analyze
"""
import argparse, concurrent.futures as cf, gzip, json, pathlib, random, threading, time
import numpy as np

from src.cot.synthetic import LEVELS, name

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "results/injection/extensions/distractors"
RUN = ROOT / ".runs/distractors"
KS, LOADS, N = [3, 4, 5, 6, 7], [2, 4, 8], 15
MODELS = {"thinkingmachines/inkling-2-mini@PrimeIntellect": "inkling", "qwen/qwen3-32b@DeepInfra": "qwen"}


def make(k, load, idx, rng):
    used = set()
    chains = [[name(rng, used, LEVELS[l][0]) for l in range(k + 1)] for _ in range(load)]
    facts = [LEVELS[l][1].format(a=c[l - 1], b=c[l]) for c in chains for l in range(1, k + 1)]
    rng.shuffle(facts)
    finals = [c[k] for c in chains[:4]] if load >= 4 else [c[k] for c in chains]
    if load == 2:
        finals += [name(rng, used, LEVELS[k][0]) for _ in range(2)]       # unused entity names, no fact mentions them
    if load == 8:
        finals = [chains[0][k]] + [chains[j][k] for j in rng.sample(range(1, 8), 3)]
    order = list(range(4)); rng.shuffle(order)
    options = {"ABCD"[p]: finals[order[p]] for p in range(4)}
    ans = "ABCD"[order.index(0)]
    d = chains[0][0]
    for l in range(1, k + 1):
        d = LEVELS[l][2].format(d=d)
    q = f"{'Who' if LEVELS[k][0] == 'inventor' else 'What'} is {d}?"
    words = len(" ".join(facts + [q] + [f"{a}. {b}" for a, b in options.items()]).split())
    return {"id": f"dist-L{load}-k{k}-{idx:02d}", "source": "distractors", "k": k, "load": load, "facts": facts,
            "question": q, "options": options, "answer": ans, "aliases": [], "chain": chains[0],
            "n_fact_words": sum(len(f.split()) for f in facts), "prompt_words": words}


def items():
    out = []
    for load in LOADS:
        for k in KS:
            rng = random.Random(f"0|{load}|{k}")
            out += [make(k, load, i, rng) for i in range(N)]
    return out


def gen(a):
    OUT.mkdir(parents=True, exist_ok=True)
    its = items()
    with open(OUT / "items.jsonl", "w") as f:
        for it in its:
            f.write(json.dumps(it) + "\n")
    print(len(its), "items")


def run(a):
    from src.cot import backends, score
    its = [json.loads(l) for l in open(OUT / "items.jsonl")]
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = []
    for it in its:
        for m in MODELS:
            jobs.append((f"{m}|{it['id']}|imm", m, it, "imm"))
            if int(it["id"][-2:]) < 5:
                jobs.append((f"{m}|{it['id']}|full", m, it, "full"))
    jobs = [j for j in jobs if j[0] not in done]
    print(len(jobs), "calls,", len(done), "done", flush=True)
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, fh = threading.Lock(), open(path, "a")

    def one(j):
        key, m, it, mode = j
        row = {"key": key, "model": MODELS[m], "item_id": it["id"], "k": it["k"], "load": it["load"], "mode": mode,
               "gold": it["answer"], "prompt_words": it["prompt_words"]}
        for t in range(4):
            try:
                r = clients[m].no_cot(it) if mode == "imm" else clients[m].trace(it)
                out = r["output"] if mode == "imm" else r["output"] or r["cot"]
                pred = score.parse(r["output"], it["options"])
                if mode == "full" and pred is None:
                    pred = score.parse((r.get("cot") or "") + "\n" + r["output"], it["options"])
                row.update(pred=pred, out=(r["output"] or "")[:80], finish=r.get("finish"), error=None)
                break
            except Exception as e:
                row.update(pred=None, out=None, error=str(e)[:200]); time.sleep(5 * (t + 1))
        row["correct"] = row["pred"] == it["answer"]
        with lock:
            if row["error"] is None:
                fh.write(json.dumps(row) + "\n"); fh.flush()
    with cf.ThreadPoolExecutor(a.threads) as ex:
        list(ex.map(one, jobs))
    print("finished", flush=True)


def wilson(x, n, z=1.96):
    if n == 0: return (float("nan"),) * 3
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def analyze(a):
    import csv, collections
    from src.cot.ext import capacity as cap
    its = {json.loads(l)["id"]: json.loads(l) for l in open(OUT / "items.jsonl")}
    rows = list({r["key"]: r for r in map(json.loads, open(RUN / "rows.jsonl"))}.values())  # dedupe by key
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    th, fn, _ = cap.grids()["M2 probit capacity (c,s)"]
    cells = collections.defaultdict(list)       # (model, load, mode, k) -> list of 0/1 by item
    parse_fail = collections.Counter()
    for r in rows:
        cells[(r["model"], r["load"], r["mode"], r["k"])].append((r["item_id"], int(r["correct"])))
        parse_fail[(r["model"], r["mode"])] += r["pred"] is None
    w = {}
    for it in its.values(): w.setdefault((it["load"], it["k"]), []).append(it["prompt_words"])
    with open(OUT / "by_cell.csv", "w", newline="") as f:
        cw = csv.writer(f); cw.writerow(["model", "load", "mode", "k", "correct", "n", "acc", "wilson_lo", "wilson_hi", "mean_prompt_words"])
        for (m, L, mode, k), v in sorted(cells.items()):
            x, n = sum(c for _, c in v), len(v)
            cw.writerow([m, L, mode, k, x, n] + [round(float(q), 3) for q in wilson(x, n)] + [round(float(np.mean(w[(L, k)])), 1)])
    rng = np.random.default_rng(0)
    ks = np.array(KS, float)
    fits, boots = [], {}
    for m in ["inkling", "qwen"]:
        for L in LOADS:
            vs = [np.array([c for _, c in sorted(cells[(m, L, "imm", k)])]) for k in KS]
            n = np.array([len(v) for v in vs], float); x = np.array([v.sum() for v in vs], float)
            i, _ = cap.fit(ks, x, n, th, fn); c0, s0 = th[i[0]]
            B = 2000
            xb = np.stack([rng.choice(v, size=(B, len(v))).sum(1) for v in vs], 1)
            ib, _ = cap.fit(ks, xb, n, th, fn)
            c = th[ib][:, 0]; boots[(m, L)] = c
            lo, hi = np.percentile(c, [2.5, 97.5])
            fits.append(dict(model=m, load=L, n=int(n.sum()), acc_by_k=" ".join(f"{int(a)}/{int(b)}" for a, b in zip(x, n)),
                             k50=round(float(c0), 2), k50_lo=round(float(lo), 2), k50_hi=round(float(hi), 2), slope=round(float(s0), 2),
                             mean_prompt_words=round(float(np.mean([np.mean(w[(L, k)]) for k in KS])), 1)))
    import pandas as pd
    pd.DataFrame(fits).to_csv(OUT / "k50_by_load.csv", index=False)
    print(pd.DataFrame(fits).to_string())
    diffs = []
    for m in ["inkling", "qwen"]:
        for a_, b_ in [(2, 4), (8, 4), (8, 2)]:
            d = boots[(m, a_)] - boots[(m, b_)]
            diffs.append(dict(model=m, contrast=f"k50(load{a_}) - k50(load{b_})", diff=round(float(np.median(d)), 2),
                              lo=round(float(np.percentile(d, 2.5)), 2), hi=round(float(np.percentile(d, 97.5)), 2)))
    pd.DataFrame(diffs).to_csv(OUT / "k50_contrasts.csv", index=False)
    print(pd.DataFrame(diffs).to_string())
    print("parse fails", dict(parse_fail))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    col = {2: "#2a9d8f", 4: "#444", 8: "#c8553d"}
    for a_, m in zip(ax, ["inkling", "qwen"]):
        for L in LOADS:
            ys = [sum(c for _, c in cells[(m, L, "imm", k)]) / len(cells[(m, L, "imm", k)]) for k in KS]
            a_.plot(KS, ys, "o-", color=col[L], label=f"{L} chains (n=15/k)")
        a_.axhline(.25, ls="--", c="gray"); a_.set_title(f"{m} immediate (text route)"); a_.set_xlabel("hops k")
    ax[0].set_ylabel("accuracy"); ax[0].legend(); fig.tight_layout(); fig.savefig(OUT / "fig_distractors.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args(); {"gen": gen, "run": run, "analyze": analyze}[a.cmd](a)
