"""conflict: written pointer vs context value, in direct conflict, both models on the same items.
Frozen held-out k=5-8 items (lastent.items, first 20). Reasoning slot = constructed chain: the gold facts for hops 1..k-1,
numbered, so the last written entity is chain[k-1] and the last lookup must come from the context.
 true   all written steps true, context true                              -> gold
 text   last written step false (names foil chain's entity), context true -> text-pointer answer = foil option
 ctx    written true; last-hop facts of gold and foil chains swapped      -> context-value answer = foil option
 both   last written step false (names foil entity F) AND the facts F->x swapped with a third chain T:
 early  false written step at hop k-2, then the TRUE step k-1 (last written entity is true), context true -> gold if only the last entity matters
        (early, cont on arm both and cont items 11-20 were added after the first 200 rows were seen; +120 calls)
        pointer-from-text + value-from-context = third option; gold = ignored text; foil = F's original (deleted) value
 forced answer (160 calls) + continue 400 tok on arms text/ctx, first 10 items (40 calls). Text route, T=0.
    python -m src.cot.ext.conflict run ; python -m src.cot.ext.conflict analyze"""
import sys, json, gzip, re, collections, threading, concurrent.futures as cf, csv, datetime
from src.cot.ext.remaining_hops import ROOT, wilson
from src.cot.ext import lastent
from src.cot import backends, score
RUN = ROOT/".runs/conflict/rows.jsonl"; OUT = ROOT/"results/injection/extensions/conflict"
MODELS = ["inkling", "qwen32b"]; ARMS = ["true", "text", "ctx", "both", "early"]; NI = 20; NC = 20
STOP = datetime.time(21, 17, 30)

def raw():
    d = {}
    for l in open(ROOT/"data/items.jsonl"):
        r = json.loads(l); d[r["item_id"]] = r
    return d

def fact_of(r, src, dst):
    c = [f for f in r["facts"] if re.search(r"\b%s\b" % re.escape(src), f) and re.search(r"\b%s\b" % re.escape(dst), f)]
    assert len(c) == 1, (src, dst, c); return c[0]

def build(r, arm):
    k = r["hop_count"]; g = r["chains"][r["gold"]]; f = r["chains"][r["foil"]]
    third = sorted(o for o in r["options"] if o not in (r["gold"], r["foil"]))[0]; t = r["chains"][third]
    facts = list(r["facts"]); steps = [fact_of(r, g[i], g[i+1]) for i in range(k-1)]
    def swap(a, b):   # swap destinations of last-hop facts of chains a and b
        fa, fb = fact_of(r, a[k-1], a[k]), fact_of(r, b[k-1], b[k])
        facts[facts.index(fa)] = fa.replace(a[k], b[k]); facts[facts.index(fb)] = fb.replace(b[k], a[k])
    if arm in ("text", "both"): steps[-1] = steps[-1].replace(g[k-1], f[k-1])
    if arm == "early": steps[-2] = steps[-2].replace(g[k-2], f[k-2])   # false at hop k-2, last written step true
    if arm == "ctx": swap(g, f)
    if arm == "both": swap(f, t)
    pre = "Following the chain one step at a time.\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps)) + "\n"
    it = dict(id=r["item_id"], facts=facts, question=r["query"], options=r["options"], answer=r["gold"], chain=g)
    return it, pre, third

def run():
    R = raw(); its = [R[i["id"]] for i in lastent.items()[:NI]]; done = set()
    if RUN.exists(): done = {(r["model"], r["item_id"], r["arm"], r["mode"]) for r in map(json.loads, open(RUN))}
    jobs = [(m, r, a, "force") for r in its for m in MODELS for a in ARMS]
    jobs += [(m, r, a, "cont") for r in its[:NC] for m in MODELS for a in ("text", "ctx", "both")]
    jobs = [j for j in jobs if (j[0], j[1]["item_id"], j[2], j[3]) not in done]
    cl = {m: backends.get_model(m) for m in MODELS}; lock = threading.Lock(); fh = open(RUN, "a")
    def one(j):
        m, r, a, mode = j
        if datetime.datetime.utcnow().time() > STOP: return
        it, pre, third = build(r, a)
        row = dict(model=m, item_id=r["item_id"], k=r["hop_count"], arm=a, mode=mode, gold=r["gold"], foil=r["foil"], third=third, prefix=pre)
        try:
            if mode == "force": o = cl[m].force(it, pre); row.update(pred=score.parse(o["output"], it["options"]), out=o["output"][:60])
            else:
                o = cl[m].cont(it, pre, 400); txt = o.get("cot_more") or ""; fin = o["output"]
                row.update(pred=score.parse(fin, it["options"]), more=txt, out=fin[-200:])
        except Exception as e:
            print("ERR", m, a, mode, str(e)[:120], flush=True); return
        with lock: fh.write(json.dumps(row)+"\n"); fh.flush()
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))

if __name__ == "__main__":
    if sys.argv[1] == "run": run()
    elif sys.argv[1] == "show":
        R = raw(); r = R[lastent.items()[0]["id"]]
        for a in ARMS:
            it, pre, th = build(r, a); print("==", a, r["gold"], r["foil"], th); print(pre); print([x for x, y in zip(it["facts"], r["facts"]) if x != y])
