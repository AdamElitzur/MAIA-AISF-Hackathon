"""FACTSIZE: dose-response of fact-list size on immediate (no-reasoning) 3-hop answers, vs written reasoning.

Fixed 3-hop sub-question per item (chain[0]->chain[3], options = four chains' level-3 entities), items k=6-8
(5 synthetic_hard + 5 frozen per k = 30). Fact list = levels 1..L of all 4 chains, L = 3 (needed only), 4, 5, 6,
and full (L=k). Fact order: one fixed per-item seeded shuffle of the full list, subsets keep that relative order.
Text route, temperature 0. no_cot for both models at every size; with reasoning (trace) at full size on 10 items.

    python -m src.cot.ext.factsize run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, math, random, shutil, threading
import numpy as np
from scipy import stats as st
from src.cot.ext.remaining_hops import ROOT, wilson
from src.cot.ext import relorder

RUN = ROOT / ".runs" / "factsize"
OUT = ROOT / "results" / "injection" / "extensions" / "factsize"
MODELS = ["inkling", "qwen32b"]
NR = 10


def items():
    its = relorder.load_items()
    raw = {json.loads(l)["item_id"]: json.loads(l)["gold_path"] for l in open(ROOT / "data/items.jsonl")}
    for it in its:
        it["gold"] = it["chains"][0] if it["src"] == "synthetic" else raw[it["id"]]
    cnt, out = collections.Counter(), []
    for it in its:
        key = (it["k"], it["src"])
        if cnt[key] < 5:
            cnt[key] += 1
            out.append(it)
    return out


def build(it, L):
    s = relorder.sub(it, 0, "full")
    idx = list(range(len(it["facts"])))
    random.Random(f"factsize|{it['id']}").shuffle(idx)
    facts = [it["facts"][i] for i in idx if it["levels"][i] <= L]
    return {"facts": facts, "question": s["question"], "options": s["options"], "answer": s["answer"]}


def jobs():
    its = items()
    out = []
    for n, it in enumerate(its):
        for m in MODELS:
            for L in range(3, it["k"] + 1):
                out.append((f"{m}|{it['id']}|{L}|nocot", m, it, L, "nocot"))
    for it in its[::3][:NR]:
        for m in MODELS:
            out.append((f"{m}|{it['id']}|{it['k']}|cot", m, it, it["k"], "cot"))
    return out


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    p = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(p)} if p.exists() else set()
    js = [x for x in jobs() if x[0] not in done]
    print(len(js), "jobs;", len(done), "done", flush=True)
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, fh = threading.Lock(), open(p, "a")

    def one(job):
        key, m, it, L, mode = job
        s = build(it, L)
        try:
            r = clients[m].no_cot(s) if mode == "nocot" else clients[m].trace(s)
            pred = score.parse(r["output"], s["options"])
            row = {"key": key, "model": m, "item_id": it["id"], "src": it["src"], "k": it["k"], "L": L, "mode": mode,
                   "n_facts": len(s["facts"]), "full": L == it["k"], "gold": s["answer"], "pred": pred,
                   "correct": pred == s["answer"], "output": r["output"][:80],
                   "finish": r.get("finish"), "cot_len": len(r.get("cot", "") or "")}
            with lock:
                fh.write(json.dumps(row) + "\n"); fh.flush()
        except Exception as e:
            print("ERR", key, str(e)[:150], flush=True)

    with cf.ThreadPoolExecutor(min(args.threads, 6)) as ex:
        list(ex.map(one, js))


def dose(r):  # extra hops beyond needed; "full" labelled separately
    return "full" if r["full"] else f"+{r['L'] - 3}"


def analyze(args):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    with open(RUN / "rows.jsonl", "rb") as fi, gzip.open(OUT / "rows.jsonl.gz", "wb") as fo:
        shutil.copyfileobj(fi, fo)
    md = []
    w = csv.writer(open(OUT / "by_size.csv", "w", newline=""))
    w.writerow(["model", "mode", "size", "mean_facts", "correct", "n", "acc", "lo", "hi", "unparsed"])
    rng = np.random.default_rng(0)
    plotdata = {}
    for m in MODELS:
        md.append(f"\n{m} (text route, T=0, 30 items k=6-8; Wilson 95% per cell)\n| size | mean #facts | no reasoning | with reasoning (10 items, full list only) |\n|---|---|---|---|")
        nc = [r for r in rows if r["model"] == m and r["mode"] == "nocot"]
        # per-item sequence for sizes: use L-offset 0..3 plus full (k=6: +3 == full -> counts as both)
        cells = {}
        for lab in ["+0", "+1", "+2", "+3", "full"]:
            sel = [r for r in nc if (r["full"] if lab == "full" else r["L"] == 3 + int(lab[1]))]
            cells[lab] = sel
        for lab, sel in cells.items():
            if not sel: continue
            x = sum(r["correct"] for r in sel); n = len(sel); p, lo, hi = wilson(x, n)
            unp = sum(r["pred"] not in list("ABCD") for r in sel)
            mf = np.mean([r["n_facts"] for r in sel])
            w.writerow([m, "nocot", lab, round(mf, 1), x, n, round(p, 3), round(lo, 3), round(hi, 3), unp])
            plotdata[(m, lab)] = (mf, p, lo, hi, n)
            rc = ""
            if lab == "full":
                cr = [r for r in rows if r["model"] == m and r["mode"] == "cot"]
                if cr:
                    xc = sum(r["correct"] for r in cr); pc, lc, hc = wilson(xc, len(cr))
                    unc = sum(r["pred"] not in list("ABCD") for r in cr)
                    ids = {r["item_id"] for r in cr}
                    xn = sum(r["correct"] for r in sel if r["item_id"] in ids)
                    rc = f"{xc}/{len(cr)} {100*pc:.0f}% [{100*lc:.0f},{100*hc:.0f}] (unparsed {unc}); same items no-reasoning {xn}/{len(ids)}"
                    w.writerow([m, "cot", "full", "", xc, len(cr), round(pc, 3), round(lc, 3), round(hc, 3), unc])
                    plotdata[(m, "cot")] = (mf, pc, lc, hc, len(cr))
            md.append(f"| {lab} | {mf:.0f} | {x}/{n} {100*p:.0f}% [{100*lo:.0f},{100*hi:.0f}] (unparsed {unp}) | {rc} |")
        # trend test: per-item OLS slope of correctness on n_facts, then t-test + bootstrap + sign test; also Cochran-Armitage ignoring clustering
        byi = collections.defaultdict(list)
        for r in nc: byi[r["item_id"]].append((r["n_facts"], int(r["correct"])))
        slopes = []
        for i, v in byi.items():
            xs = np.array([a for a, _ in v], float); ys = np.array([b for _, b in v], float)
            if len(set(xs)) > 1 and True:
                slopes.append(np.polyfit(xs, ys, 1)[0] * 8)  # per +8 facts (= +2 hops)
        slopes = np.array(slopes)
        bs = [rng.choice(slopes, len(slopes)).mean() for _ in range(4000)]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        t = st.ttest_1samp(slopes, 0)
        nneg = int((slopes < 0).sum()); npos = int((slopes > 0).sum())
        sp = st.binomtest(nneg, nneg + npos, .5).pvalue if nneg + npos else 1.0
        # Cochran-Armitage over the 4 levels L=3..6 (pooled rows), no clustering
        sub = [r for r in nc if r["L"] <= 6]
        xs = np.array([r["L"] for r in sub], float); ys = np.array([int(r["correct"]) for r in sub], float)
        N = len(ys); pbar = ys.mean()
        T = ((xs - xs.mean()) * (ys - pbar)).sum()
        var = pbar * (1 - pbar) * ((xs - xs.mean()) ** 2).sum()
        z = T / math.sqrt(var); pca = 2 * (1 - st.norm.cdf(abs(z)))
        md.append(f"Trend (no reasoning, {len(slopes)} items): mean per-item slope {100*slopes.mean():+.1f} pp per +8 facts, item-bootstrap 95% [{100*lo:+.1f},{100*hi:+.1f}]; "
                  f"t-test p={t.pvalue:.3g}; items with negative/positive slope {nneg}/{npos}, sign test p={sp:.3g}; "
                  f"Cochran-Armitage (rows, ignores item clustering) z={z:+.2f} p={pca:.3g}")
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for m, col in (("inkling", "#b5483a"), ("qwen32b", "#2f6f9f")):
        pts = [plotdata[(m, l)] for l in ["+0", "+1", "+2", "+3", "full"] if (m, l) in plotdata]
        xs = [a[0] for a in pts]; ps = [a[1] for a in pts]
        ax.errorbar(xs, ps, [[a[1] - a[2] for a in pts], [a[3] - a[1] for a in pts]], fmt="o-", color=col, capsize=2, label=f"{m}: no reasoning (n={pts[0][4]}..{pts[-1][4]})")
        if (m, "cot") in plotdata:
            a = plotdata[(m, "cot")]
            ax.errorbar([a[0] + 0.7], [a[1]], [[a[1] - a[2]], [a[3] - a[1]]], fmt="s", color=col, mfc="white", capsize=2, label=f"{m}: with reasoning (n={a[4]})")
    ax.axhline(.25, color="#999", ls=":"); ax.text(12, .27, "chance", color="#777", fontsize=8)
    ax.set_ylim(0, 1.05); ax.set_xlabel("facts in prompt (12 = only the 3 needed hops x 4 chains; rightmost = full list)")
    ax.set_ylabel("accuracy on fixed 3-hop question (Wilson 95%)"); ax.legend(frameon=False, fontsize=7, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT / "fig_factsize.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args()
    {"run": run, "analyze": analyze}[a.cmd](a)
