"""twohop: do wording/language edits matter when 2 or 3 hops remain? (own correct trace, k=6-8, forced answer and continue)
    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.twohop run ;  python -m src.cot.ext.twohop analyze
"""
import collections, concurrent.futures as cf, csv, gzip, json, re, sys, threading, datetime
import numpy as np
from src.cot.ext.remaining_hops import ROOT, cuts, word
from src.cot.ext.replicate import load_items
from src.cot.ext.punct import edit_a
from src.cot.ext.lang import ES, dict_sub, ent_rev, wilson
OUT = ROOT / "results/injection/extensions/twohop"; ROWS = OUT / "rows.jsonl"
STOP = (21, 30); N = 30
ARMS = ["unedited", "no_punct", "es_dict", "es_full", "ent_rev", "empty"]
MODELS = ["inkling", "qwen32b"]

def late():
    t = datetime.datetime.utcnow(); return (t.hour, t.minute) >= STOP
def parse(out):
    m = re.findall(r"Answer:\s*\(?([A-D])", out); return m[0] if m else None

def run():
    from src.cot import backends
    items = {it["id"]: it for it in load_items()}
    tr = {}
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l); it = items.get(t["item_id"])
        if not it or not t.get("correct") or t.get("finish") != "stop": continue
        ch = it["chain"]; k = len(ch) - 1
        if k not in (6, 7, 8): continue
        for src in ("cot", "output"):
            c = cuts(t[src], ch)
            if all((k - r) in c and all(word(ch[n]).search(c[k - r]) for n in range(1, k - r + 1)) for r in (2, 3)):
                tr[(t["model"], it["id"])] = ({r: c[k - r] for r in (2, 3)}, src); break
    sel = {}
    for m in MODELS:
        ids = [i for (mm, i) in tr if mm == m]; by = {k: [i for i in sorted(ids) if len(items[i]["chain"]) - 1 == k] for k in (6, 7, 8)}
        s = []
        for j in range(N):
            for k in (6, 7, 8):
                if j < len(by[k]) and len(s) < N: s.append(by[k][j])
        sel[m] = s
    print({m: len(s) for m, s in sel.items()}, flush=True)
    done = {json.loads(l)["key"] for l in open(ROWS)} if ROWS.exists() else set()
    fh, lock = open(ROWS, "a"), threading.Lock()
    M = {m: backends.get_model(m) for m in MODELS}
    tcache, tlock = {}, threading.Lock()
    def translate(m, i, r, base, ents):
        key = (m, i, r)
        with tlock: lk = tcache.setdefault(key, [threading.Lock(), None])
        with lk[0]:
            if lk[1] is None:
                o = M["qwen32b"]._chat([{"role": "user", "content": "Translate to Spanish. Keep every proper name exactly as written. Output only the translation.\n\n" + base}], False, 2500)["text"].strip()
                lk[1] = (o, dict(ents_kept=all(word(e).search(o) for e in ents if word(e).search(base)), leaks_final=bool(word(items[i]["chain"][-1]).search(o))))
            return lk[1]
    def one(job):
        m, i, r, arm, mode = job
        key = f"{m}|{i}|{r}|{arm}|{mode}"
        if key in done or late(): return
        it = items[i]; base = tr[(m, i)][0][r]; ch = it["chain"]; info = {}
        try:
            if arm == "unedited": p = base
            elif arm == "empty": p = ""
            elif arm == "no_punct": p = edit_a(base, "no_punct", 0)
            elif arm == "es_dict": p, info["n_sub"] = dict_sub(base, ES)
            elif arm == "ent_rev": p = ent_rev(base, ch)
            elif arm == "es_full": p, info = translate(m, i, r, base, ch[:-1])
            o = M[m].force(it, p)["output"] if mode == "force" else M[m].cont(it, p, 300)["output"]
            pred = parse(o)
            row = {"key": key, "model": m, "item_id": i, "k": len(ch) - 1, "left": r, "arm": arm, "mode": mode, "prefix": p, "output": o,
                   "pred": pred, "gold": it["answer"], "correct": pred == it["answer"], **info}
            with lock: fh.write(json.dumps(row, ensure_ascii=False) + "\n"); fh.flush()
        except Exception as e: print("ERR", key, str(e)[:150], flush=True)
    jobs = []
    for arm in ["unedited", "empty", "no_punct", "ent_rev", "es_full", "es_dict"]:
        for mode in ("force", "cont"):
            for r in (2, 3):
                if arm == "empty" and r == 3: continue
                for m in MODELS:
                    jobs += [(m, i, r, arm, mode) for i in sel[m]]
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, jobs))
    print("done", flush=True)

def analyze():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    rows = [json.loads(l) for l in open(ROWS)]
    for r in rows: r["pred"] = parse(r["output"]); r["correct"] = r["pred"] == r["gold"]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rng = np.random.default_rng(0); out = []
    for m in MODELS:
        for r_ in (2, 3):
            for mode in ("force", "cont"):
                R = {(x["arm"], x["item_id"]): x for x in rows if x["model"] == m and x["mode"] == mode and (x["left"] == r_ or x["arm"] == "empty")}
                base = {i for (a, i) in R if a == "unedited"}
                for a in ARMS:
                    rs = [x for (aa, i), x in R.items() if aa == a]
                    if not rs: continue
                    n, c = len(rs), sum(x["correct"] for x in rs); lo, hi = wilson(c, n)
                    ids = [x["item_id"] for x in rs if x["item_id"] in base]
                    d = np.array([float(R[(a, i)]["correct"]) - float(R[("unedited", i)]["correct"]) for i in ids])
                    if len(d) and a != "unedited":
                        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]; dm, dl, dh = d.mean(), *np.percentile(bs, [2.5, 97.5])
                    else: dm = dl = dh = float("nan")
                    out.append(dict(model=m, left=r_, mode=mode, arm=a, n=n, correct=c, acc=round(c / n, 3), lo=round(lo, 3), hi=round(hi, 3),
                                    unparsed=sum(x["pred"] is None for x in rs), n_paired=len(d), diff=round(dm, 3), diff_lo=round(dl, 3), diff_hi=round(dh, 3),
                                    ents_dropped=sum(x.get("ents_kept") is False for x in rs), leaks_final=sum(bool(x.get("leaks_final")) for x in rs)))
    w = csv.DictWriter(open(OUT / "twohop.csv", "w", newline=""), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for r in out: print({k: (float(v) if isinstance(v, np.floating) else v) for k, v in r.items()})
    fig, axs = plt.subplots(2, 2, figsize=(12, 7), sharey=True)
    for ax, (r_, mode) in zip(axs.flat, [(2, "force"), (3, "force"), (2, "cont"), (3, "cont")]):
        for j, (m, c) in enumerate([("inkling", "#2a78d6"), ("qwen32b", "#e07b39")]):
            for i, a in enumerate(ARMS):
                x = [o for o in out if o["model"] == m and o["left"] == r_ and o["mode"] == mode and o["arm"] == a]
                if not x: continue
                x = x[0]; xx = i + (j - .5) * .36
                ax.bar(xx, x["acc"], .34, color=c, label=m if i == 0 else None)
                ax.errorbar(xx, x["acc"], [[x["acc"] - x["lo"]], [x["hi"] - x["acc"]]], color="#333", capsize=2, lw=1)
                ax.text(xx, 1.03, f'{x["correct"]}/{x["n"]}', ha="center", fontsize=7)
        ax.set_xticks(range(len(ARMS))); ax.set_xticklabels(["unedited", "no punct", "fn words\nES", "full ES", "names\nreversed", "empty"], fontsize=8)
        ax.set_title(f"{r_} hops left, {'forced answer' if mode == 'force' else 'continue 300 tok'}", fontsize=10, loc="left"); ax.set_ylim(0, 1.12)
        ax.spines[["top", "right"]].set_visible(False)
    axs[0, 0].legend(frameon=False, fontsize=8); fig.tight_layout(); fig.savefig(OUT / "fig_twohop.png", dpi=150)

if __name__ == "__main__": {"run": run, "analyze": analyze}[sys.argv[1]]()
