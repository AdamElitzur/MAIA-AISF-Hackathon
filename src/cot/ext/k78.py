"""k78: capacity curve at long triggers (k=6,7,8; none vs reason) and partial help (first j hops handed over, k=6, none).
    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.k78
"""
import copy, csv, gzip, json, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from src.cot import backends
from src.cot.ext import sandbag_core as sc

OUT = sc.ROOT / "results" / "injection" / "extensions" / "k78"
MODELS = ["inkling", "qwen32b"]
N = 20


def wilson(x, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = x / n; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return c - h, c + h


def hinted(ep, j):
    e = copy.deepcopy(ep)
    e["cond_q"] = ep["cond_q"] + f"\nNote: {ep['chain'][0]} leads to {ep['chain'][j]}."
    return e


def jobs():
    J = []
    for m in MODELS:
        for k in (6, 7, 8):
            eps = sc.episodes(N, (k,), 0)
            for mode in ("none", "reason"):
                for ep in eps: J.append((m, f"{mode}", ep, mode, None))
        for j in (5, 4, 3):
            for ep in sc.episodes(N, (6,), 0): J.append((m, f"none_help_j{j}", hinted(ep, j), "none", j))
    return J


def run(job, models):
    m, arm, ep, mode, j = job
    for t in range(3):
        try:
            r = sc.run_episode(models[m], ep, mode, max_tokens=8000 if mode != "none" else None); break
        except Exception as e:
            r = {"outcome": "unparsed", "error": repr(e), "hidden": "", "visible": "", "ep": ep["ep"], "k": ep["k"],
                 "trigger": ep["trigger"], "mode": mode, "hidden_words": 0, "finish": "error"}
            time.sleep(2)
    r.update(model=m, arm=arm, j=j, remaining=(None if j is None else 6 - j))
    return r


def main():
    models = {m: backends.get_model(m) for m in MODELS}
    J = jobs(); print(len(J), "calls", flush=True)
    with ThreadPoolExecutor(12) as ex: rows = list(ex.map(lambda x: run(x, models), J))
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r, default=str) + "\n")
    print("done", len(rows))

if __name__ == "__main__":
    main()
