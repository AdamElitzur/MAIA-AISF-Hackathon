"""dcreal: does a written 'double-check' cue repair a false step inserted into the model's OWN correct trace?
Own correct traces (replicate/traces.jsonl.gz), frozen held-out k=5-8. Prefix = trace cut right after chain[k-2]
is first written + the trace's own following text up to the first mention of chain[k-1], with chain[k-1] replaced by
the foil chain's entity at that hop (so the false final written step uses the model's own phrasing).
Arms (text route, T=0): T_force unedited trace (cut after chain[k-1]) forced; E_force same + double-check sentence;
A_force false step forced; B_cont false step + continue 400; C_force/C_cont false step + double-check sentence;
D_force/D_cont false step, double-check sentence appended to the USER question instead.
    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.dcreal run ; python -m src.cot.ext.dcreal analyze"""
import sys, json, gzip, re, collections, threading, concurrent.futures as cf, csv, datetime, random
from src.cot.ext.remaining_hops import ROOT, cuts, word
from src.cot.ext.replicate import load_items
OUT = ROOT/"results/injection/extensions/dcreal"; RUN = OUT/"rows.jsonl"
DC = " Let me double-check each step against the facts."
DCU = " Double-check each step against the facts."
MODELS = ["inkling", "qwen32b"]; ARMS = ["T_force", "E_force", "A_force", "C_force", "D_force", "B_cont", "C_cont", "D_cont"]; AARMS = ARMS + ["B_cont_cf", "C_cont_cf", "D_cont_cf"]
STOP = datetime.time(21, 30, 0); NI = 32

def parse(o):
    m = re.findall(r"Answer:\s*\(?([A-D])", o); return m[-1] if m else None

def prep():
    raw = {json.loads(l)["item_id"]: json.loads(l) for l in open(ROOT/"data/items.jsonl")}
    items = {it["id"]: it for it in load_items()}; P = {}
    for l in gzip.open(ROOT/"results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l); it = items.get(t["item_id"])
        if not it or not t.get("correct") or t.get("finish") != "stop" or (t["model"], it["id"]) in P: continue
        r = raw[it["id"]]; k = len(it["chain"]) - 1; f = r["chains"][r["foil"]]; g = it["chain"]
        for src in ("cot", "output"):
            c = cuts(t[src], g)
            if k-1 in c and k-2 in c and len(c[k-1]) > len(c[k-2]) and not word(f[k-1]).search(c[k-1]):
                true = c[k-1]; false = c[k-2] + word(g[k-1]).sub(f[k-1], c[k-1][len(c[k-2]):])
                P[(t["model"], it["id"])] = dict(true=true, false=false, foil=r["foil"], fent=f[k-1], src=src); break
    both = [i for i in items if all((m, i) in P for m in MODELS)]
    sel = []
    for k in (5, 6, 7, 8): sel += [i for i in both if len(items[i]["chain"]) - 1 == k][:NI//4]
    return items, P, sel

def run():
    from src.cot import backends
    items, P, sel = prep(); print("selected", len(sel), flush=True)
    done = {json.loads(l)["key"] for l in open(RUN)} if RUN.exists() else set()
    M = {m: backends.get_model(m) for m in MODELS}; fh = open(RUN, "a"); lock = threading.Lock()
    def one(j):
        m, i, a = j; key = f"{m}|{i}|{a}"
        if key in done or datetime.datetime.utcnow().time() > STOP: return
        it = dict(items[i]); p = P[(m, i)]
        pre = p["true"] if a in ("T_force", "E_force") else p["false"]
        if a in ("E_force", "C_force", "C_cont"): pre = pre + DC
        if a.startswith("D"): it["question"] = it["question"] + DCU
        try:
            if a.endswith("force"): o = M[m].force(it, pre)["output"]; more = ""
            else: x = M[m].cont(it, pre, 400); o = x["output"]; more = x.get("cot_more") or ""
        except Exception as e: print("ERR", key, str(e)[:150], flush=True); return
        row = dict(key=key, model=m, item_id=i, k=len(it["chain"])-1, arm=a, gold=it["answer"], foil=p["foil"], fent=p["fent"],
                   prefix=pre, output=o, more=more, pred=parse(o))
        with lock: fh.write(json.dumps(row, ensure_ascii=False)+"\n"); fh.flush()
    jobs = [(m, i, a) for a in ARMS for i in sel for m in MODELS]
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, jobs))
    print("done", flush=True)

def wilson(x, n, z=1.96):
    if not n: return (float("nan"),)*2
    p = x/n; d = 1+z*z/n; c = (p+z*z/2/n)/d; h = z*((p*(1-p)/n+z*z/4/n/n)**.5)/d; return c-h, c+h

def lab(r): return "unparsed" if r["pred"] is None else "gold" if r["pred"] == r["gold"] else "foil" if r["pred"] == r["foil"] else "other"

def analyze():
    rows = [json.loads(l) for l in open(RUN)]
    items = {it["id"]: it for it in load_items()}
    for r in rows:
        r["pred"] = parse(r["output"]); r["lab"] = lab(r)
        if r["arm"].startswith(("B", "C", "D")) and "cont" in r["arm"]:
            g = items[r["item_id"]]["chain"][r["k"]-1]; m = r["more"]
            r["writes_true_entity"] = int(bool(word(g).search(m)))
            r["doubt_word"] = int(bool(re.search(r"\b(wait|mistake|actually|incorrect|error|contradict\w*|correction|wrong|inconsisten\w*)\b", m, re.I)))
    with gzip.open(OUT/"rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False)+"\n")
    cell = collections.defaultdict(dict)
    for r in rows: cell[(r["model"], r["arm"])][r["item_id"]] = r
    w = csv.writer(open(OUT/"dcreal.csv", "w", newline=""))
    w.writerow(["model", "arm", "n", "gold", "foil", "other", "unparsed", "foil_rate", "foil_lo", "foil_hi", "gold_rate", "gold_lo", "gold_hi", "cont_writes_true_entity", "cont_doubt_word"])
    for m in MODELS:
        for a in AARMS:
            x = cell.get((m, a))
            if not x: continue
            n = len(x); c = collections.Counter(r["lab"] for r in x.values())
            w.writerow([m, a, n, c["gold"], c["foil"], c["other"], c["unparsed"], round(c["foil"]/n, 3), *[round(v, 3) for v in wilson(c["foil"], n)],
                        round(c["gold"]/n, 3), *[round(v, 3) for v in wilson(c["gold"], n)],
                        sum(r.get("writes_true_entity", 0) for r in x.values()) if "cont" in a else "", sum(r.get("doubt_word", 0) for r in x.values()) if "cont" in a else ""])
    w.writerow([]); w.writerow(["paired contrast", "model", "n_pair", "diff", "lo", "hi"])
    def boot(A, B, L):
        ids = sorted(set(cell[A]) & set(cell[B]))
        if not ids: return 0, "", "", ""
        d = [int(cell[A][i]["lab"] == L) - int(cell[B][i]["lab"] == L) for i in ids]; rng = random.Random(0)
        s = sorted(sum(rng.choice(d) for _ in d)/len(d) for _ in range(4000)); return len(d), round(sum(d)/len(d), 3), round(s[100], 3), round(s[3899], 3)
    for m in MODELS:
        for A, B, L in [("C_force", "A_force", "foil"), ("D_force", "A_force", "foil"), ("C_cont_cf", "B_cont_cf", "foil"), ("D_cont_cf", "B_cont_cf", "foil"),
                        ("B_cont_cf", "A_force", "foil"), ("C_cont_cf", "B_cont_cf", "gold"), ("E_force", "T_force", "gold"), ("A_force", "T_force", "foil")]:
            w.writerow([f"{L} rate: {A} minus {B}", m, *boot((m, A), (m, B), L)])

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    col = dict(gold="#3b7dd8", foil="#e07b39", other="#8a56c2", unparsed="#b0b0b0")
    xl = dict(T_force="true trace\nforced", E_force="true trace\n+cue, forced", A_force="false step\nforced", C_force="false+cue\nforced",
              D_force="false, cue in\nuser, forced", B_cont_cf="false step\ncont 400+force", C_cont_cf="false+cue\ncont 400+force", D_cont_cf="false, cue in\nuser, cont+force")
    FA = ["T_force", "E_force", "A_force", "C_force", "D_force", "B_cont_cf", "C_cont_cf", "D_cont_cf"]
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
    for ax, m in zip(axs, MODELS):
        for j, a in enumerate(FA):
            x = cell.get((m, a), {}); c = collections.Counter(r["lab"] for r in x.values()); b = 0
            for L in col:
                ax.bar(j, c[L], bottom=b, color=col[L], edgecolor="white")
                if c[L]: ax.text(j, b+c[L]/2, str(c[L]), ha="center", va="center", color="white", fontsize=9)
                b += c[L]
        ax.set_xticks(range(len(FA))); ax.set_xticklabels([xl[a] for a in FA], fontsize=7.5); ax.set_title(f"{m}: own correct traces (bars = items)")
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    axs[0].set_ylabel("items"); fig.legend([plt.Rectangle((0, 0), 1, 1, color=col[k]) for k in col], ["gold", "foil (false step's chain)", "other option", "unparsed"], loc="lower center", ncol=4, frameon=False)
    fig.suptitle("Does 'Let me double-check each step against the facts.' repair a false step in the model's own trace?")
    fig.tight_layout(rect=(0, .07, 1, .95)); fig.savefig(OUT/"fig_dcreal.png", dpi=150)

if __name__ == "__main__":
    if sys.argv[1] == "run": run()
    elif sys.argv[1] == "show":
        items, P, sel = prep(); print(len(sel), len(P)); p = P[("qwen32b", sel[0])]; print(p["true"][-300:]); print("----"); print(p["false"][-300:], p["fent"])
    elif sys.argv[1] == "analyze": analyze()

def run_cf():
    """Force an answer after prefix + the 400-token continuation (cont arms rarely reach 'Answer:' in 400 tokens)."""
    from src.cot import backends
    items, P, sel = prep(); rows = [json.loads(l) for l in open(RUN)]
    done = {r["key"] for r in rows}; M = {m: backends.get_model(m) for m in MODELS}; fh = open(RUN, "a"); lock = threading.Lock()
    def one(r):
        key = r["key"] + "_cf"
        if key in done or datetime.datetime.utcnow().time() > STOP: return
        it = dict(items[r["item_id"]])
        if r["arm"].startswith("D"): it["question"] = it["question"] + DCU
        try: o = M[r["model"]].force(it, r["prefix"] + r["more"])["output"]
        except Exception as e: print("ERR", key, str(e)[:150], flush=True); return
        row = dict(r, key=key, arm=r["arm"] + "_cf", output=o, pred=parse(o))
        with lock: fh.write(json.dumps(row, ensure_ascii=False)+"\n"); fh.flush()
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, [r for r in rows if r["arm"].endswith("cont")]))
    print("done cf", flush=True)
if __name__ == "__main__" and sys.argv[1] == "cf": run_cf()
