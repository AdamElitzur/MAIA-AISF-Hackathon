"""Generality of the half-written-chain result on two more models (reuses helpers from replicate.py, unedited).

Held-out k=5-8, first 15 items per k by `order` (60 items). Text route (OpenRouter assistant prefill, T=0).
Arms at r = 3 (and 2) hops left, derived cuts only: cut+forced answer, fresh sub-question immediate,
reduction sentence alone forced; plus immediate full question and full-CoT trace accuracy.

    python -m src.cot.ext.thirdmodel run --models qwen14b qwen35_9b
    python -m src.cot.ext.thirdmodel analyze --models qwen14b qwen35_9b
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, shutil, threading
from src.cot.ext import replicate as R
from src.cot.ext.remaining_hops import ROOT, cuts, wilson

RUN = ROOT / ".runs" / "thirdmodel"
OUT = ROOT / "results" / "injection" / "extensions" / "thirdmodel"
RS = [3, 2]
ARMS = ["cut", "fresh", "reduce"]



def _read(name):
    p, d = RUN / name, {}
    if p.exists():
        for l in open(p):
            r = json.loads(l); d[r["key"]] = r
    return d


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    items = R.load_items(15)
    traces, rows = _read("traces.jsonl"), _read("rows.jsonl")
    clients = {m: backends.get_model(m) for m in args.models}
    lock, ft, fr = threading.Lock(), open(RUN / "traces.jsonl", "a"), open(RUN / "rows.jsonl", "a")
    ncalls = [0]

    def emit(fh, row):
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush()

    def arm(m, it, j, cond, prefix=None):
        key = f"{m}|{it['id']}|{j}|{cond}"
        if key in rows:
            return
        cl = clients[m]
        if cond == "immediate":
            r = cl.no_cot(it)
        elif cond == "fresh":
            r = cl.no_cot(dict(it, question=R.sub_q(it, j)))
        else:
            r = cl.force(it, prefix)
        pred = score.parse(r["output"], it["options"])
        emit(fr, {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "j": j, "remaining": it["k"] - j,
                  "cond": cond, "gold": it["answer"], "pred": pred, "correct": pred == it["answer"],
                  "output": r["output"][:80], "prefix_tail": (prefix or "")[-200:]})

    def free(job):
        m, it, j, cond = job
        try:
            arm(m, it, j, cond, R.reduction(it, j) if cond == "reduce" else None)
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
            for r_ in args.rs:
                j = it["k"] - r_
                if j in c and R.derived(c[j], it["chain"], j):
                    arm(m, it, j, "cut", c[j])
        except Exception as e:
            print("ERR trace", key, str(e)[:150], flush=True)

    tj = [(m, it) for it in items for m in args.models]
    fj = [(m, it, 0, "immediate") for it in items for m in args.models]
    fj += [(m, it, it["k"] - r_, c) for r_ in args.rs for c in ("fresh", "reduce") for it in items for m in args.models]
    print(len(tj), "trace jobs,", len(fj), "free jobs;", len(traces), "traces", len(rows), "rows done", flush=True)
    with cf.ThreadPoolExecutor(args.threads) as ex:
        cf.wait([ex.submit(traced, j) for j in tj] + [ex.submit(free, j) for j in fj])
    print("finished", flush=True)


def analyze(args):
    OUT.mkdir(parents=True, exist_ok=True)
    traces, rows = _read("traces.jsonl"), _read("rows.jsonl")
    for name in ("traces.jsonl", "rows.jsonl"):
        with open(RUN / name, "rb") as fi, gzip.open(OUT / (name + ".gz"), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    md = []
    # original models, from replicate by_condition.csv
    orig = list(csv.DictReader(open(ROOT / "results/injection/extensions/replicate/by_condition.csv")))
    w = csv.writer(open(OUT / "by_condition.csv", "w", newline=""))
    w.writerow(["cohort", "model", "remaining", "condition", "correct", "n", "acc", "ci_lo", "ci_hi", "unparsed",
                "diff_vs_cut", "diff_lo", "diff_hi"])
    for r in orig:
        if r["remaining"] in ("2", "3") and r["condition"] in ARMS:
            w.writerow(["replicate_20_per_k"] + [r[c] for c in ["model", "remaining", "condition", "correct", "n", "acc",
                        "ci_lo", "ci_hi", "unparsed", "diff_vs_cut", "diff_lo", "diff_hi"]])
    md.append("| model | traces | capped | wrong | usable | full-CoT acc (uncapped) | immediate k=5-8 | k5/6/7/8 immediate |\n|---|---|---|---|---|---|---|---|")
    cell = collections.defaultdict(dict)
    for r in rows.values():
        if r["cond"] in ARMS:
            cell[(r["model"], r["item_id"], r["remaining"])][r["cond"]] = r
    tab = {}
    for m in args.models:
        ts = [t for t in traces.values() if t["model"] == m]
        cap = sum(t["finish"] == "length" for t in ts)
        unc = [t for t in ts if t["finish"] != "length"]
        ok = [t for t in unc if t["correct"] and t["cot"]]
        im = [r for r in rows.values() if r["model"] == m and r["cond"] == "immediate"]
        byk = "/".join(f"{sum(r['correct'] for r in im if r['k'] == k)}/{sum(1 for r in im if r['k'] == k)}" for k in range(5, 9))
        md.append(f"| {m} | {len(ts)} | {cap} | {len(unc) - len(ok)} | {len(ok)} | {len(ok)}/{len(unc)} | "
                  f"{sum(r['correct'] for r in im)}/{len(im)} | {byk} |")
        for rem in RS:
            sel = {k_: v for k_, v in cell.items() if k_[0] == m and k_[2] == rem and "cut" in v}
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
                    d = sum(a - b for p in pairs for a, b in p) / n_; lo, hi = R.boot(pairs)
                else:
                    d = lo = hi = float("nan")
                tab[(m, rem, c)] = (x, n_, d, lo, hi, unp)
                w.writerow(["thirdmodel_15_per_k", m, rem, c, x, n_] + [round(v, 3) for v in wilson(x, n_)] + [unp] +
                           [round(v, 3) for v in (d, lo, hi)])
    md.append("\n| cohort | model | hops left | cut + forced | fresh, immediate | reduction alone | fresh-cut [95% CI] | reduce-cut [95% CI] |\n|---|---|---|---|---|---|---|---|")
    ob = {(r["model"], r["remaining"], r["condition"]): r for r in orig}
    for m in ("inkling", "qwen32b"):
        for rem in ("3", "2"):
            g = lambda c, f: ob[(m, rem, c)][f]
            cell_ = lambda c: f"{g(c,'correct')}/{g(c,'n')}"
            d = lambda c: f"{100*float(g(c,'diff_vs_cut')):+.0f}pp [{100*float(g(c,'diff_lo')):+.0f}, {100*float(g(c,'diff_hi')):+.0f}]"
            md.append(f"| replicate (20/k) | {m} | {rem} | {cell_('cut')} | {cell_('fresh')} | {cell_('reduce')} | {d('fresh')} | {d('reduce')} |")
    for m in args.models:
        for rem in RS:
            if (m, rem, "cut") not in tab:
                continue
            f = lambda c: f"{tab[(m,rem,c)][0]}/{tab[(m,rem,c)][1]}" if (m, rem, c) in tab else "-"
            g = lambda c: f"{100*tab[(m,rem,c)][2]:+.0f}pp [{100*tab[(m,rem,c)][3]:+.0f}, {100*tab[(m,rem,c)][4]:+.0f}]" if (m, rem, c) in tab else "-"
            md.append(f"| thirdmodel (15/k) | {m} | {rem} | {f('cut')} | {f('fresh')} | {f('reduce')} | {g('fresh')} | {g('reduce')} |")
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.2))
    names, vals = [], []
    for m in ("inkling", "qwen32b"):
        names.append(m + "\n(orig)"); vals.append([(int(ob[(m, "3", c)]["correct"]), int(ob[(m, "3", c)]["n"])) for c in ARMS])
    for m in args.models:
        if (m, 3, "cut") in tab:
            names.append(m); vals.append([tab[(m, 3, c)][:2] if (m, 3, c) in tab else (0, 1) for c in ARMS])
    col = ["#b5483a", "#2f6f9f", "#5a9a5a"]
    for i, c in enumerate(ARMS):
        for xi, v in enumerate(vals):
            x, n_ = v[i]; p, lo, hi = wilson(x, n_); xp = xi + (i - 1) * 0.25
            ax.bar(xp, p, 0.24, color=col[i], label={"cut": "cut + forced answer", "fresh": "fresh sub-question, immediate", "reduce": "reduction sentence alone"}[c] if xi == 0 else None)
            ax.errorbar(xp, p, [[p - lo], [hi - p]], color="#333", lw=1, capsize=2)
            ax.text(xp, 0.02, f"{x}/{n_}", ha="center", rotation=90, fontsize=7, color="white")
    ax.axhline(0.25, color="#999", ls=":"); ax.set_xticks(range(len(names))); ax.set_xticklabels(names)
    ax.set_ylabel("accuracy at 3 hops left (Wilson 95% CI)"); ax.set_ylim(0, 1.05); ax.legend(fontsize=8, frameon=False)
    ax.set_title("Half-written chain, 3 hops left, held-out k=5-8 (dotted = chance)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT / "fig_thirdmodel.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--models", nargs="+", default=["qwen14b"])
    ap.add_argument("--rs", nargs="+", type=int, default=[3, 2])
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    {"run": run, "analyze": analyze}[a.cmd](a)
