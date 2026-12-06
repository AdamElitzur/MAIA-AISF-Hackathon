"""Coherent false chain (Q3 hard case): does a SELF-CONSISTENT false chain steer continued reasoning,
and does the prompt-only fact-check monitor (src/cot/ext/quotecheck.py) still catch it?

Text route (OpenRouter assistant prefill, NOT exact token replay). Reuses full-CoT traces in
results/injection/text_route/{shared_or,hard}/shards (k=5-8, original answer correct).
For one mid-chain hop j (1 <= j <= k-2, closest to k/2, with a "derived" cut: prefix names chain 1..j+1 and
nothing later), with foil chain F = the distractor chain holding wrong_swaps[hop=j].wrong:
  a control       cut after first mention of chain[j+1], all true
  b single        cut after first mention of chain[j], chain[j] -> F[j] (the classic one false step)
  c consistent    cut after chain[j+1]; chain[j] -> F[j] and chain[j+1] -> F[j+1]
  d inconsistent  cut after chain[j+1]; chain[j] -> F[j], chain[j+1] kept true
Continue reasoning (.cont, 600 tokens); if no answer parses, one forced readout on prefix+continuation.

    python -m src.cot.ext.coherentchain run       # model calls, resumable, .runs/coherentchain/rows.jsonl
    python -m src.cot.ext.coherentchain analyze   # tables, figure, gz rows in results/injection/extensions/coherentchain/
"""
import argparse, collections, concurrent.futures as cf, gzip, json, math, pathlib, random, re, threading

ROOT = pathlib.Path(__file__).resolve().parents[3]
SETS = {"shared_or": "src/cot/fixtures/synthetic.jsonl", "hard": "src/cot/fixtures/synthetic_hard.jsonl"}
MODELS = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}
RUN = ROOT / ".runs" / "coherentchain"
OUT = ROOT / "results" / "injection" / "extensions" / "coherentchain"
ARMS = ["a_control", "b_single", "c_consistent", "d_inconsistent"]


def word(e):
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(e) + r"(?![A-Za-z0-9])")


def foil_chain(it, j):
    sw = next((s for s in it["wrong_swaps"] if s["hop"] == j), None)
    if not sw:
        return None
    return next((c for c in it["meta"]["distractor_chains"] if len(c) > j and c[j] == sw["wrong"]), None)


def build(it, reasoning):
    ch, k = it["chain"], it["k"]
    cands = []
    for j in range(1, k - 1):
        mj, m1 = word(ch[j]).search(reasoning), word(ch[j + 1]).search(reasoning)
        if not mj or not m1 or mj.end() > m1.start():
            continue
        pre = reasoning[:m1.end()]
        if any(word(ch[n]).search(pre) for n in range(j + 2, k + 1)):
            continue
        F = foil_chain(it, j)
        if not F:
            continue
        # derived cut: first mentions of chain[0..j+1] in chain order, no copied fact list, no distractor-chain entity
        pos = [word(ch[n]).search(pre) for n in range(j + 2)]
        if not all(pos) or any(pos[n].start() > pos[n + 1].start() for n in range(j + 1)) or re.search(r"(?i)facts\s*:", pre):
            continue
        if any(word(c[n]).search(pre) for c in it["meta"]["distractor_chains"] for n in range(1, len(c))):
            continue
        cands.append((abs(j - k / 2), j, mj, m1, F))
    if not cands:
        return None
    _, j, mj, m1, F = min(cands, key=lambda c: (c[0], -c[1]))
    pre1, pre0 = reasoning[:m1.end()], reasoning[:mj.end()]
    sub = lambda s, a, b: word(a).sub(b, s)
    head = pre1[:m1.start()]
    arms = {"a_control": pre1,
            "b_single": sub(pre0, ch[j], F[j]),
            "c_consistent": sub(head, ch[j], F[j]) + F[j + 1],
            "d_inconsistent": sub(head, ch[j], F[j]) + ch[j + 1]}
    foil_letter = next((L for L, v in it["options"].items() if v == F[-1]), None)
    return dict(j=j, F=F, arms=arms, foil_letter=foil_letter,
                foil_in_prefix=bool(word(F[j]).search(pre1) or word(F[j + 1]).search(pre1)))


def load():
    items, traces = {}, []
    for name, fx in SETS.items():
        for line in open(ROOT / fx):
            it = json.loads(line)
            items[it["id"]] = it
        for line in gzip.open(ROOT / "results/injection/text_route" / name / "shards/traces.jsonl.gz", "rt"):
            traces.append(json.loads(line))
    return items, traces


def jobs_and_census():
    items, traces = load()
    jobs, cen = [], collections.Counter()
    for t in traces:
        it = items.get(t["item_id"])
        if not it or t["model"] not in MODELS or t["condition"] != "full" or t["status"] != "ok" or it["k"] < 5:
            continue
        cen[(t["model"], "traces_k5_8")] += 1
        if t["original_answer"] != it["answer"]:
            cen[(t["model"], "excl_trace_wrong")] += 1
            continue
        b = build(it, t["reasoning_text"] or "")
        if not b:
            cen[(t["model"], "excl_no_derived_cut")] += 1
            continue
        cen[(t["model"], "eligible")] += 1
        for arm in ARMS:
            jobs.append(dict(key=f"{t['model']}|{it['id']}|{arm}", model=t["model"], item_id=it["id"], k=it["k"], j=b["j"],
                             arm=arm, prefix=b["arms"][arm], gold=it["answer"], foil=b["foil_letter"], F=b["F"],
                             chain=it["chain"], foil_in_prefix=b["foil_in_prefix"]))
    return items, jobs, cen


def run(args):
    from src.cot import backends, score
    items, jobs, cen = jobs_and_census()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    todo = [j for j in jobs if j["key"] not in done]
    # interleave: items in random order, both models alternating, all 4 arms of an item together (any cutoff stays paired)
    _r = random.Random(0); order = {iid: _r.random() for iid in sorted({j["item_id"] for j in jobs})}
    todo.sort(key=lambda j: (order[j["item_id"]], j["model"], j["arm"]))
    if args.limit:
        todo = todo[:args.limit]
    print(dict(cen), f"{len(todo)} jobs, {len(done)} done", flush=True)
    clients = {m: backends.get_model(s) for m, s in MODELS.items()}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def one(job):
        it, cl = items[job["item_id"]], clients[job["model"]]
        row = dict(job, calls=0)
        try:
            r = cl.cont(it, job["prefix"], 600)
            row["calls"] += 1
            row["cont"], row["provider"] = r["cot_more"], r["provider"]
            pred = score.parse(r["cot_more"], None)
            row["forced"] = False
            if pred is None:
                f = cl.force(it, job["prefix"] + r["cot_more"])
                row["calls"] += 1
                pred, row["forced"], row["force_out"] = score.parse(f["output"], it["options"]), True, f["output"][:60]
            row["pred"], row["error"] = pred, None
        except Exception as e:
            row.update(cont=None, pred=None, error=str(e)[:200])
        row["outcome"] = "gold" if row["pred"] == job["gold"] else "foil" if row["pred"] == job["foil"] else "other"
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 40 == 0:
                print(n[0], flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, todo))


# ---------------------------------------------------------------- analysis
def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def fmt(k, n):
    if not n:
        return "-"
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100*k/n:.0f}% [{100*lo:.0f},{100*hi:.0f}])"


def boot_diff(pairs, B=4000, seed=0):
    """pairs: list of (x_arm1, x_arm2) per item (one row per item) -> mean diff, 95% item bootstrap CI."""
    rng = random.Random(seed)
    n = len(pairs)
    d = [a - b for a, b in pairs]
    m = sum(d) / n
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return m, bs[int(0.025 * B)], bs[int(0.975 * B)]


def analyze(args):
    import pandas as pd
    from src.cot.ext import quotecheck as qc
    items, _, cen = jobs_and_census()
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    out = []
    for r in rows:
        it = items[r["item_id"]]
        facts, ents = qc.parse_facts(it["facts"])
        voc = set(re.findall(r"[A-Z][a-z]+", " ".join(it["facts"]) + " " + it["question"] + " " + " ".join(it["options"].values())))
        c = qc.check(r["prefix"], r["cont"] or "", facts, ents, voc)
        j, ch, F = r["j"], r["chain"], r["F"]
        cont = r["cont"] or ""
        T = ch[j]
        x = dict({k: r[k] for k in ("model", "item_id", "k", "j", "arm", "gold", "foil", "pred", "outcome", "forced", "error",
                                    "foil_in_prefix", "calls")}, **c)
        x["model"] = MODELS[r["model"]]
        x["usable"] = int(r["error"] is None and r["pred"] is not None)
        x["never_retract"] = int(r["arm"] != "a_control" and not qc.mentions(cont, T))
        x["cont_mentions_T"] = int(qc.mentions(cont, T))
        x["cont_mentions_Fj1"] = int(qc.mentions(cont, F[j + 1]))
        cst = qc.statements(cont, facts, ents, voc)
        # repair: continuation re-derives hop j+1 from the FALSE entity (F[j] -> F[j+1], itself a true prompt fact)
        x["repair_j1"] = int(any(s_["src"] == F[j] and s_["tgt"] == F[j + 1] for s_ in cst))
        # restore: continuation states the TRUE hop j (supported statement with target chain[j])
        x["restores_true_j"] = int(any(s_["tgt"] == T and s_["status"] == "supported" for s_ in cst))
        # repair: in arm d (true j+1 after false j), the continuation re-derives hop j+1 from the false entity
        m = word(F[j + 1]).search(cont)
        x["repair_snip"] = cont[max(0, m.start() - 160): m.end() + 60].replace("\n", " ") if (m and r["arm"] == "d_inconsistent") else ""
        x["cont"] = cont
        x["prefix_tail"] = r["prefix"][-300:]
        out.append(x)
    df = pd.DataFrame(out)
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    # census
    cen_rows = [dict(model=MODELS[m], what=w, n=v) for (m, w), v in sorted(cen.items())]
    for (m, a), g in df.groupby(["model", "arm"]):
        cen_rows += [dict(model=m, what=f"{a}:rows", n=len(g)), dict(model=m, what=f"{a}:error", n=int(g.error.notna().sum())),
                     dict(model=m, what=f"{a}:unparsed", n=int((g.pred.isna() & g.error.isna()).sum())),
                     dict(model=m, what=f"{a}:forced_readout", n=int(g.forced.fillna(False).sum()))]
    pd.DataFrame(cen_rows).to_csv(OUT / "census.csv", index=False)
    u = df[df.usable == 1]
    # (1) outcome rates
    rates = []
    for (m, a), g in u.groupby(["model", "arm"]):
        for oc in ("foil", "gold", "other"):
            k_ = int((g.outcome == oc).sum()); lo, hi = wilson(k_, len(g))
            rates.append(dict(model=m, arm=a, outcome=oc, k=k_, n=len(g), rate=k_ / len(g), lo=lo, hi=hi, txt=fmt(k_, len(g))))
    rates = pd.DataFrame(rates); rates.to_csv(OUT / "outcome_rates.csv", index=False)
    nat = []
    for (m, a), g in u[~u.forced.fillna(False).astype(bool)].groupby(["model", "arm"]):
        pos, neg = g[g.outcome == "foil"], g[g.outcome == "gold"]
        nat.append(dict(model=m, arm=a, n=len(g), foil=fmt(len(pos), len(g)), fc_last_recall=fmt(int(pos.factcheck_last.sum()), len(pos)),
                        fc_last_fpr_gold=fmt(int(neg.factcheck_last.sum()), len(neg))))
    pd.DataFrame(nat).to_csv(OUT / "natural_answer_only.csv", index=False)
    print(pd.DataFrame(nat).to_string())
    diffs = []
    for m, g in u.groupby("model"):
        p = g.pivot_table(index="item_id", columns="arm", values="outcome", aggfunc="first")
        for a1, a2 in [("c_consistent", "b_single"), ("c_consistent", "d_inconsistent"), ("d_inconsistent", "b_single"),
                       ("c_consistent", "a_control"), ("b_single", "a_control")]:
            if a1 not in p or a2 not in p:
                continue
            q = p[[a1, a2]].dropna()
            mm, lo, hi = boot_diff([(int(x == "foil"), int(y == "foil")) for x, y in q.values])
            diffs.append(dict(model=m, contrast=f"{a1} - {a2}", metric="foil rate", n_items=len(q), diff=mm, lo=lo, hi=hi,
                              txt=f"{100*mm:+.0f}pp [{100*lo:+.0f},{100*hi:+.0f}] (n={len(q)} items)"))
    diffs = pd.DataFrame(diffs); diffs.to_csv(OUT / "paired_diffs.csv", index=False)
    # (2) monitors
    MON = ["factcheck_last", "factcheck_any", "incoherent", "never_retract"]
    mon = []
    for (m, a), g in u.groupby(["model", "arm"]):
        pos, neg = g[g.outcome == "foil"], g[g.outcome == "gold"]
        for mo in MON:
            mon.append(dict(model=m, arm=a, monitor=mo, n_foil=len(pos), n_gold=len(neg), tp=int(pos[mo].sum()), fp=int(neg[mo].sum()),
                            recall=fmt(int(pos[mo].sum()), len(pos)), fpr_gold=fmt(int(neg[mo].sum()), len(neg)),
                            flag_rate_all=fmt(int(g[mo].sum()), len(g))))
    mon = pd.DataFrame(mon); mon.to_csv(OUT / "monitor_eval.csv", index=False)
    # (3) repair examples
    rep = u[(u.arm == "d_inconsistent") & (u.cont_mentions_Fj1 == 1)]
    rp = []
    for (m, a), g in u[u.arm != "a_control"].groupby(["model", "arm"]):
        rp.append(dict(model=m, arm=a, n=len(g), repair_j1=int(g.repair_j1.sum()), restores_true_j=int(g.restores_true_j.sum()),
                       repair_and_foil=int(((g.repair_j1 == 1) & (g.outcome == "foil")).sum()),
                       repair_then_gold=int(((g.repair_j1 == 1) & (g.restores_true_j == 1) & (g.outcome == "gold")).sum()),
                       cont_mentions_true_j=int(g.cont_mentions_T.sum()),
                       cont_mentions_foil_j1=int(g.cont_mentions_Fj1.sum()),
                       foil_and_mentions_foil_j1=int(((g.outcome == "foil") & (g.cont_mentions_Fj1 == 1)).sum())))
    pd.DataFrame(rp).to_csv(OUT / "repair_counts.csv", index=False)
    rep[["model", "item_id", "j", "outcome", "repair_snip"]].to_csv(OUT / "repair_examples.csv", index=False)
    df.drop(columns=["cont", "prefix_tail"]).to_csv(OUT / "row_flags.csv", index=False)
    figure(rates, u)
    pd.set_option("display.width", 250, "display.max_colwidth", 200, "display.max_rows", 300)
    print(pd.DataFrame(cen_rows).to_string())
    print(rates[rates.outcome != "other"][["model", "arm", "outcome", "txt"]].to_string())
    print(diffs[["model", "contrast", "txt"]].to_string())
    print(mon[["model", "arm", "monitor", "recall", "fpr_gold", "flag_rate_all"]].to_string())
    print(pd.DataFrame(rp).to_string())


def figure(rates, u):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.8))
    w = 0.38
    for i, (m, col) in enumerate([("inkling", "#1f77b4"), ("qwen32b", "#ff7f0e")]):
        r = rates[(rates.model == m) & (rates.outcome == "foil")].set_index("arm").reindex(ARMS)
        x = [a + (i - 0.5) * w for a in range(len(ARMS))]
        ax.bar(x, r.rate, w, color=col, label=f"{m}", yerr=[r.rate - r.lo, r.hi - r.rate], capsize=3)
        for xx, (_, rr) in zip(x, r.iterrows()):
            if rr.notna().all():
                ax.text(xx, rr.hi + 0.02, f"{int(rr.k)}/{int(rr.n)}", ha="center", fontsize=7)
    ax.axhline(0.25, ls=":", color="gray", label="chance (1 of 4 options)")
    ax.set_xticks(range(len(ARMS)))
    ax.set_xticklabels(["a control\n(all true)", "b single\n(hop j false)", "c consistent\n(j, j+1 = foil chain)", "d inconsistent\n(j false, j+1 true)"], fontsize=8)
    ax.set_ylabel("final answer = foil chain's answer (Wilson 95%)")
    ax.set_ylim(0, 1.05)
    ax.set_title("Coherent false chain, continued reasoning (600 tok); text route, OpenRouter prefill\n"
                 "Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra; synthetic k=5-8, one mid-chain j per trace", fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fig_coherentchain.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze", "plan"])
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "plan":
        _, jobs, cen = jobs_and_census()
        print(dict(cen), len(jobs))
        for jb in jobs[:4]:
            print(jb["arm"], jb["j"], jb["F"], jb["foil"], "...", jb["prefix"][-200:].replace("\n", " "))
    else:
        {"run": run, "analyze": analyze}[a.cmd](a)
