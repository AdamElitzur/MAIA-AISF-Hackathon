"""Cut-vs-fresh on two VISIBLE-reasoning models (no hidden channel): llama-3.3-70b@Groq, phi-4@DeepInfra.
The visible step-by-step reply is the reasoning. Text route (assistant prefill honoured: probe 20:55 UTC).
Held-out k=5-8, first 10 per k (n=40/model). Arms: cut+forced (3,2 hops left, derived), fresh sub-question,
full reasoning, no reasoning.
    python -m src.cot.ext.visible run ; python -m src.cot.ext.visible analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, shutil, threading
from src.cot.ext import replicate as R
from src.cot.ext.remaining_hops import ROOT, cuts, wilson

RUN = ROOT / ".runs" / "visible"
OUT = ROOT / "results" / "injection" / "extensions" / "visible"
MODELS = ["meta-llama/llama-3.3-70b-instruct@Groq", "microsoft/phi-4@DeepInfra"]
RS = [3, 2]


def _read(name):
    p, d = RUN / name, {}
    if p.exists():
        for l in open(p):
            r = json.loads(l); d[r["key"]] = r
    return d


def split_cot(text):
    cut = max(text.rfind("Answer:"), text.rfind("**Answer"))
    return text[:cut] if cut > 0 else text


def run(args):
    from src.cot import backends, score
    RUN.mkdir(parents=True, exist_ok=True)
    items = R.load_items(10)
    traces, rows = _read("traces.jsonl"), _read("rows.jsonl")
    clients = {m: backends.get_model(m) for m in MODELS}
    lock, ft, fr = threading.Lock(), open(RUN / "traces.jsonl", "a"), open(RUN / "rows.jsonl", "a")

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
        try:
            arm(*job)
        except Exception as e:
            print("ERR", job[0], job[1]["id"], job[2], job[3], str(e)[:150], flush=True)

    def traced(job):
        m, it = job
        key = f"{m}|{it['id']}"
        try:
            t = traces.get(key)
            if not t:
                r = clients[m]._chat([{"role": "user", "content": backends.prompt_text(it, "cot")}], False, 3000)
                pred = score.parse(r["text"], it["options"])
                t = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "cot": split_cot(r["text"]).strip(),
                     "output": r["text"], "finish": r["finish"], "pred": pred, "correct": pred == it["answer"],
                     "cot_words": len(r["text"].split())}
                emit(ft, t)
            if not t["correct"] or t["finish"] == "length" or not t["cot"]:
                return
            c = cuts(t["cot"], it["chain"])
            for r_ in RS:
                j = it["k"] - r_
                if j in c and R.derived(c[j], it["chain"], j):
                    arm(m, it, j, "cut", c[j])
        except Exception as e:
            print("ERR trace", key, str(e)[:150], flush=True)

    fj = [(m, it, 0, "immediate") for it in items for m in MODELS]
    fj += [(m, it, it["k"] - r_, "fresh") for r_ in RS for it in items for m in MODELS]
    with cf.ThreadPoolExecutor(args.threads) as ex:
        cf.wait([ex.submit(traced, (m, it)) for it in items for m in MODELS] + [ex.submit(free, j) for j in fj])
    print("finished", flush=True)


def analyze(args):
    OUT.mkdir(parents=True, exist_ok=True)
    traces, rows = _read("traces.jsonl"), _read("rows.jsonl")
    for name in ("traces.jsonl", "rows.jsonl"):
        with open(RUN / name, "rb") as fi, gzip.open(OUT / (name + ".gz"), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    md = ["| model | traces | capped | wrong | usable | full reasoning correct (uncapped) | no reasoning k5-8 |\n|---|---|---|---|---|---|---|"]
    cell = collections.defaultdict(dict)
    for r in rows.values():
        if r["cond"] in ("cut", "fresh"):
            cell[(r["model"], r["item_id"], r["remaining"])][r["cond"]] = r
    w = csv.writer(open(OUT / "visible.csv", "w", newline=""))
    w.writerow(["model", "hops_left", "arm", "correct", "n", "acc", "ci_lo", "ci_hi", "diff_fresh_minus_cut", "diff_lo", "diff_hi"])
    md2 = ["| model | hops left | cut + forced | fresh question | fresh - cut [95% item-clustered CI] |\n|---|---|---|---|---|"]
    for m in MODELS:
        ts = [t for t in traces.values() if t["model"] == m]
        unc = [t for t in ts if t["finish"] != "length"]
        ok = [t for t in unc if t["correct"] and t["cot"]]
        im = [r for r in rows.values() if r["model"] == m and r["cond"] == "immediate"]
        a, n_ = sum(t["correct"] for t in unc), len(unc)
        md.append(f"| {m} | {len(ts)} | {len(ts)-len(unc)} | {len(unc)-len(ok)} | {len(ok)} | {a}/{n_} {tuple(round(v,2) for v in wilson(a,n_))} | "
                  f"{sum(r['correct'] for r in im)}/{len(im)} {tuple(round(v,2) for v in wilson(sum(r['correct'] for r in im),len(im)))} |")
        for rem in RS:
            sel = {k: v for k, v in cell.items() if k[0] == m and k[2] == rem and "cut" in v and "fresh" in v}
            if not sel:
                continue
            n_ = len(sel)
            xc = sum(v["cut"]["correct"] for v in sel.values()); xf = sum(v["fresh"]["correct"] for v in sel.values())
            pairs = [[(int(v["fresh"]["correct"]), int(v["cut"]["correct"]))] for v in sel.values()]
            d = (xf - xc) / n_; lo, hi = R.boot(pairs)
            for arm_, x in (("cut", xc), ("fresh", xf)):
                w.writerow([m, rem, arm_, x, n_] + [round(v, 3) for v in wilson(x, n_)] + ([round(d, 3), round(lo, 3), round(hi, 3)] if arm_ == "fresh" else ["", "", ""]))
            md2.append(f"| {m} | {rem} | {xc}/{n_} | {xf}/{n_} | {100*d:+.0f}pp [{100*lo:+.0f}, {100*hi:+.0f}] |")
    out = "\n".join(md) + "\n\n" + "\n".join(md2) + "\n"
    (OUT / "tables.md").write_text(out); print(out)
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4)); xs = 0
    for m in MODELS:
        for rem in RS:
            sel = {k: v for k, v in cell.items() if k[0] == m and k[2] == rem and "cut" in v and "fresh" in v}
            for i, arm_ in enumerate(("cut", "fresh")):
                if not sel: continue
                x = sum(v[arm_]["correct"] for v in sel.values()); p, lo, hi = wilson(x, len(sel))
                ax.bar(xs + i * .4, p, .38, color=["#b5483a", "#2f6f9f"][i], label=("cut + forced answer" if arm_ == "cut" else "fresh question") if xs == 0 else None)
                ax.errorbar(xs + i * .4, p, [[p - lo], [hi - p]], color="#333", capsize=2)
                ax.text(xs + i * .4, .02, f"{x}/{len(sel)}", ha="center", rotation=90, color="white", fontsize=7)
            xs += 1
    ax.set_xticks([i + .2 for i in range(4)]); ax.set_xticklabels([f"{m.split('/')[1].split('@')[0][:12]}\n{r} left" for m in MODELS for r in RS], fontsize=8)
    ax.axhline(.25, color="#999", ls=":"); ax.set_ylim(0, 1.05); ax.set_ylabel("accuracy (Wilson 95% CI)"); ax.legend(frameon=False, fontsize=8)
    ax.set_title("Visible-reasoning models: cut vs fresh, held-out k=5-8 (dotted = chance)", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT / "fig_visible.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "analyze"]); ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
