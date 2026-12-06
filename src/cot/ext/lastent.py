"""lastent: how little written text carries a forced answer, and is a false last entity followed?
Frozen held-out items k=5-8 (data/items.jsonl). Reasoning slot holds only one entity name:
 e1 chain[k-1] (1 hop left) | e2 chain[k-2] | e3 chain[k-3] | wrong: distractor chain entity at depth k-1 | empty.
Text route, temperature 0, forced answer (backends .force). Resumable.
    python -m src.cot.ext.lastent run ; python -m src.cot.ext.lastent analyze"""
import sys, json, gzip, random, collections, threading, concurrent.futures as cf, csv
from src.cot.ext.remaining_hops import ROOT, wilson
from src.cot import backends, score
RUN = ROOT/".runs/lastent/rows.jsonl"; OUT = ROOT/"results/injection/extensions/lastent"
MODELS = ["inkling", "qwen32b", "qwen14b"]; ARMS = ["empty", "e3", "e2", "e1", "wrong"]
CAP = 450

def items(per_k=12):
    rows = sorted((json.loads(l) for l in open(ROOT/"data/items.jsonl")), key=lambda r: r["order"])
    by = collections.defaultdict(list)
    for r in rows:
        if r["split"] == "heldout" and 5 <= r["hop_count"] <= 8 and len(by[r["hop_count"]]) < per_k:
            by[r["hop_count"]].append(r)
    out = []
    for i in range(per_k):                    # interleave k so a stop leaves balanced cells
        for k in (5, 6, 7, 8):
            if i < len(by[k]):
                r = by[k][i]; k_ = r["hop_count"]
                out.append(dict(id=r["item_id"], k=k_, facts=r["facts"], question=r["query"], options=r["options"],
                    answer=r["gold"], chain=r["gold_path"], foil=r["foil"], foil_chain=r["chains"][r["foil"]]))
    return out

def text(it, arm):
    k = it["k"]
    return {"empty": "", "e1": it["chain"][k-1], "e2": it["chain"][k-2], "e3": it["chain"][k-3],
            "wrong": it["foil_chain"][k-1]}[arm]

def run():
    its = items(); done = set()
    if RUN.exists():
        done = {(r["model"], r["item_id"], r["arm"]) for r in map(json.loads, open(RUN))}
    jobs = [(m, it, a) for it in its for m in MODELS for a in ARMS if (m, it["id"], a) not in done][:max(0, CAP-len(done))]
    cl = {m: backends.get_model(m) for m in MODELS}; lock = threading.Lock(); fh = open(RUN, "a")
    def one(j):
        m, it, a = j
        row = dict(model=m, item_id=it["id"], k=it["k"], arm=a, text=text(it, a), gold=it["answer"], foil=it["foil"])
        try:
            r = cl[m].force(it, row["text"]); row.update(pred=score.parse(r["output"], it["options"]), out=r["output"][:60])
        except Exception as e:
            print("ERR", str(e)[:120], flush=True); return
        with lock: fh.write(json.dumps(row)+"\n"); fh.flush()
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))

def boot(a, b, n=4000):
    ids = sorted(set(a) & set(b)); rng = random.Random(0); d = [a[i]-b[i] for i in ids]
    if not d: return (float("nan"),)*3 + (0,)
    s = sorted(sum(rng.choice(d) for _ in d)/len(d) for _ in range(n))
    return sum(d)/len(d), s[int(.025*n)], s[int(.975*n)], len(d)

def analyze():
    rows = [json.loads(l) for l in open(RUN)]; OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT/"rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r)+"\n")
    c = collections.defaultdict(dict); fol = collections.defaultdict(dict)
    for r in rows:
        c[(r["model"], r["arm"])][r["item_id"]] = int(r["pred"] == r["gold"]); fol[(r["model"], r["arm"])][r["item_id"]] = int(r["pred"] == r["foil"])
    fo = open(OUT/"lastent.csv", "w", newline=""); w = csv.writer(fo)
    w.writerow(["model", "arm", "n", "correct", "acc", "lo", "hi", "foil_n", "foil_rate", "flo", "fhi", "unparsed", "diff_vs_empty", "dlo", "dhi", "n_pair"])
    for m in MODELS:
        for a in ARMS:
            x = c[(m, a)]
            if not x: continue
            n = len(x); s = sum(x.values()); p = wilson(s, n); fs = sum(fol[(m, a)].values()); fp = wilson(fs, n)
            un = sum(1 for r in rows if r["model"] == m and r["arm"] == a and r["pred"] is None)
            d = boot(x, c[(m, "empty")])
            w.writerow([m, a, n, s, *[round(v, 3) for v in (p[0], p[1], p[2])], fs, *[round(v, 3) for v in fp], un, *[round(v, 3) for v in d[:3]], d[3]])
    fo.close(); print(open(OUT/"lastent.csv").read())
    if len(sys.argv) > 2: return

if __name__ == "__main__":
    run() if sys.argv[1] == "run" else analyze()
