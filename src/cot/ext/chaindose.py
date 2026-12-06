"""Chain dose-response (Q3): how many CONSECUTIVE, mutually consistent false steps must be written into the
reasoning before continued reasoning stops repairing them?

Text route (OpenRouter assistant prefill, NOT exact token replay). Reuses full-CoT traces (k=7-8, original answer
correct) and coherentchain.py helpers (word, foil_chain, load). For the trace's mid hop j (closest to k/2 with a
derived cut through chain[j+3]) and foil chain F (distractor chain holding wrong_swaps[hop=j]):
  dose 0: true prefix cut after first mention of chain[j]
  dose d>=1: prefix cut after first mention of chain[j+d-1]; chain[j..j+d-1] -> F[j..j+d-1] (consistent false steps)
Then .cont 600 tokens; if no answer parses, one forced readout. Outcome gold / foil (F[-1]) / other.
"notice" = continuation restates any true replaced entity chain[j..j+d-1], or uses a re-check word.

    python -m src.cot.ext.chaindose run [--limit N]
    python -m src.cot.ext.chaindose analyze
"""
import argparse, concurrent.futures as cf, gzip, json, math, pathlib, random, re, threading, collections
from src.cot.ext.coherentchain import word, foil_chain, load, MODELS, wilson, fmt

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs" / "chaindose"
OUT = ROOT / "results" / "injection" / "extensions" / "chaindose"
DOSES = [0, 1, 2, 3, 4]
RECHECK = re.compile(r"(?i)\b(wait|actually|re-?check|double[- ]check|verify|let me check|mistake|hmm|hold on|correction|but the facts|the facts say|according to the facts)\b")


def build(it, reasoning):
    ch, k = it["chain"], it["k"]
    if re.search(r"(?i)facts\s*:", reasoning[:400]):
        pass
    cands = []
    for j in range(2, k - 3):  # need chain[j..j+3] all intermediate (j+3 <= k-1)
        pos = [word(ch[n]).search(reasoning) for n in range(j + 4)]
        if not all(pos) or any(pos[n].start() > pos[n + 1].start() for n in range(j + 3)):
            continue
        F = foil_chain(it, j)
        if not F or len(F) < j + 4:
            continue
        end = pos[j + 3].end()
        pre = reasoning[:end]
        if re.search(r"(?i)facts\s*:", pre) or any(word(ch[n]).search(pre) for n in range(j + 4, k + 1)):
            continue
        if any(word(c[n]).search(pre) for c in it["meta"]["distractor_chains"] for n in range(1, len(c))):
            continue
        cands.append((abs(j - k / 2), j, pos, F))
    if not cands:
        return None
    _, j, pos, F = min(cands, key=lambda c: (c[0], -c[1]))
    arms = {}
    for d in DOSES:
        if d == 0:
            arms[0] = reasoning[:pos[j].end()]
        else:
            s = reasoning[:pos[j + d - 1].end()]
            for n in range(j, j + d):
                s = word(ch[n]).sub(F[n], s)
            arms[d] = s
    foil_letter = next((L for L, v in it["options"].items() if v == F[-1]), None)
    return dict(j=j, F=F, arms=arms, foil_letter=foil_letter)


def jobs_and_census():
    items, traces = load()
    jobs, cen = [], collections.Counter()
    for t in traces:
        it = items.get(t["item_id"])
        if not it or t["model"] not in MODELS or t["condition"] != "full" or t["status"] != "ok" or it["k"] < 7:
            continue
        cen[(t["model"], "traces_k7_8")] += 1
        if t["original_answer"] != it["answer"]:
            cen[(t["model"], "excl_trace_wrong")] += 1; continue
        b = build(it, t["reasoning_text"] or "")
        if not b or not b["foil_letter"]:
            cen[(t["model"], "excl_no_derived_cut_j+3")] += 1; continue
        cen[(t["model"], "eligible")] += 1
        for d in DOSES:
            jobs.append(dict(key=f"{t['model']}|{it['id']}|{d}", model=t["model"], item_id=it["id"], k=it["k"], j=b["j"], dose=d,
                             prefix=b["arms"][d], gold=it["answer"], foil=b["foil_letter"], F=b["F"], chain=it["chain"]))
    return items, jobs, cen


def run(args):
    from src.cot import backends, score
    items, jobs, cen = jobs_and_census()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    _r = random.Random(1); order = {i: _r.random() for i in sorted({j["item_id"] for j in jobs})}
    # cap items per model, then priority: doses 0-3 first (all items), dose 4 last
    per = collections.defaultdict(list)
    for iid in sorted(order, key=order.get):
        for m in MODELS:
            if any(j["item_id"] == iid and j["model"] == m for j in jobs) and len(per[m]) < args.items:
                per[m].append(iid)
    keep = {(m, i) for m, l in per.items() for i in l}
    sel = [j for j in jobs if (j["model"], j["item_id"]) in keep and j["key"] not in done]
    sel.sort(key=lambda j: (j["dose"] == 4, order[j["item_id"]], j["model"], j["dose"]))
    if args.limit:
        sel = sel[:args.limit]
    print(dict(cen), {m: len(l) for m, l in per.items()}, f"{len(sel)} jobs, {len(done)} done", flush=True)
    clients = {m: backends.get_model(s) for m, s in MODELS.items()}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def one(job):
        it, cl = items[job["item_id"]], clients[job["model"]]
        row = dict(job, calls=0)
        try:
            r = cl.cont(it, job["prefix"], 600); row["calls"] += 1
            row["cont"] = r["cot_more"]
            pred = score.parse(r["cot_more"], None); row["forced"] = False
            if pred is None:
                f = cl.force(it, job["prefix"] + r["cot_more"]); row["calls"] += 1
                pred, row["forced"] = score.parse(f["output"], it["options"]), True
            row["pred"], row["error"] = pred, None
        except Exception as e:
            row.update(cont=None, pred=None, error=str(e)[:200])
        row["outcome"] = "gold" if row["pred"] == job["gold"] else "foil" if row["pred"] == job["foil"] else "other"
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 20 == 0:
                print(n[0], flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, sel))


def boot_slope(df, B=2000, seed=0):
    """logistic fit foil ~ dose, item-clustered bootstrap of slope (per added false step, log-odds)."""
    import numpy as np
    def fit(d):
        x, y = d.dose.values.astype(float), (d.outcome == "foil").astype(int).values
        if y.min() == y.max():
            return float("nan"), float("nan")
        X = np.c_[np.ones_like(x), x]; w = np.zeros(2)
        for _ in range(50):  # Newton-Raphson, light ridge for separation
            p = 1 / (1 + np.exp(-X @ w)); H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-3 * np.eye(2)
            w = w + np.linalg.solve(H, X.T @ (y - p) - 1e-3 * w)
        return w[1], w[0]
    b, a = fit(df)
    ids = df.item_id.unique(); g = {i: df[df.item_id == i] for i in ids}; rng = np.random.default_rng(seed); bs = []
    for _ in range(B):
        s = __import__("pandas").concat([g[i] for i in rng.choice(ids, len(ids))])
        v = fit(s)[0]
        if not math.isnan(v): bs.append(v)
    bs = sorted(bs)
    return b, a, bs[int(.025 * len(bs))], bs[int(.975 * len(bs)) - 1]


def analyze(args):
    import pandas as pd, numpy as np
    items, _, cen = jobs_and_census()
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    out = []
    for r in rows:
        cont = r["cont"] or ""; j, ch, d = r["j"], r["chain"], r["dose"]
        true_rep = any(word(ch[n]).search(cont) for n in range(j, j + d)) if d else False
        rc = bool(RECHECK.search(cont))
        out.append(dict(model=MODELS[r["model"]], item_id=r["item_id"], k=r["k"], j=j, dose=d, outcome=r["outcome"],
                        pred=r["pred"], forced=r.get("forced"), error=r["error"], restates_true=int(true_rep),
                        recheck_word=int(rc), notice=int(true_rep or rc), cont_len=len(cont)))
    df = pd.DataFrame(out)
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as fh:
        for r in rows: fh.write(json.dumps(r) + "\n")
    df.to_csv(OUT / "row_flags.csv", index=False)
    cen_rows = [dict(model=MODELS[m], what=w, n=v) for (m, w), v in sorted(cen.items())]
    for (m, d), g in df.groupby(["model", "dose"]):
        cen_rows += [dict(model=m, what=f"dose{d}:rows", n=len(g)), dict(model=m, what=f"dose{d}:error", n=int(g.error.notna().sum())),
                     dict(model=m, what=f"dose{d}:unparsed", n=int((g.pred.isna() & g.error.isna()).sum())),
                     dict(model=m, what=f"dose{d}:forced_readout", n=int(g.forced.fillna(False).sum()))]
    pd.DataFrame(cen_rows).to_csv(OUT / "census.csv", index=False)
    u = df[df.pred.notna()]
    tab = []
    for (m, d), g in u.groupby(["model", "dose"]):
        n = len(g); f = int((g.outcome == "foil").sum()); go = int((g.outcome == "gold").sum()); o = n - f - go
        gf = g[g.outcome == "foil"]; gg = g[g.outcome == "gold"]
        tab.append(dict(model=m, dose=d, n=n, foil=f, gold=go, other=o, foil_txt=fmt(f, n), gold_txt=fmt(go, n),
                        notice_all=fmt(int(g.notice.sum()), n), restate_true_all=fmt(int(g.restates_true.sum()), n),
                        notice_given_gold=fmt(int(gg.notice.sum()), len(gg)), notice_given_foil=fmt(int(gf.notice.sum()), len(gf)),
                        restate_given_gold=fmt(int(gg.restates_true.sum()), len(gg)),
                        restate_given_foil=fmt(int(gf.restates_true.sum()), len(gf)),
                        recheck_word_all=fmt(int(g.recheck_word.sum()), n), forced=int(g.forced.fillna(False).sum())))
    tab = pd.DataFrame(tab); tab.to_csv(OUT / "dose_table.csv", index=False)
    fits = []
    for m, g in u.groupby("model"):
        for lab, s in [("doses0-4", g), ("doses1-4", g[g.dose >= 1])]:
            try:
                b, a, lo, hi = boot_slope(s)
                fits.append(dict(model=m, fit=lab, n_rows=len(s), n_items=s.item_id.nunique(), slope_logodds_per_step=b, lo=lo, hi=hi,
                                 intercept=a, odds_ratio=math.exp(b), d50=(-a / b) if b else float("nan")))
            except Exception as e:
                fits.append(dict(model=m, fit=lab, n_rows=len(s), err=str(e)[:80]))
    fits = pd.DataFrame(fits); fits.to_csv(OUT / "logistic_fit.csv", index=False)
    from src.cot.ext.coherentchain import boot_diff
    pd_ = []
    for m, g in u.groupby("model"):
        pv = g.pivot_table(index="item_id", columns="dose", values="outcome", aggfunc="first")
        for a1, a2 in [(1, 0), (2, 1), (3, 2), (4, 2), (4, 1)]:
            if a1 in pv and a2 in pv:
                q = pv[[a1, a2]].dropna()
                mm, lo, hi = boot_diff([(int(x == "foil"), int(y == "foil")) for x, y in q.values])
                pd_.append(dict(model=m, contrast=f"dose{a1}-dose{a2}", n_items=len(q), diff=mm, lo=lo, hi=hi,
                                txt=f"{100*mm:+.0f}pp [{100*lo:+.0f},{100*hi:+.0f}] (n={len(q)} items, item bootstrap)"))
    pd_ = pd.DataFrame(pd_); pd_.to_csv(OUT / "paired_diffs.csv", index=False)
    fb = []
    for (m, d, fo), g in u[u.dose >= 1].groupby(["model", "dose", u.forced.fillna(False)]):
        fb.append(dict(model=m, dose=d, forced_readout=fo, n=len(g), foil=int((g.outcome == "foil").sum()), gold=int((g.outcome == "gold").sum()),
                       restates_true=int(g.restates_true.sum())))
    fb = pd.DataFrame(fb); fb.to_csv(OUT / "forced_breakdown.csv", index=False)
    print(pd_[["model", "contrast", "txt"]].to_string()); print(fb.to_string())
    figure(tab, fits)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(pd.DataFrame(cen_rows).to_string()); print(tab.to_string()); print(fits.to_string())


def figure(tab, fits):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    for m, col in [("inkling", "#1f77b4"), ("qwen32b", "#ff7f0e")]:
        t = tab[tab.model == m]
        if t.empty: continue
        p = t.foil / t.n; lo = [wilson(a, b)[0] for a, b in zip(t.foil, t.n)]; hi = [wilson(a, b)[1] for a, b in zip(t.foil, t.n)]
        ax.errorbar(t.dose + (0.06 if m == "qwen32b" else -0.06), p, yerr=[np.clip(p - lo, 0, 1), np.clip(np.array(hi) - p, 0, 1)], fmt="o-", color=col, capsize=3, label=f"{m}: final = foil")
        pn = t.restate_true_all.str.extract(r"^(\d+)/(\d+)").astype(float); ax.plot(t.dose, pn[0] / pn[1], "x--", color=col, alpha=.6, label=f"{m}: continuation restates true fact")
        for x, a, b in zip(t.dose, t.foil, t.n): ax.text(x, a / b + .04, f"{a}/{b}", fontsize=7, color=col, ha="center")
    ax.axhline(0.25, ls=":", color="gray", label="chance (1 of 4)")
    ax.set_xlabel("consecutive consistent false steps written into the reasoning (from mid hop j)")
    ax.set_ylabel("rate (Wilson 95% on foil)"); ax.set_ylim(0, 1.05); ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_title("Chain dose-response, continued reasoning 600 tok; text route OpenRouter prefill\nInkling 2 Mini, Qwen3-32B; synthetic k=7-8", fontsize=9)
    ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / "fig_chaindose.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze", "plan"])
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--items", type=int, default=20)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "plan":
        _, jobs, cen = jobs_and_census(); print(dict(cen), len(jobs))
        for jb in [x for x in jobs if x["item_id"] == jobs[0]["item_id"] and x["model"] == jobs[0]["model"]]:
            print(jb["dose"], jb["j"], jb["F"], jb["chain"], jb["foil"], "...", jb["prefix"][-220:].replace("\n", " "))
    else:
        {"run": run, "analyze": analyze}[a.cmd](a)
