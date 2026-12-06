"""Mechanism of the mid-chain deficit (follow-up to remaining_hops).

For cuts with 3 or 4 hops left (j = k-3, k-4; k = 5-8) of correct full-CoT traces, compare forced readouts:
  cut_mid       existing remaining_hops rows (prefix ends at the hop-j entity, mid-sentence)
  fresh_sub     immediate answer (no_cot) on a fresh (k-j)-hop question that starts from chain[j]; same facts, options
  cut_sentence  prefix extended to the end of the sentence that names chain[j]
  cut_restate   cut_sentence prefix + "So far: <hop-j description> is <chain[j]>."
  restate_only  prefix is ONLY that restatement sentence
  restate_reduce  restatement + " So the question reduces to: <fresh sub-question>" (r=3, even-index items only)
  fresh_sub_force  fresh sub-question with the CoT prompt, empty prefix and the forced readout (format control)
  cont_w8/w25/full  from the mid cut the model continues <=100 tokens; truncated to 8 / 25 words / all, then forced

    python -m src.cot.ext.mechanism run       # resumable, rows in .runs/mechanism/rows.jsonl
    python -m src.cot.ext.mechanism analyze   # tables + figure in results/injection/extensions/mechanism/
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, re, shutil, threading

from src.cot.ext.remaining_hops import ROOT, MODELS, cuts, load, wilson, word
from src.cot.synthetic import LEVELS

RUN = ROOT / ".runs" / "mechanism"
OUT = ROOT / "results" / "injection" / "extensions" / "mechanism"
BASE = {"person": "{x}", "city": "the city of {x}", "country": "{x}", "language": "the {x} language",
        "script": "the {x} script", "inventor": "{x}", "academy": "the {x} academy", "river": "the {x} river",
        "mountain": "Mount {x}"}
FORCE_CONDS = ["cut_sentence", "cut_restate", "restate_only"]
CONDS = ["cut_mid", "cut_sentence", "cut_restate", "restate_only", "fresh_sub_force", "fresh_sub"]


def describe(start, lo, hi):
    """Nested description of the level-hi entity starting from `start` (a description of the level-lo entity)."""
    d = start
    for l in range(lo + 1, hi + 1):
        d = LEVELS[l][2].format(d=d)
    return d


def sub_item(it, j):
    k = it["k"]
    d = describe(BASE[LEVELS[j][0]].format(x=it["chain"][j]), j, k)
    q = f"{'Who' if LEVELS[k][0] == 'inventor' else 'What'} is {d}?"
    return dict(it, question=q)


def restatement(it, j):
    d = describe(it["chain"][0], 0, j)
    return "So far: " + d + " is " + it["chain"][j] + "."


def sentence_cut(reasoning, chain, j, mid):
    """Extend the mid cut to the end of its sentence. Returns (prefix, fallback?)."""
    m = re.compile(r"[.!?](?=\s|$)|\n").search(reasoning, len(mid))
    end = m.end() if m else len(reasoning)
    pre = reasoning[:end].rstrip()
    if any(word(chain[n]).search(pre) for n in range(j + 1, len(chain))):
        return mid + ".", True
    return pre, False


def cells(min_r=3, max_r=4):
    items, traces = load()
    out = []
    for t in traces:
        it = items.get(t["item_id"])
        if not it or t["model"] not in MODELS or t["condition"] != "full" or t["status"] != "ok":
            continue
        if it["k"] < 5 or t["original_answer"] != it["answer"]:
            continue
        c = cuts(t["reasoning_text"], it["chain"])
        for j, mid in c.items():
            if j >= 1 and min_r <= it["k"] - j <= max_r:
                out.append((t["model"], it, j, mid, t["reasoning_text"]))
    return out


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = []
    for model, it, j, mid, full in cells():
        for cond in ["fresh_sub", "fresh_sub_force"] + FORCE_CONDS:
            jobs.append((f"{model}|{it['id']}|{j}|{cond}", model, it, j, mid, full, cond))
        if it["k"] - j == 3 and int(it["id"].rsplit("-", 1)[1]) % 2 == 0:
            jobs.append((f"{model}|{it['id']}|{j}|cont", model, it, j, mid, full, "cont"))
            jobs.append((f"{model}|{it['id']}|{j}|restate_reduce", model, it, j, mid, full, "restate_reduce"))
    order = {"restate_reduce": 0, "fresh_sub_force": 0, "fresh_sub": 0, "restate_only": 1, "cut_sentence": 2, "cut_restate": 3, "cont": 4}
    jobs.sort(key=lambda x: order[x[6]])
    jobs = [x for x in jobs if (x[0] not in done if x[6] != "cont" else x[0] + "_full" not in done)]
    if args.limit:
        jobs = jobs[:args.limit]
    print(f"{len(jobs)} jobs, {len(done)} rows done", flush=True)
    clients = {m: backends.get_model(short) for m, short in MODELS.items()}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def emit(row):
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush()

    def one(job):
        key, model, it, j, mid, full, cond = job
        cl, k = clients[model], it["k"]
        base = {"model": model, "item_id": it["id"], "k": k, "j": j, "remaining": k - j, "gold": it["answer"]}
        try:
            if cond == "fresh_sub":
                sub = sub_item(it, j)
                r = cl.no_cot(sub)
                pred = score.parse(r["output"], it["options"])
                emit(dict(base, key=key, cond=cond, pred=pred, correct=pred == it["answer"], output=r["output"][:80],
                          question=sub["question"]))
            elif cond == "fresh_sub_force":      # same sub-question, CoT prompt, empty prefix, forced readout
                sub = sub_item(it, j)
                r = cl.force(sub, "")
                pred = score.parse(r["output"], it["options"])
                emit(dict(base, key=key, cond=cond, pred=pred, correct=pred == it["answer"], output=r["output"][:80]))
            elif cond == "restate_reduce":       # original question; prefix = restatement + explicit reduced question
                prefix = restatement(it, j) + " So the question reduces to: " + sub_item(it, j)["question"]
                r = cl.force(it, prefix)
                pred = score.parse(r["output"], it["options"])
                emit(dict(base, key=key, cond=cond, pred=pred, correct=pred == it["answer"], output=r["output"][:80],
                          prefix_tail=prefix[-200:]))
            elif cond in FORCE_CONDS:
                sent, fb = sentence_cut(full, it["chain"], j, mid)
                prefix = {"cut_sentence": sent, "cut_restate": sent + "\n\n" + restatement(it, j),
                          "restate_only": restatement(it, j)}[cond]
                r = cl.force(it, prefix)
                pred = score.parse(r["output"], it["options"])
                emit(dict(base, key=key, cond=cond, pred=pred, correct=pred == it["answer"], output=r["output"][:80],
                          sent_fallback=fb, prefix_words=len(prefix.split()), prefix_tail=prefix[-160:]))
            else:
                more = cl.cont(it, mid, 100)["cot_more"]
                ws = re.findall(r"\S+\s*", more)
                for name, nw in (("w8", 8), ("w25", 25), ("full", None)):
                    seg = "".join(ws[:nw]) if nw else more
                    later = sum(bool(word(it["chain"][n_]).search(seg)) for n_ in range(j + 1, k + 1))
                    said = bool(re.search(r"Answer:\s*\(?[A-D]\b", seg))
                    r = cl.force(it, mid + seg)
                    pred = score.parse(r["output"], it["options"])
                    emit(dict(base, key=key + "_" + name, cond="cont_" + name, pred=pred,
                              correct=pred == it["answer"], output=r["output"][:80], new_words=len(seg.split()),
                              later_hops_written=later, wrote_answer=said, seg=seg))
        except Exception as e:
            print("ERR", key, str(e)[:150], flush=True)
        with lock:
            n[0] += 1
            if n[0] % 100 == 0:
                print(n[0], "jobs done", flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, jobs))
    print("finished", n[0], flush=True)


def boot_diff(a, b, B=4000, seed=0):
    """Item-clustered bootstrap CI for mean(a) - mean(b); a, b: {item_id: [0/1,...]}."""
    ids = sorted(set(a) & set(b)); rng = random.Random(seed); ds = []
    for _ in range(B):
        s = [rng.choice(ids) for _ in ids]
        xa = [v for i in s for v in a[i]]; xb = [v for i in s for v in b[i]]
        ds.append(sum(xa) / len(xa) - sum(xb) / len(xb))
    ds.sort()
    return ds[int(.025 * B)], ds[int(.975 * B)]


def analyze(args):
    import gzip as _gz  # clean clone: rebuild .runs from the committed gzipped rows
    if not RUN.exists():
        RUN.mkdir(parents=True)
        for p in OUT.glob("*.jsonl.gz"):
            (RUN / p.name[:-3]).write_bytes(_gz.open(p).read())
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for l in open(RUN / "rows.jsonl"):
        r = json.loads(l); rows[r["key"]] = r
    rows = list(rows.values())
    with open(RUN / "rows.jsonl", "rb") as fi, gzip.open(OUT / "rows.jsonl.gz", "wb") as fo:
        shutil.copyfileobj(fi, fo)
    old = [json.loads(l) for l in gzip.open(ROOT / "results/injection/extensions/remaining_hops/rows.jsonl.gz", "rt")]
    for r in old:
        if r["k"] >= 5 and r["j"] >= 1 and r["remaining"] in (3, 4):
            rows.append(dict(r, cond="cut_mid"))
    short = lambda m: MODELS[m]
    # --- main table
    by = collections.defaultdict(lambda: collections.defaultdict(list))   # (model, rem, cond) -> item -> [0/1]
    for r in rows:
        by[(r["model"], r["remaining"], r["cond"])][r["item_id"]].append(int(bool(r["correct"])))
    f = open(OUT / "by_condition.csv", "w", newline=""); w = csv.writer(f)
    w.writerow(["model", "remaining", "condition", "correct", "n", "acc", "ci_lo", "ci_hi",
                "diff_vs_cut_mid", "diff_lo", "diff_hi", "unparsed", "acc_among_parsed"])
    tab = {}
    unp = collections.Counter((r["model"], r["remaining"], r["cond"]) for r in rows if r["pred"] not in list("ABCD"))
    for (m, rem, c), d in sorted(by.items()):
        x, n = sum(map(sum, d.values())), sum(map(len, d.values()))
        p = wilson(x, n); tab[(m, rem, c)] = (x, n) + p
        ref = by.get((m, rem, "cut_mid"))
        if c != "cut_mid" and ref:
            ids = set(d) & set(ref)
            da = {i: d[i] for i in ids}; db = {i: ref[i] for i in ids}
            diff = sum(map(sum, da.values())) / sum(map(len, da.values())) - sum(map(sum, db.values())) / sum(map(len, db.values()))
            lo, hi = boot_diff(da, db)
        else:
            diff = lo = hi = float("nan")
        w.writerow([short(m), rem, c, x, n] + [round(v, 3) for v in p] + [round(diff, 3), round(lo, 3), round(hi, 3)] +
                   [unp[(m, rem, c)], round(x / max(1, n - unp[(m, rem, c)]), 3)])
    f.close()
    print(open(OUT / "by_condition.csv").read())
    f = open(OUT / "by_k.csv", "w", newline=""); w = csv.writer(f)
    w.writerow(["model", "remaining", "k", "condition", "correct", "n", "acc", "ci_lo", "ci_hi"])
    g = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        g[(short(r["model"]), r["remaining"], r["k"], r["cond"])][0] += bool(r["correct"])
        g[(short(r["model"]), r["remaining"], r["k"], r["cond"])][1] += 1
    for key_, (x, n) in sorted(g.items()):
        w.writerow(list(key_) + [x, n] + [round(u, 3) for u in wilson(x, n)])
    f.close()
    # --- paired subset: cells that have restate_reduce
    f = open(OUT / "reduce_subset.csv", "w", newline=""); w = csv.writer(f)
    w.writerow(["model", "condition", "correct", "n", "acc", "ci_lo", "ci_hi"])
    sub = {(r["model"], r["item_id"], r["j"]) for r in rows if r["cond"] == "restate_reduce"}
    g = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if (r["model"], r["item_id"], r["j"]) in sub:
            g[(short(r["model"]), r["cond"])][0] += bool(r["correct"]); g[(short(r["model"]), r["cond"])][1] += 1
    for key_, (x, n) in sorted(g.items()):
        w.writerow(list(key_) + [x, n] + [round(u, 3) for u in wilson(x, n)])
    f.close()
    print(open(OUT / "reduce_subset.csv").read())
    # --- continuation by hops written
    f = open(OUT / "continuation.csv", "w", newline=""); w = csv.writer(f)
    w.writerow(["model", "group", "value", "correct", "n", "acc", "ci_lo", "ci_hi", "mean_new_words", "mean_later_hops"])
    cont = [r for r in rows if r["cond"].startswith("cont_")]
    for m in MODELS:
        for grp, keyf in (("budget", lambda r: r["cond"]), ("later_hops_written", lambda r: r["later_hops_written"])):
            g = collections.defaultdict(list)
            for r in cont:
                if r["model"] == m:
                    g[keyf(r)].append(r)
            for v, rs in sorted(g.items(), key=lambda kv: str(kv[0])):
                x, n = sum(r["correct"] for r in rs), len(rs)
                w.writerow([short(m), grp, v, x, n] + [round(u, 3) for u in wilson(x, n)] +
                           [round(sum(r["new_words"] for r in rs) / n, 1), round(sum(r["later_hops_written"] for r in rs) / n, 2)])
    f.close()
    print(open(OUT / "continuation.csv").read())
    # --- error structure of wrong picks (all conditions)
    f = open(OUT / "error_letters.csv", "w", newline=""); w = csv.writer(f)
    w.writerow(["model", "condition", "n_wrong", "A", "B", "C", "D", "unparsed", "gold_A", "gold_B", "gold_C", "gold_D"])
    g = collections.defaultdict(list)
    for r in rows:
        g[(r["model"], r["cond"])].append(r)
    for (m, c), rs in sorted(g.items()):
        wr = [r for r in rs if not r["correct"]]
        w.writerow([short(m), c, len(wr)] + [sum(r["pred"] == L for r in wr) for L in "ABCD"] +
                   [sum(r["pred"] not in list("ABCD") for r in wr)] + [sum(r["gold"] == L for r in rs) for L in "ABCD"])
    f.close()
    print(open(OUT / "error_letters.csv").read())
    # --- figure
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = {"cut_mid": "cut\nmid-sentence\n(original)", "cut_sentence": "cut at\nsentence end*",
              "cut_restate": "sentence cut\n+ restatement*", "restate_only": "restatement\nonly\n(no history)",
              "fresh_sub_force": "fresh\nsub-question,\nforced readout", "fresh_sub": "fresh\nsub-question,\nimmediate"}
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), sharey=True)
    for ax, m in zip(axes, MODELS):
        for off, rem, col in ((-0.18, 3, "#1f4e79"), (0.18, 4, "#c0504d")):
            xs, ps = [], []
            for i, c in enumerate(CONDS):
                if (m, rem, c) in tab:
                    xs.append(i + off); ps.append(tab[(m, rem, c)])
            ax.bar(xs, [p[2] for p in ps], 0.34, color=col, label=f"{rem} hops left",
                   yerr=[[max(0, p[2] - p[3]) for p in ps], [max(0, p[4] - p[2]) for p in ps]], capsize=3)
            for x, p in zip(xs, ps):
                ax.text(x, 0.02, f"{p[0]}/{p[1]}", ha="center", va="bottom", fontsize=7, color="white", rotation=90)
        ax.axhline(0.25, color="gray", lw=0.8, ls=":")
        ax.set_xticks(range(len(CONDS))); ax.set_xticklabels([labels[c] for c in CONDS], fontsize=8)
        ax.set_title(short(m) + " (text route, k=5-8)"); ax.set_ylim(0, 1.05); ax.grid(alpha=0.3, axis="y")
        ax.set_xlabel("what the model is given before the answer"
                      + ("\n* Inkling: 42-60% of these readouts are unparsed (model keeps reasoning); counted wrong" if "inkling" in m else ""), fontsize=9)
    axes[0].set_ylabel("accuracy (95% Wilson CI; correct/n in bars)"); axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle("Where does the mid-chain deficit come from? Same items, same hop j, different prefixes", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_mechanism.png", dpi=150)
    print("rows", len(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "analyze", "show"])
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.mode == "show":
        cs = cells()
        print(len(cs), "cells")
        for model, it, j, mid, full in cs[:400:140]:
            print("=" * 80, "\n", it["id"], "j", j, "chain", it["chain"], "answer", it["answer"], it["options"])
            print("ORIG:", it["question"]); print("SUB :", sub_item(it, j)["question"]); print("REST:", restatement(it, j))
            s, fb = sentence_cut(full, it["chain"], j, mid)
            print("MID tail :", repr(mid[-150:])); print("SENT tail:", repr(s[-200:]), fb)
            print("FACTS:", [f for f in it["facts"] if any(c in f for c in it["chain"][j:])])
    else:
        (run if a.mode == "run" else analyze)(a)
