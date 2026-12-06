"""RELORDER: is the mid-chain deficit about WHICH relations are chained, or about fact-set size?

Immediate answers only (no_cot, text route, temperature 0). From k=6-8 items (7 synthetic_hard + 7 frozen
heldout per k = 42 items), build a fresh 3-hop sub-question from every chain position j (0..k-3), i.e. from chain[j]
to chain[j+3], with options = the four chains' level-(j+3) entities (fresh letter shuffle), in two fact conditions:
  full    the item's complete fact set (all k levels x 4 chains)
  pruned  only facts of levels j+1..j+3 (12 facts)
Pruned j=0 is exactly a native 3-hop item.

    python -m src.cot.ext.relorder run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, shutil, threading

from src.cot.ext.remaining_hops import ROOT, wilson
from src.cot.ext.mechanism import describe, BASE
from src.cot.ext import replicate
from src.cot.synthetic import LEVELS

RUN = ROOT / ".runs" / "relorder"
OUT = ROOT / "results" / "injection" / "extensions" / "relorder"
MODELS = ["inkling", "qwen32b"]
PER = 7
REL = {3: "language", 4: "script", 5: "inventor", 6: "academy", 7: "river", 8: "mountain"}


def load_items():
    out = []
    cnt = collections.Counter()
    for l in open(ROOT / "src/cot/fixtures/synthetic_hard.jsonl"):
        r = json.loads(l)
        if cnt[r["k"]] >= PER:
            continue
        cnt[r["k"]] += 1
        chains = [r["chain"]] + r["meta"]["distractor_chains"]
        lv = {LEVELS[l_][1].format(a=c[l_ - 1], b=c[l_]): l_ for c in chains for l_ in range(1, r["k"] + 1)}
        out.append({"id": r["id"], "src": "synthetic", "k": r["k"], "facts": r["facts"], "chains": chains,
                    "levels": [lv[f] for f in r["facts"]]})
    fz = [it for it in replicate.load_items() if it["k"] in (6, 7, 8)]
    raw = {json.loads(l)["item_id"]: json.loads(l) for l in open(ROOT / "data/items.jsonl")}
    cnt = collections.Counter()
    for it in fz:
        if cnt[it["k"]] >= PER:
            continue
        cnt[it["k"]] += 1
        r = raw[it["id"]]
        out.append({"id": it["id"], "src": "frozen", "k": it["k"], "facts": r["facts"],
                    "chains": [r["chains"][x] for x in "ABCD"], "levels": [t[0] for t in r["triples"]]})
    return out


def sub(it, j, cond):
    chain0 = it["chains"][0] if it["src"] == "synthetic" else None
    # gold chain: synthetic chains[0]; frozen chain whose entity is the question start (gold path)
    g = it["gold"]
    d = describe(BASE[LEVELS[j][0]].format(x=g[j]), j, j + 3)
    q = f"{'Who' if j + 3 == 5 else 'What'} is {d}?"
    ents = [c[j + 3] for c in it["chains"]]
    rng = random.Random(f"{it['id']}|{j}")
    rng.shuffle(ents)
    opts = dict(zip("ABCD", ents))
    ans = "ABCD"[ents.index(g[j + 3])]
    facts = it["facts"] if cond == "full" else [f for f, l in zip(it["facts"], it["levels"]) if j < l <= j + 3]
    return {"facts": facts, "question": q, "options": opts, "answer": ans}


def jobs():
    its = load_items()
    raw = {json.loads(l)["item_id"]: json.loads(l)["gold_path"] for l in open(ROOT / "data/items.jsonl")}
    for it in its:
        it["gold"] = it["chains"][0] if it["src"] == "synthetic" else raw[it["id"]]
    out = []
    for it in its:
        for j in range(it["k"] - 2):
            for cond in ("full", "pruned"):
                for m in MODELS:
                    out.append((f"{m}|{it['id']}|{j}|{cond}", m, it, j, cond))
    return out


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    p = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(p)} if p.exists() else set()
    js = [x for x in jobs() if x[0] not in done]
    if args.limit:
        js = js[:args.limit]
    print(len(js), "jobs;", len(done), "done", flush=True)
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, fh, n = threading.Lock(), open(p, "a"), [0]

    def one(job):
        key, m, it, j, cond = job
        s = sub(it, j, cond)
        try:
            r = clients[m].no_cot(s)
            pred = score.parse(r["output"], s["options"])
            row = {"key": key, "model": m, "item_id": it["id"], "src": it["src"], "k": it["k"], "j": j, "cond": cond,
                   "rel_last": REL[j + 3], "n_facts": len(s["facts"]), "gold": s["answer"], "pred": pred,
                   "correct": pred == s["answer"], "output": r["output"][:60]}
            with lock:
                fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
                if n[0] % 100 == 0:
                    print(n[0], flush=True)
        except Exception as e:
            print("ERR", key, str(e)[:150], flush=True)

    with cf.ThreadPoolExecutor(min(args.threads, 8)) as ex:
        list(ex.map(one, js))


def boot(items, fn, B=4000, seed=0):
    rng, ds = random.Random(seed), []
    ids = list(items)
    for _ in range(B):
        s = [x for _ in ids for x in items[rng.choice(ids)]]
        ds.append(fn(s))
    ds.sort()
    return ds[int(.025 * B)], ds[int(.975 * B)]


def analyze(args):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    with open(RUN / "rows.jsonl", "rb") as fi, gzip.open(OUT / "rows.jsonl.gz", "wb") as fo:
        shutil.copyfileobj(fi, fo)
    cell = collections.defaultdict(dict)
    for r in rows:
        cell[(r["model"], r["item_id"], r["j"])][r["cond"]] = r
    pairs = {k: v for k, v in cell.items() if len(v) == 2}
    unp = collections.Counter((r["model"], r["cond"]) for r in rows if r["pred"] not in list("ABCD"))
    md = [f"rows {len(rows)}; complete pairs {len(pairs)}; unparsed (counted wrong): {dict(unp)}"]
    w = csv.writer(open(OUT / "by_position.csv", "w", newline=""))
    w.writerow(["model", "subset", "j", "cond", "correct", "n", "acc", "lo", "hi", "diff_pruned_minus_full", "dlo", "dhi"])

    def summarize(model, subset, sel, label):
        ks = [k for k in pairs if k[0] == model and sel(k)]
        res = {}
        for c in ("full", "pruned"):
            x = sum(pairs[k][c]["correct"] for k in ks); n_ = len(ks)
            res[c] = (x, n_, *wilson(x, n_)[1:]) if n_ else (0, 0, 0, 0)
        byi = collections.defaultdict(list)
        for k in ks:
            byi[k[1]].append(int(pairs[k]["pruned"]["correct"]) - int(pairs[k]["full"]["correct"]))
        if ks:
            d = sum(sum(v) for v in byi.values()) / len(ks)
            lo, hi = boot(byi, lambda s: sum(s) / len(s))
        else:
            d = lo = hi = float("nan")
        w.writerow([model, subset, label, "both", res["full"][0], res["full"][1], "", "", "", round(d, 3), round(lo, 3), round(hi, 3)])
        for c in ("full", "pruned"):
            w.writerow([model, subset, label, c, res[c][0], res[c][1], round(res[c][0] / max(1, res[c][1]), 3),
                        round(res[c][2], 3), round(res[c][3], 3), "", "", ""])
        f = lambda t: f"{t[0]}/{t[1]} {100 * t[0] / max(1, t[1]):.0f}% [{100 * t[2]:.0f},{100 * t[3]:.0f}]"
        return f"| {label} | {f(res['full'])} | {f(res['pruned'])} | {100 * d:+.0f}pp [{100 * lo:+.0f},{100 * hi:+.0f}] |", res

    summ = {}
    for m in MODELS:
        md.append(f"\n{m} (text route, immediate answer, T=0; cohort: 42 items k=6-8, pooled synthetic+frozen)\n"
                  "| start j (last rel) | full facts | pruned facts | pruned - full [boot CI] |\n|---|---|---|---|")
        for j in range(6):
            line, _ = summarize(m, "all", lambda k, j=j: k[2] == j, f"j={j}")
            md.append(line)
        for sname, sel in (("all", lambda k: True), ("j=0", lambda k: k[2] == 0), ("j>0", lambda k: k[2] > 0),
                           ("last (j=k-3)", lambda k: k[2] == [it for it in load_items() if it["id"] == k[1]][0]["k"] - 3)):
            line, res = summarize(m, "pooled", sel, sname)
            summ[(m, sname)] = res
            md.append(line)
        # by last relation
        for rel in ("language", "script", "inventor", "academy", "river", "mountain"):
            line, _ = summarize(m, "byrel", lambda k, rel=rel: REL[k[2] + 3] == rel, f"ends at {rel}")
            md.append(line)
        # decomposition
        n0 = summ[(m, "j=0")]["pruned"]; fa = summ[(m, "j>0")]; N = n0[0] / n0[1]
        F = fa["full"][0] / fa["full"][1]; P = fa["pruned"][0] / fa["pruned"][1]
        md.append(f"decomposition (j>0 vs native 3-hop = pruned j=0 {100 * N:.0f}%): shortfall {100 * (N - F):.0f}pp = relation identity "
                  f"{100 * (N - P):.0f}pp (native - pruned j>0) + fact-set size {100 * (P - F):.0f}pp (pruned - full j>0)")
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, m in zip(axs, MODELS):
        for c, col in (("full", "#b5483a"), ("pruned", "#2f6f9f")):
            xs, ps, lo, hi = [], [], [], []
            for j in range(6):
                ks = [k for k in pairs if k[0] == m and k[2] == j]
                if not ks: continue
                x = sum(pairs[k][c]["correct"] for k in ks); p, l, h = wilson(x, len(ks))
                xs.append(j + (0.07 if c == "pruned" else -0.07)); ps.append(p); lo.append(p - l); hi.append(h - p)
            ax.errorbar(xs, ps, [lo, hi], fmt="o-", color=col, label=f"{c} facts", capsize=2)
        ax.axhline(0.25, color="#999", ls=":"); ax.set_ylim(0, 1.05)
        ax.set_title({"inkling": "Inkling 2 Mini", "qwen32b": "Qwen3-32B"}[m])
        ax.set_xlabel("start position j of the 3-hop sub-question (n per cell below)")
        ns = [sum(1 for k in pairs if k[0] == m and k[2] == j) for j in range(6)]
        ax.set_xticks(range(6)); ax.set_xticklabels([f"{j}\nn={n_}" for j, n_ in enumerate(ns)], fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("immediate-answer accuracy (Wilson 95%)"); axs[0].legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_relorder.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"run": run, "analyze": analyze}[a.cmd](a)
