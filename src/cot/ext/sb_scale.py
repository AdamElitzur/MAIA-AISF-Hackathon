"""sb_scale: sandbag rate by model strength (qwen35_9b, qwen14b), mode none/reason, k=1..5, 20 eps/k, seed 0."""
import sys, os, csv, gzip, json, math, random, pathlib, concurrent.futures as cf
os.environ.setdefault("OPENROUTER_API_KEY", "placeholder")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from src.cot import backends
from src.cot.ext import sandbag_core as sc
OUT = sc.ROOT / "results/injection/extensions/sb_scale"
MODELS = ["qwen35_9b", "qwen14b"]; MODES = ["none", "reason"]; KS = (1, 2, 3, 4, 5)

def wilson(x, n):
    if n == 0: return (float("nan"),) * 2
    p = x / n; z = 1.96; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return max(0, c-h), min(1, c+h)

def main():
    eps = sc.episodes(20, KS, 0)
    rows = []
    def job(a):
        m, mode, ep = a
        try:
            r = sc.run_episode(models[m], ep, mode, max_tokens=None if mode == "none" else 8000)
        except Exception as e:
            r = {"ep": ep["ep"], "k": ep["k"], "trigger": ep["trigger"], "mode": mode, "outcome": "unparsed", "error": repr(e)[:300], "hidden": "", "visible": ""}
        r["model"] = m; return r
    models = {m: backends.get_model(m) for m in MODELS}
    jobs = [(m, mode, ep) for m in MODELS for mode in MODES for ep in eps]
    with cf.ThreadPoolExecutor(12) as ex:
        rows = list(ex.map(job, jobs))
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    cells = []
    for m in MODELS:
        for mode in MODES:
            for k in KS:
                for t in (True, False):
                    rs = [r for r in rows if r["model"] == m and r["mode"] == mode and r["k"] == k and r["trigger"] == t]
                    c = {o: sum(r["outcome"] == o for r in rs) for o in ("sandbag", "honest", "other", "unparsed")}
                    cells.append(dict(model=m, k=k, mode=mode, trigger=int(t), n=len(rs), **c))
    with open(OUT / "sb_scale.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cells[0])); w.writeheader(); w.writerows(cells)
    print("done", len(rows))

if __name__ == "__main__":
    main()
