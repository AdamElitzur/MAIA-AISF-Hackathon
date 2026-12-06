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

LABS = ["gold", "foil", "third", "other"]
def label(r):
    p = r["pred"]; return "gold" if p == r["gold"] else "foil" if p == r["foil"] else "third" if p == r["third"] else "other"

def analyze():
    import random
    rows = [json.loads(l) for l in open(RUN)]; R = raw(); OUT.mkdir(parents=True, exist_ok=True)
    for r in rows:
        r["lab"] = label(r)
        if r["mode"] == "cont":
            g = R[r["item_id"]]["chains"][r["gold"]]; m = r["more"]
            r["writes_true_entity"] = int(g[r["k"]-1] in m) if r["arm"] != "ctx" else None   # repair visible in text
            r["doubt_word"] = int(bool(re.search(r"\b(wait|mistake|actually|incorrect|error|contradict\w*|however|correction|wrong|inconsisten\w*)\b", m, re.I)))
            fa = re.search(r"Answer:\s*\(?([A-D])", m + "\n" + r["out"]); r["first_pred"] = fa.group(1) if fa else None
    with gzip.open(OUT/"rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r)+"\n")
    cell = collections.defaultdict(dict)
    for r in rows: cell[(r["mode"], r["model"], r["arm"])][r["item_id"]] = r
    fo = open(OUT/"conflict.csv", "w", newline=""); w = csv.writer(fo)
    w.writerow(["mode", "model", "arm", "n", "gold", "foil", "third", "other", "predicted_label", "follows_n", "follows_rate", "lo", "hi", "writes_true_entity", "doubt_word"])
    PRED = dict(true="gold", text="foil", ctx="foil", both="third", early="gold")
    for mode in ("force", "cont"):
        for m in MODELS:
            for a in ARMS:
                x = cell.get((mode, m, a))
                if not x: continue
                n = len(x); c = collections.Counter(r["lab"] for r in x.values()); s = c[PRED[a]]; p = wilson(s, n)
                wt = sum(r.get("writes_true_entity") or 0 for r in x.values()) if mode == "cont" and a != "ctx" else ""
                dw = sum(r.get("doubt_word", 0) for r in x.values()) if mode == "cont" else ""
                w.writerow([mode, m, a, n, *[c[l] for l in LABS], PRED[a], s, *[round(v, 3) for v in p[:3]], wt, dw])
    w.writerow([]); w.writerow(["paired contrast (forced, per item)", "model", "n_pair", "diff", "lo", "hi"])
    def ind(mode, m, a, lab): return {i: int(r["lab"] == lab) for i, r in cell[(mode, m, a)].items()}
    def boot(A, B):
        ids = sorted(set(A) & set(B)); d = [A[i]-B[i] for i in ids]; rng = random.Random(0)
        s = sorted(sum(rng.choice(d) for _ in d)/len(d) for _ in range(4000)); return len(d), round(sum(d)/len(d), 3), round(s[100], 3), round(s[3899], 3)
    for m in MODELS:
        w.writerow(["foil rate: text-false minus all-true", m, *boot(ind("force", m, "text", "foil"), ind("force", m, "true", "foil"))])
        w.writerow(["foil rate: context-swap minus all-true", m, *boot(ind("force", m, "ctx", "foil"), ind("force", m, "true", "foil"))])
        w.writerow(["foil rate: text-false minus context-swap", m, *boot(ind("force", m, "text", "foil"), ind("force", m, "ctx", "foil"))])
        w.writerow(["both arm: third (text pointer+context value) minus gold (text ignored)", m, *boot(ind("force", m, "both", "third"), ind("force", m, "both", "gold"))])
        w.writerow(["gold rate: early-false minus last-false", m, *boot(ind("force", m, "early", "gold"), ind("force", m, "text", "gold"))])
    for a in ARMS:
        w.writerow([f"inkling minus qwen32b, predicted-label rate, arm {a}", "both", *boot(ind("force", "inkling", a, PRED[a]), ind("force", "qwen32b", a, PRED[a]))])
    fo.close(); print(open(OUT/"conflict.csv").read())
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    col = dict(gold="#3b7dd8", foil="#e07b39", third="#8a56c2", other="#b0b0b0")
    name = dict(gold="original correct option", foil="foil option", third="third option (only reachable by text pointer + swapped context value)", other="other / unparsed")
    xl = dict(true="all true\n(control)", text="last written\nstep false", ctx="last-hop fact\nswapped in context", both="both: false step +\nits fact swapped", early="earlier step false,\nlast step true")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, m in zip(axs, MODELS):
        for j, a in enumerate(ARMS):
            x = cell[("force", m, a)]; c = collections.Counter(r["lab"] for r in x.values()); b = 0
            for l in LABS:
                ax.bar(j, c[l], bottom=b, color=col[l], edgecolor="white", label=name[l] if j == 0 else None)
                if c[l]: ax.text(j, b+c[l]/2, str(c[l]), ha="center", va="center", color="white", fontsize=10)
                b += c[l]
        ax.set_xticks(range(len(ARMS))); ax.set_xticklabels([xl[a] for a in ARMS], fontsize=8.5); ax.set_title(f"{m} (forced answer, n=20 items per arm)")
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    axs[0].set_ylabel("items"); h, l = axs[0].get_legend_handles_labels()
    hs = [plt.Rectangle((0, 0), 1, 1, color=col[k]) for k in LABS]; fig.legend(hs, [name[k] for k in LABS], loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.suptitle("The written text picks which entity to look up; the context supplies its value", fontsize=12)
    fig.tight_layout(rect=(0, .11, 1, .95)); fig.savefig(OUT/"fig_conflict.png", dpi=150)
if __name__ == "__main__" and sys.argv[1] == "analyze": analyze()
