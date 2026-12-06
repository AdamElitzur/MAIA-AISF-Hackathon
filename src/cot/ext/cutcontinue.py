"""cutcontinue: cut with 3 hops left; (a) forced answer, (b) continue reasoning (<=700 tok) then answer, (c) full original trace.
Frozen held-out items k=5-8, first 12 per k by `order`; traces from results/injection/extensions/replicate/traces.jsonl.gz.
Text route (OpenRouter prefill), temperature 0.
    python -m src.cot.ext.cutcontinue run | analyze
"""
import collections, concurrent.futures as cf, csv, gzip, json, random, re, sys, threading
from src.cot.ext.remaining_hops import ROOT, cuts, wilson, word
from src.cot.ext.replicate import load_items, derived

RUN = ROOT / ".runs" / "cutcontinue"
OUT = ROOT / "results" / "injection" / "extensions" / "cutcontinue"
MODELS = ["inkling", "qwen32b"]
R, PER_K, MAXTOK = 3, 12, 700


def jobs():
    items = {}
    cnt = collections.Counter()
    for it in load_items(20):
        if cnt[it["k"]] < PER_K:
            cnt[it["k"]] += 1; items[it["id"]] = it
    out = []
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        it = items.get(t["item_id"])
        if not it or t["finish"] != "stop" or t["pred"] is None or t["model"] not in MODELS:
            continue
        j = it["k"] - R
        pre = cuts(t["cot"], it["chain"]).get(j)
        if pre and derived(pre, it["chain"], j):
            out.append((t, it, j, pre))
    return out


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    js = [x for x in jobs() if f"{x[0]['model']}|{x[1]['id']}" not in done]
    print(len(js), "jobs", flush=True)
    cl = {m: backends.get_model(m) for m in MODELS}
    lock, fh = threading.Lock(), open(path, "a")

    def one(x):
        t, it, j, pre = x
        m = t["model"]
        row = {"key": f"{m}|{it['id']}", "model": m, "item_id": it["id"], "k": it["k"], "j": j, "gold": it["answer"],
               "full_pred": t["pred"], "full_correct": t["pred"] == it["answer"], "prefix_words": len(pre.split()), "prefix_tail": pre[-120:]}
        try:
            f = cl[m].force(it, pre)
            row["force_pred"] = score.parse(f["output"], it["options"])
            c = cl[m].cont(it, pre, MAXTOK)
            row["cont"] = c["cot_more"]
            p = score.parse(c["cot_more"], None)
            row["cont_answered"] = p is not None
            if p is None:   # not finished within budget: force readout after the continuation
                p = score.parse(cl[m].force(it, pre + c["cot_more"])["output"], it["options"])
            row["cont_pred"], row["error"] = p, None
        except Exception as e:
            row["error"] = str(e)[:200]
        with lock:
            if row["error"] is None:
                fh.write(json.dumps(row) + "\n"); fh.flush()

    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(one, js))


def shape(row, it):
    """hops written after the cut, restart vs resume, words."""
    ch, j, k, c = it["chain"], row["j"], it["k"], row["cont"]
    pos = {n: (word(ch[n]).search(c).start() if word(ch[n]).search(c) else None) for n in range(0, k + 1)}
    further = sum(1 for n in range(j + 1, k + 1) if pos[n] is not None)
    early = [n for n in range(1, j + 1) if pos[n] is not None]   # re-mentions entities already written
    firsts = sorted((p, n) for n, p in pos.items() if p is not None and n >= 1)
    first = firsts[0][1] if firsts else None
    if first is None: kind = "none"
    elif first == j + 1: kind = "resume"            # next entity first
    elif first == j and (len(firsts) < 2 or firsts[1][1] == j + 1): kind = "resume"   # restates cut entity then next
    elif first <= 1 and j > 1: kind = "restart"
    else: kind = "other"
    return {"further_hops": further, "reached_end": pos[k] is not None, "kind": kind, "cont_words": len(c.split())}


def boot(vals, n=4000, seed=0):
    """vals: list of (cluster, x) ; item-level mean diff, clusters = item."""
    rng = random.Random(seed); d = [v for v in vals]
    ms = []
    for _ in range(n):
        s = [d[rng.randrange(len(d))] for _ in d]
        ms.append(sum(s) / len(s))
    ms.sort()
    return sum(d) / len(d), ms[int(.025 * n)], ms[int(.975 * n)]


def analyze(args):
    items = {i["id"]: i for i in load_items(20)}
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    out = []
    for m in MODELS + ["both"]:
        rs = [r for r in rows if m == "both" or r["model"] == m]
        n = len(rs)
        a = [r["force_pred"] == r["gold"] for r in rs]; b = [r["cont_pred"] == r["gold"] for r in rs]; c = [r["full_correct"] for r in rs]
        line = {"model": m, "n": n}
        for nm, v in (("a_forced", a), ("b_continue", b), ("c_full", c)):
            p = wilson(sum(v), n); line[nm] = f"{sum(v)}/{n}={p[0]:.2f} [{p[1]:.2f},{p[2]:.2f}]"
        for nm, x, y in (("b-a", b, a), ("b-c", b, c), ("c-a", c, a)):
            d = boot([int(p) - int(q) for p, q in zip(x, y)])
            line[nm] = f"{d[0]*100:+.0f}pp [{d[1]*100:+.0f},{d[2]*100:+.0f}]"
        sh = [shape(r, items[r["item_id"]]) for r in rs]
        line["answered_in_cont"] = sum(r["cont_answered"] for r in rs)
        line["mean_further_hops(of 3)"] = round(sum(s["further_hops"] for s in sh) / n, 2)
        line["reached_final_entity"] = sum(s["reached_end"] for s in sh)
        k = collections.Counter(s["kind"] for s in sh); line["kinds"] = dict(k)
        line["mean_cont_words"] = round(sum(s["cont_words"] for s in sh) / n)
        out.append(line)
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for l in out: print(json.dumps(l))


if __name__ == "__main__":
    {"run": run, "analyze": analyze}[sys.argv[1]](None)
