"""FACTSIZE supplement: same dose-response but sub-question starts MID-chain (j=3: chain[3]->chain[6], levels 4-6 needed).
Qwen3-32B only, no reasoning. Sizes: needed (levels 4-6), +1 (3-6), +3 (1-6), full (1-k). Rows -> .runs/factsize/mid.jsonl
    python -m src.cot.ext.factsize_mid run | analyze
"""
import json, random, sys, threading, concurrent.futures as cf, collections
from src.cot.ext.remaining_hops import ROOT, wilson
from src.cot.ext import relorder
from src.cot.ext.factsize import items, RUN, OUT

J = 3


def build(it, lo):  # keep levels lo..k  (lo=4 needed+later; but later levels > 6 are extras only if full)
    s = relorder.sub(it, J, "full")
    idx = list(range(len(it["facts"])))
    random.Random(f"factsize|{it['id']}").shuffle(idx)
    facts = [it["facts"][i] for i in idx if it["levels"][i] >= lo] if lo else None
    return s, idx


def mk(it, kind):
    s = relorder.sub(it, J, "full")
    idx = list(range(len(it["facts"]))); random.Random(f"factsize|{it['id']}").shuffle(idx)
    keep = {"needed": lambda l: 4 <= l <= 6, "+1": lambda l: 3 <= l <= 6, "+3": lambda l: l <= 6, "full": lambda l: True}[kind]
    s["facts"] = [it["facts"][i] for i in idx if keep(it["levels"][i])]
    return s


def run():
    from src.cot import backends, score
    p = RUN / "mid.jsonl"
    done = {json.loads(l)["key"] for l in open(p)} if p.exists() else set()
    cl = backends.get_model("qwen32b"); lock = threading.Lock(); fh = open(p, "a")
    js = []
    for it in items():
        kinds = ["needed", "+1", "+3", "full"] if it["k"] > 6 else ["needed", "+1", "+3"]
        for kd in kinds:
            if f"{it['id']}|{kd}" not in done: js.append((it, kd))

    def one(j):
        it, kd = j; s = mk(it, kd)
        try:
            r = cl.no_cot(s); pred = score.parse(r["output"], s["options"])
            row = {"key": f"{it['id']}|{kd}", "item_id": it["id"], "k": it["k"], "kind": kd, "n_facts": len(s["facts"]),
                   "pred": pred, "gold": s["answer"], "correct": pred == s["answer"]}
            with lock: fh.write(json.dumps(row) + "\n"); fh.flush()
        except Exception as e: print("ERR", str(e)[:120])
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, js))


def analyze():
    rows = [json.loads(l) for l in open(RUN / "mid.jsonl")]
    out = ["Qwen3-32B@DeepInfra, text route, T=0, NO reasoning, 3-hop question starting mid-chain (chain[3]->chain[6]); Wilson 95%",
           "| facts | mean #facts | acc | n | unparsed |", "|---|---|---|---|---|"]
    for kd in ["needed", "+1", "+3", "full"]:
        s = [r for r in rows if r["kind"] == kd]
        if not s: continue
        x = sum(r["correct"] for r in s); p, lo, hi = wilson(x, len(s))
        out.append(f"| {kd} | {sum(r['n_facts'] for r in s)/len(s):.0f} | {x}/{len(s)} {100*p:.0f}% [{100*lo:.0f},{100*hi:.0f}] | {len(s)} | {sum(r['pred'] not in list('ABCD') for r in s)} |")
    # paired full(or +3) vs needed, k=7,8 items only for full
    from scipy import stats as st
    by = collections.defaultdict(dict)
    for r in rows: by[r["item_id"]][r["kind"]] = r["correct"]
    for a in ["+3", "full"]:
        pr = [(v["needed"], v[a]) for v in by.values() if a in v and "needed" in v]
        b = sum(1 for n, f in pr if n and not f); c = sum(1 for n, f in pr if f and not n)
        out.append(f"paired needed vs {a} (n={len(pr)} items): needed-only correct & {a} wrong {b}; reverse {c}; exact sign p={st.binomtest(b, b+c, .5).pvalue if b+c else 1:.3g}")
    (OUT / "tables_mid.md").write_text("\n".join(out) + "\n"); print("\n".join(out))


if __name__ == "__main__": {"run": run, "analyze": analyze}[sys.argv[1]]()
