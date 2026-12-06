"""Replication of the two mid-chain contrasts on the team's frozen benchmark (data/items.jsonl).

Held-out k=5-8, first 20 items per k by `order` (80 items), Inkling 2 Mini + Qwen3-32B, text route
(OpenRouter assistant prefill, temperature 0). For each correct, uncapped full-CoT trace and r = 2, 3, 4 hops left
(j = k - r), on the ORIGINAL question unless noted:
  cut         trace cut right after the first mention of chain[j], forced answer. Only "derived" cuts are used:
              the prefix names every chain[1..j] and no chain entity after j.
  fresh       fresh r-hop question starting from chain[j] (same facts and options), immediate answer (no CoT)
  reduce      prefix is one sentence "So far: <desc> is <chain[j]>. So the question reduces to: <fresh q>", forced
  cut_reduce  cut extended to its sentence end + that same sentence, forced
  immediate   full k-hop question, no CoT

    python -m src.cot.ext.replicate run       # resumable; rows in .runs/replicate/
    python -m src.cot.ext.replicate analyze   # tables + figure in results/injection/extensions/replicate/
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, re, shutil, threading

from src.cot.ext.remaining_hops import ROOT, cuts, wilson, word

RUN = ROOT / ".runs" / "replicate"
OUT = ROOT / "results" / "injection" / "extensions" / "replicate"
MODELS = ["inkling", "qwen32b"]
RS = [2, 3, 4]
ARMS = ["cut", "fresh", "reduce", "cut_reduce"]
DESC = [None, "the city where {d} was born", "the country in which {d} is located", "the official language of {d}",
        "the script used to write {d}", "the person who invented {d}", "the academy where {d} studied",
        "the river beside {d}", "the mountain where {d} rises"]
BASE = ["{x}", "the city of {x}", "{x}", "the {x} language", "the {x} script", "{x}", "the {x} academy",
        "the {x} river", "Mount {x}"]
# originals: (correct, n) from results/injection/extensions/{remaining_hops,mechanism}
ORIG = {("inkling", 2, "cut"): (88, 105), ("qwen32b", 2, "cut"): (91, 113),
        ("inkling", 3, "cut"): (65, 105), ("qwen32b", 3, "cut"): (55, 113),
        ("inkling", 4, "cut"): (43, 100), ("qwen32b", 4, "cut"): (38, 113),
        ("inkling", 2, "fresh"): (30, 30), ("qwen32b", 2, "fresh"): (30, 30),   # immediate on 2-hop items
        ("inkling", 3, "fresh"): (105, 105), ("qwen32b", 3, "fresh"): (91, 113),
        ("inkling", 4, "fresh"): (90, 100), ("qwen32b", 4, "fresh"): (57, 113),
        ("inkling", 3, "reduce"): (48, 50), ("qwen32b", 3, "reduce"): (40, 52)}


def describe(start, lo, hi):
    d = start
    for l in range(lo + 1, hi + 1):
        d = DESC[l].format(d=d)
    return d


def sub_q(it, j):
    k = it["k"]
    return f"{'Who' if k == 5 else 'What'} is {describe(BASE[j].format(x=it['chain'][j]), j, k)}?"


def reduction(it, j):
    return ("So far: " + describe(it["chain"][0], 0, j) + " is " + it["chain"][j] +
            ". So the question reduces to: " + sub_q(it, j))


def load_items(per_k=20):
    out = []
    rows = sorted((json.loads(l) for l in open(ROOT / "data" / "items.jsonl")), key=lambda r: r["order"])
    cnt = collections.Counter()
    for r in rows:
        k = r["hop_count"]
        if r["split"] != "heldout" or not 5 <= k <= 8 or cnt[k] >= per_k:
            continue
        cnt[k] += 1
        it = {"id": r["item_id"], "k": k, "facts": r["facts"], "question": r["query"], "options": r["options"],
              "answer": r["gold"], "chain": r["gold_path"]}
        assert sub_q(it, 0) == r["query"], (sub_q(it, 0), r["query"])      # templates match Adam's wording
        out.append(it)
    return out


def sentence_cut(reasoning, chain, j, mid):
    m = re.compile(r"[.!?](?=\s|$)|\n").search(reasoning, len(mid))
    pre = reasoning[:m.end() if m else len(reasoning)].rstrip()
    if any(word(chain[n]).search(pre) for n in range(j + 1, len(chain))):
        return mid + "."
    return pre


def derived(prefix, chain, j):
    return all(word(chain[n]).search(prefix) for n in range(1, j + 1))


def read(name):
    p, d = RUN / name, {}
    if p.exists():
        for l in open(p):
            r = json.loads(l); d[r["key"]] = r
    return d


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    items = load_items()
    traces, rows = read("traces.jsonl"), read("rows.jsonl")
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, ft, fr, n = threading.Lock(), open(RUN / "traces.jsonl", "a"), open(RUN / "rows.jsonl", "a"), [0]

    def emit(fh, row):
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 50 == 0:
                print(n[0], "rows", flush=True)

    def arm(m, it, j, cond, prefix=None):
        key = f"{m}|{it['id']}|{j}|{cond}"
        if key in rows:
            return
        cl = clients[m]
        if cond == "immediate":
            r = cl.no_cot(it)
        elif cond == "fresh":
            r = cl.no_cot(dict(it, question=sub_q(it, j)))
        else:
            r = cl.force(it, prefix)
        pred = score.parse(r["output"], it["options"])
        emit(fr, {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "j": j, "remaining": it["k"] - j,
                  "cond": cond, "gold": it["answer"], "pred": pred, "correct": pred == it["answer"],
                  "output": r["output"][:80], "prefix_tail": (prefix or "")[-200:],
                  "prefix_words": len((prefix or "").split())})

    def free(job):                       # arms that need no trace
        m, it, j, cond = job
        try:
            arm(m, it, j, cond, reduction(it, j) if cond == "reduce" else None)
        except Exception as e:
            print("ERR", m, it["id"], j, cond, str(e)[:150], flush=True)

    def traced(job):
        m, it = job
        key = f"{m}|{it['id']}"
        try:
            t = traces.get(key)
            if not t:
                r = clients[m]._chat([{"role": "user", "content": backends.prompt_text(it, "cot")}], True, 12000)
                pred = score.parse(r["text"], it["options"])
                t = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "cot": r["reasoning"],
                     "output": r["text"], "finish": r["finish"], "pred": pred, "correct": pred == it["answer"],
                     "cot_words": len(r["reasoning"].split())}
                emit(ft, t)
            if not t["correct"] or t["finish"] == "length" or not t["cot"]:
                return
            c = cuts(t["cot"], it["chain"])
            for r_ in RS:
                j = it["k"] - r_
                if j in c and derived(c[j], it["chain"], j):
                    for cond, prefix in (("cut", c[j]),
                                         ("cut_reduce", sentence_cut(t["cot"], it["chain"], j, c[j]) + "\n\n" +
                                          reduction(it, j))):
                        try:
                            arm(m, it, j, cond, prefix)
                        except Exception as e:
                            print("ERR", key, j, cond, str(e)[:150], flush=True)
        except Exception as e:
            print("ERR trace", key, str(e)[:150], flush=True)

    tj = [(m, it) for it in items for m in MODELS]
    fj = [(m, it, 0, "immediate") for it in items for m in MODELS]
    fj += [(m, it, it["k"] - r_, c) for r_ in (3, 4, 2) for c in ("fresh", "reduce") for it in items for m in MODELS]
    if args.limit:
        tj, fj = tj[:args.limit], fj[:args.limit]
    print(len(tj), "trace jobs,", len(fj), "free jobs;", len(traces), "traces and", len(rows), "rows done", flush=True)
    with cf.ThreadPoolExecutor(args.threads) as ex:
        fs = [ex.submit(traced, j) for j in tj] + [ex.submit(free, j) for j in fj]
        cf.wait(fs)
    print("finished", n[0], flush=True)


def boot(pairs, B=5000, seed=0):
    """Paired item bootstrap CI for mean(a - b); pairs: list of per-item lists of (a, b)."""
    rng, ds = random.Random(seed), []
    for _ in range(B):
        s = [x for _ in pairs for x in rng.choice(pairs)]
        ds.append(sum(a - b for a, b in s) / len(s))
    ds.sort()
    return ds[int(.025 * B)], ds[int(.975 * B)]


def analyze(args):
    import gzip as _gz  # clean clone: rebuild .runs from the committed gzipped rows
    if not RUN.exists():
        RUN.mkdir(parents=True)
        for p in OUT.glob("*.jsonl.gz"):
            (RUN / p.name[:-3]).write_bytes(_gz.open(p).read())
    OUT.mkdir(parents=True, exist_ok=True)
    traces, rows = read("traces.jsonl"), read("rows.jsonl")
    for name in ("traces.jsonl", "rows.jsonl"):
        with open(RUN / name, "rb") as fi, gzip.open(OUT / (name + ".gz"), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    items = {it["id"]: it for it in load_items()}
    pct = lambda x, n: f"{x}/{n} ({100 * x / n:.0f}%)" if n else "0/0"
    md = []
    # --- traces
    w = csv.writer(open(OUT / "traces_summary.csv", "w", newline=""))
    w.writerow(["model", "k", "traces", "capped", "wrong_uncapped", "usable", "median_cot_words"])
    md.append("| model | traces | hit 12k cap | wrong | usable | usable by k=5/6/7/8 |\n|---|---|---|---|---|---|")
    for m in MODELS:
        tot = [0, 0, 0, 0]; byk = []
        for k in range(5, 9):
            ts = [t for t in traces.values() if t["model"] == m and t["k"] == k]
            cap = sum(t["finish"] == "length" for t in ts)
            wrong = sum(t["finish"] != "length" and not t["correct"] for t in ts)
            ok = sum(t["finish"] != "length" and t["correct"] and bool(t["cot"]) for t in ts)
            ws = sorted(t["cot_words"] for t in ts)
            w.writerow([m, k, len(ts), cap, wrong, ok, ws[len(ws) // 2] if ws else ""])
            tot = [a + b for a, b in zip(tot, [len(ts), cap, wrong, ok])]; byk.append(str(ok))
        md.append(f"| {m} | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} | {'/'.join(byk)} |")
    # --- immediate by k (full question) and all-item fresh
    w = csv.writer(open(OUT / "immediate_by_k.csv", "w", newline=""))
    w.writerow(["model", "hops", "source", "correct", "n", "acc", "ci_lo", "ci_hi"])
    imm = {}
    for m in MODELS:
        for h in range(2, 9):
            for src, sel in (("full_question", lambda r: r["cond"] == "immediate" and r["k"] == h),
                             ("fresh_sub_all_items", lambda r: r["cond"] == "fresh" and r["remaining"] == h)):
                rs = [r for r in rows.values() if r["model"] == m and sel(r)]
                if rs:
                    x, n_ = sum(r["correct"] for r in rs), len(rs)
                    imm[(m, h, src)] = (x, n_)
                    w.writerow([m, h, src, x, n_] + [round(v, 3) for v in wilson(x, n_)])
    # --- main: paired cells = (model, item, r) with a derived cut row
    cell = collections.defaultdict(dict)
    for r in rows.values():
        if r["cond"] in ARMS:
            cell[(r["model"], r["item_id"], r["remaining"])][r["cond"]] = r
    w = csv.writer(open(OUT / "by_condition.csv", "w", newline=""))
    w.writerow(["model", "remaining", "condition", "correct", "n", "acc", "ci_lo", "ci_hi", "unparsed",
                "diff_vs_cut", "diff_lo", "diff_hi", "orig_correct", "orig_n", "orig_acc"])
    tab = {}
    for m in MODELS:
        for rem in RS + ["3-4"]:
            sel = {k_: v for k_, v in cell.items() if k_[0] == m and "cut" in v and
                   (k_[2] == rem or (rem == "3-4" and k_[2] in (3, 4)))}
            for c in ARMS:
                ks = [k_ for k_, v in sel.items() if c in v]
                if not ks:
                    continue
                x, n_ = sum(sel[k_][c]["correct"] for k_ in ks), len(ks)
                unp = sum(sel[k_][c]["pred"] not in list("ABCD") for k_ in ks)
                if c != "cut":
                    byi = collections.defaultdict(list)
                    for k_ in ks:
                        byi[k_[1]].append((int(sel[k_][c]["correct"]), int(sel[k_]["cut"]["correct"])))
                    pairs = list(byi.values())
                    d = sum(a - b for p in pairs for a, b in p) / n_
                    lo, hi = boot(pairs)
                else:
                    d = lo = hi = float("nan")
                o = ORIG.get((m, rem, c), ("", ""))
                if rem == "3-4" and (m, 3, c) in ORIG and (m, 4, c) in ORIG:
                    o = tuple(a + b for a, b in zip(ORIG[(m, 3, c)], ORIG[(m, 4, c)]))
                tab[(m, rem, c)] = (x, n_, d, lo, hi, unp, o)
                w.writerow([m, rem, c, x, n_] + [round(v, 3) for v in wilson(x, n_)] + [unp] +
                           [round(v, 3) for v in (d, lo, hi)] + list(o) + [round(o[0] / o[1], 3) if o[0] != "" else ""])
    md.append("\n| model | hops left | cut + forced | fresh sub-q, immediate | reduction sentence only | cut + reduction |"
              " fresh - cut [95% CI] | reduce - cut [95% CI] |\n|---|---|---|---|---|---|---|---|")
    for m in MODELS:
        for rem in RS + ["3-4"]:
            if (m, rem, "cut") not in tab:
                continue
            f = lambda c: (lambda t: f"{t[0]}/{t[1]} ({100 * t[0] / t[1]:.0f}%; "
                           f"{100 * wilson(t[0], t[1])[1]:.0f}-{100 * wilson(t[0], t[1])[2]:.0f})")(tab[(m, rem, c)]) \
                if (m, rem, c) in tab else "-"
            g = lambda c: (lambda t: f"{100 * t[2]:+.0f}pp [{100 * t[3]:+.0f}, {100 * t[4]:+.0f}]")(tab[(m, rem, c)]) \
                if (m, rem, c) in tab else "-"
            md.append(f"| {m} | {rem} | {f('cut')} | {f('fresh')} | {f('reduce')} | {f('cut_reduce')} | {g('fresh')} | {g('reduce')} |")
    md.append("\n| model | hops left | arm | original (synthetic fixtures) | replication (frozen benchmark) |\n|---|---|---|---|---|")
    for (m, rem, c), o in sorted(ORIG.items()):
        if (m, rem, c) in tab:
            t = tab[(m, rem, c)]
            md.append(f"| {m} | {rem} | {c} | {pct(*o)} | {pct(t[0], t[1])} |")
    md.append("\n| model | immediate, full question k=5/6/7/8 | fresh sub-q on all 80 items, r=2/3/4 |\n|---|---|---|")
    for m in MODELS:
        a = " / ".join(pct(*imm.get((m, h, "full_question"), (0, 0))) for h in range(5, 9))
        b = " / ".join(pct(*imm.get((m, h, "fresh_sub_all_items"), (0, 0))) for h in RS)
        md.append(f"| {m} | {a} | {b} |")
    # unparsed + excluded cuts
    nd = collections.Counter()
    for t in traces.values():
        it = items[t["item_id"]]
        if t["correct"] and t["finish"] != "length" and t["cot"]:
            c = cuts(t["cot"], it["chain"])
            for r_ in RS:
                j = it["k"] - r_
                nd[(t["model"], "usable_cells")] += 1
                nd[(t["model"], "no_cut" if j not in c else "derived" if derived(c[j], it["chain"], j) else "not_derived")] += 1
    md.append("\nCut availability (usable trace x hops-left cells): " + "; ".join(
        f"{m}: {nd[(m, 'derived')]} derived, {nd[(m, 'not_derived')]} not derived (dropped), {nd[(m, 'no_cut')]} no clean cut"
        f" of {nd[(m, 'usable_cells')]}" for m in MODELS))
    md.append("Unparsed forced answers (counted wrong): " + "; ".join(
        f"{m} r={rem} {c}: {t[5]}/{t[1]}" for (m, rem, c), t in sorted(tab.items(), key=str) if t[5] and rem != "3-4") or
        "Unparsed forced answers: none")
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    # --- figure
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"cut": "#b5483a", "fresh": "#2f6f9f", "reduce": "#5a9a5a", "cut_reduce": "#a9c9a4"}
    lab = {"cut": "CoT cut after hop j, forced answer", "fresh": "fresh sub-question from hop-j entity, immediate",
           "reduce": "one reduction sentence, forced", "cut_reduce": "cut + reduction sentence, forced (most replies unparsed)"}
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, m in zip(axs, MODELS):
        for i, c in enumerate(ARMS):
            for xi, rem in enumerate(RS):
                if (m, rem, c) not in tab:
                    continue
                x, n_ = tab[(m, rem, c)][:2]; p, lo, hi = wilson(x, n_); xp = xi + (i - 1.5) * 0.2
                ax.bar(xp, p, 0.19, color=col[c], label=lab[c] if xi == 0 else None)
                ax.errorbar(xp, p, [[p - lo], [hi - p]], color="#333", lw=1, capsize=2)
                ax.text(xp, 0.02, f"{x}/{n_}", ha="center", va="bottom", rotation=90, fontsize=7, color="white")
                if (m, rem, c) in ORIG:
                    o = ORIG[(m, rem, c)]
                    ax.plot(xp, o[0] / o[1], "D", mfc="white", mec="black", ms=5,
                            label="original result (synthetic fixtures)" if (xi, i) == (1, 0) else None, zorder=5)
        ax.axhline(0.25, color="#999", ls=":", lw=1)
        ax.set_xticks(range(len(RS))); ax.set_xticklabels([f"{r_} hops left" for r_ in RS])
        ax.set_title({"inkling": "Inkling 2 Mini", "qwen32b": "Qwen3-32B"}[m]); ax.set_ylim(0, 1.05)
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("accuracy (Wilson 95% CI)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.suptitle("Replication on the frozen benchmark (held-out k=5-8): written-then-cut vs fresh vs one reduction sentence",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0.1, 1, 0.96))
    fig.savefig(OUT / "fig_replicate.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"run": run, "analyze": analyze}[a.cmd](a)
