"""PRUNEDCUT: does the cut-vs-fresh deficit survive when the fact list is held equal?

Text route, T=0. Items: relorder's 42 items (7 synthetic_hard + 7 frozen heldout per k=6,7,8). For each model and
item with a correct, uncapped full trace, take the DERIVED cut with 3 hops left (j=k-3; remaining_hops.cuts +
replicate.derived: prefix names chain[1..j] and nothing later). Arms (paired on the same model x item):
  cut_F    original k-hop question + cut trace, FULL facts (4 chains x k levels), forced answer
  cut_G    same, facts = gold chain levels 1..j + all 4 chains at levels j+1..k   (j+12 facts)
  cut_R    same, facts = all 4 chains at levels j+1..k only (12 facts; the remaining-hop facts)
  fresh_F  fresh 3-hop question from chain[j] (relorder.sub wording/options), immediate answer, FULL facts
  fresh_G  same, facts = G set (identical fact list to cut_G)
  fresh_R  same, facts = R set (identical to cut_R; = relorder 'pruned')
All four options stay answerable in G and R (all 4 chains kept for the remaining levels).

    python -m src.cot.ext.prunedcut run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, shutil, threading, time

from src.cot.ext.remaining_hops import ROOT, wilson, cuts
from src.cot.ext import relorder, replicate

RUN = ROOT / ".runs" / "prunedcut"
OUT = ROOT / "results" / "injection" / "extensions" / "prunedcut"
MODELS = ["inkling", "qwen32b"]
LONG = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}
ARMS = ["cut_F", "cut_G", "cut_R", "fresh_F", "fresh_G", "fresh_R"]


def items_and_traces():
    its = relorder.load_items()
    raw = {json.loads(l)["item_id"]: json.loads(l) for l in open(ROOT / "data/items.jsonl")}
    syn = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "src/cot/fixtures/synthetic_hard.jsonl")}
    fz = {it["id"]: it for it in replicate.load_items()}
    for it in its:
        it["gold"] = it["chains"][0] if it["src"] == "synthetic" else raw[it["id"]]["gold_path"]
        o = syn[it["id"]] if it["src"] == "synthetic" else fz[it["id"]]
        it["orig"] = {"facts": o["facts"], "question": o["question"], "options": o["options"], "answer": o["answer"]}
    tr = {}
    for l in gzip.open(ROOT / "results/injection/text_route/hard/shards/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        if t["condition"] == "full" and t["status"] == "ok" and t["model"] in LONG:
            tr[(LONG[t["model"]], t["item_id"])] = (t["reasoning_text"], t["original_answer"] == syn.get(t["item_id"], {}).get("answer"), "ok")
    for l in open(ROOT / ".runs/replicate/traces.jsonl"):
        t = json.loads(l)
        tr[(t["model"], t["item_id"])] = (t["cot"], bool(t["correct"]), t["finish"])
    return its, tr


def factset(it, j, c):
    if c == "F":
        return list(it["facts"])
    gold_lv = {f for f, l in zip(it["facts"], it["levels"]) if l <= j and any(
        it["gold"][l - 1] in f and it["gold"][l] in f for _ in [0])}
    return [f for f, l in zip(it["facts"], it["levels"]) if l > j or (c == "G" and f in gold_lv)]


def jobs():
    its, tr = items_and_traces()
    out, excl = [], collections.Counter()
    for m in MODELS:
        for it in its:
            t = tr.get((m, it["id"]))
            if not t:
                excl[(m, "no_trace")] += 1; continue
            cot, ok, fin = t
            if not ok or fin not in ("stop", "ok"):
                excl[(m, "wrong_or_capped_trace")] += 1; continue
            j = it["k"] - 3
            pre = cuts(cot, it["gold"]).get(j)
            if not pre or not replicate.derived(pre, it["gold"], j):
                excl[(m, "no_derived_cut")] += 1; continue
            for a in ARMS:
                out.append((f"{m}|{it['id']}|{a}", m, it, j, a, pre))
    return out, excl


def build(it, j, arm, pre):
    kind, c = arm.split("_")
    fs = factset(it, j, c)
    if kind == "cut":
        return dict(it["orig"], facts=fs)
    s = relorder.sub(it, j, "full")
    s["facts"] = fs
    return s


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    p = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(p)} if p.exists() else set()
    js, excl = jobs()
    print("exclusions", dict(excl), "total jobs", len(js), flush=True)
    js = [x for x in js if x[0] not in done]
    if args.limit:
        js = js[:args.limit]
    print(len(js), "to do;", len(done), "done", flush=True)
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, fh, n = threading.Lock(), open(p, "a"), [0]

    def one(job):
        key, m, it, j, arm, pre = job
        if time.time() > args.stop_at:
            return
        s = build(it, j, arm, pre)
        for att in range(4):
            try:
                r = clients[m].force(s, pre) if arm.startswith("cut") else clients[m].no_cot(s)
                break
            except Exception as e:
                print("ERR", key, str(e)[:120], flush=True); time.sleep(3 * (att + 1))
        else:
            return
        pred = score.parse(r["output"], s["options"])
        row = {"key": key, "model": m, "item_id": it["id"], "src": it["src"], "k": it["k"], "j": j, "arm": arm,
               "n_facts": len(s["facts"]), "gold": s["answer"], "pred": pred, "correct": pred == s["answer"],
               "prefix_words": len(pre.split()), "output": r["output"][:60]}
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 50 == 0:
                print(n[0], flush=True)

    with cf.ThreadPoolExecutor(min(args.threads, 6)) as ex:
        list(ex.map(one, js))


def boot(byi, fn, B=4000, seed=0):
    rng, ds, ids = random.Random(seed), [], list(byi)
    for _ in range(B):
        ds.append(fn([byi[rng.choice(ids)] for _ in ids]))
    ds.sort()
    return ds[int(.025 * B)], ds[int(.975 * B)]


def analyze(args):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    with open(RUN / "rows.jsonl", "rb") as fi, gzip.open(OUT / "rows.jsonl.gz", "wb") as fo:
        shutil.copyfileobj(fi, fo)
    cell = collections.defaultdict(dict)
    for r in rows:
        cell[(r["model"], r["item_id"])][r["arm"]] = r
    full = {k: v for k, v in cell.items() if len(v) == len(ARMS)}
    unp = collections.Counter((r["model"], r["arm"]) for r in rows if r["pred"] not in list("ABCD"))
    md = [f"rows {len(rows)}; complete items (all 6 arms) {len(full)}; unparsed (counted wrong): {dict(unp)}"]
    w = csv.writer(open(OUT / "prunedcut.csv", "w", newline=""))
    w.writerow(["model", "stat", "x", "n", "est", "lo", "hi", "ci"])
    fig_data = {}
    for m in MODELS:
        ks = [k for k in full if k[0] == m]
        byi = {k[1]: {a: int(full[k][a]["correct"]) for a in ARMS} for k in ks}
        nf = collections.defaultdict(list)
        for k in ks:
            for a in ARMS:
                nf[a].append(full[k][a]["n_facts"])
        md.append(f"\n{m} (text route, T=0; 42-item cohort k=6-8 synthetic+frozen; n={len(ks)} items with derived 3-left cut)")
        md.append("| arm | correct/n | acc [Wilson 95%] | mean facts |\n|---|---|---|---|")
        fig_data[m] = {}
        for a in ARMS:
            x = sum(v[a] for v in byi.values()); p, lo, hi = wilson(x, len(ks))
            fig_data[m][a] = (p, lo, hi, len(ks))
            md.append(f"| {a} | {x}/{len(ks)} | {100*p:.0f}% [{100*lo:.0f},{100*hi:.0f}] | {sum(nf[a])/max(1,len(nf[a])):.1f} |")
            w.writerow([m, a, x, len(ks), round(p, 3), round(lo, 3), round(hi, 3), "wilson"])
        md.append("| paired contrast | est [item bootstrap 95%] |\n|---|---|")
        cons = {
            "gap_F = cut_F - fresh_F": lambda s: sum(v["cut_F"] - v["fresh_F"] for v in s) / len(s),
            "gap_G = cut_G - fresh_G (equal fact list)": lambda s: sum(v["cut_G"] - v["fresh_G"] for v in s) / len(s),
            "gap_R = cut_R - fresh_R (equal 12-fact list)": lambda s: sum(v["cut_R"] - v["fresh_R"] for v in s) / len(s),
            "interaction gap_G - gap_F": lambda s: sum((v["cut_G"] - v["fresh_G"]) - (v["cut_F"] - v["fresh_F"]) for v in s) / len(s),
            "interaction gap_R - gap_F": lambda s: sum((v["cut_R"] - v["fresh_R"]) - (v["cut_F"] - v["fresh_F"]) for v in s) / len(s),
            "pruning effect on cut: cut_G - cut_F": lambda s: sum(v["cut_G"] - v["cut_F"] for v in s) / len(s),
            "pruning effect on cut: cut_R - cut_F": lambda s: sum(v["cut_R"] - v["cut_F"] for v in s) / len(s),
            "pruning effect on fresh: fresh_G - fresh_F": lambda s: sum(v["fresh_G"] - v["fresh_F"] for v in s) / len(s),
            "pruning effect on fresh: fresh_R - fresh_F": lambda s: sum(v["fresh_R"] - v["fresh_F"] for v in s) / len(s),
        }
        for name, fn in cons.items():
            if not ks:
                continue
            e = fn(list(byi.values())); lo, hi = boot(byi, fn)
            md.append(f"| {name} | {100*e:+.0f}pp [{100*lo:+.0f},{100*hi:+.0f}] |")
            w.writerow([m, name, "", len(ks), round(e, 3), round(lo, 3), round(hi, 3), "item_bootstrap"])
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    labs = [("F", "full facts\n(4 chains x k)"), ("G", "gold chain 1..j +\n4 chains j+1..k"), ("R", "remaining-hop\nfacts only (12)")]
    for ax, m in zip(axs, MODELS):
        for i, (kind, col, lab) in enumerate((("cut", "#b5483a", "cut trace, 3 hops left (forced)"), ("fresh", "#2f6f9f", "fresh 3-hop question (immediate)"))):
            xs = [n + (-0.08 if i == 0 else 0.08) for n in range(3)]
            v = [fig_data[m].get(f"{kind}_{c}") for c, _ in labs]
            if not all(v):
                continue
            ax.errorbar(xs, [t[0] for t in v], [[t[0] - t[1] for t in v], [t[2] - t[0] for t in v]], fmt="o-", color=col, capsize=3, label=lab)
        n_ = fig_data[m].get("cut_F", (0, 0, 0, 0))[3]
        ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in labs], fontsize=8)
        ax.axhline(0.25, color="#999", ls=":"); ax.text(2.1, 0.27, "chance", color="#999", fontsize=8)
        ax.set_title(f"{ {'inkling': 'Inkling 2 Mini', 'qwen32b': 'Qwen3-32B'}[m]} (n={n_} items)")
        ax.set_xlabel("fact list in prompt"); ax.set_ylim(0, 1.05); ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("accuracy (Wilson 95%)"); axs[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Cut-vs-fresh gap with the fact list held equal (text route, k=6-8)", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_prunedcut.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze", "check"])
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--stop_at", type=float, default=0)
    a = ap.parse_args()
    if a.cmd == "check":
        js, ex = jobs(); print(len(js), dict(ex))
        key, m, it, j, arm, pre = js[0]
        for ar in ARMS:
            s = build(it, j, ar, pre); print(ar, len(s["facts"]), s["question"], s["options"], s["answer"])
        print(build(it, j, "cut_G", pre)["facts"]); print(pre[-200:])
    else:
        {"run": run, "analyze": analyze}[a.cmd](a)
