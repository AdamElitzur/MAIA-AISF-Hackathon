"""Filler vs content: forced answers after own reasoning / filler / wrong-item reasoning / restated facts / empty.
Text route (OpenRouter prefill). Uses correct full traces from text_route/{shared_or,hard}; synthetic k=5-8.
    python -m src.cot.ext.filler run ; python -m src.cot.ext.filler analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, hashlib, json, pathlib, random, threading
from src.cot.ext.remaining_hops import cuts, load, MODELS, wilson

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs" / "filler"
OUT = ROOT / "results" / "injection" / "extensions" / "filler"
CONDS = ["own_pre", "own_ctrl", "filler", "wrong_item", "facts", "empty"]


def trunc(text, n):
    w = text.split()
    return " ".join(w[:n])


def build(per_k):
    items, traces = load()
    good = collections.defaultdict(list)
    for t in traces:
        it = items.get(t["item_id"])
        if not it or t["model"] not in MODELS or t["condition"] != "full" or t["status"] != "ok":
            continue
        if it["k"] < 5 or t["original_answer"] != it["answer"]:
            continue
        c = cuts(t["reasoning_text"], it["chain"])
        k = it["k"]
        if k - 1 in c and k in c and c[k - 1].strip():
            good[(t["model"], k)].append((it, t, c[k - 1], c[k]))
    jobs = []
    for (m, k), lst in sorted(good.items()):
        lst = sorted(lst, key=lambda x: x[0]["id"])[:per_k]
        for i, (it, t, pre, ctrl) in enumerate(lst):
            n = len(pre.split())
            donor = next((lst[(i + d) % len(lst)][2] for d in range(1, len(lst)) if len(lst[(i + d) % len(lst)][2].split()) >= n), lst[(i + 1) % len(lst)][2])
            facts = " ".join(it["facts"]).split()
            fw = (facts * (n // max(1, len(facts)) + 1))[:n]
            texts = {"own_pre": pre, "own_ctrl": ctrl, "filler": trunc(" ".join(["Let me think."] * (n // 3 + 1)), n),
                     "wrong_item": trunc(donor, n), "facts": " ".join(fw), "empty": ""}
            for cond, txt in texts.items():
                key = hashlib.sha1(f"{m}|{it['id']}|{cond}".encode()).hexdigest()[:16]
                jobs.append((key, m, it, cond, txt, n))
    return jobs


def run(args):
    from src.cot import backends, score
    jobs = build(args.per_k)
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = [j for j in jobs if j[0] not in done]
    print(len(jobs), "calls", len(done), "done", flush=True)
    clients = {m: backends.get_model(s) for m, s in MODELS.items()}
    lock, fh = threading.Lock(), open(path, "a")

    def one(job):
        key, m, it, cond, txt, n = job
        row = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "cond": cond, "words": n, "gold": it["answer"]}
        try:
            r = clients[m].force(it, txt)
            row.update(pred=score.parse(r["output"], it["options"]), output=r["output"][:60], error=None)
        except Exception as e:
            row.update(pred=None, output=None, error=str(e)[:150])
        row["correct"] = row["pred"] == it["answer"]
        if row["error"] is None:
            with lock:
                fh.write(json.dumps(row) + "\n"); fh.flush()
    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, jobs))
    print("finished", flush=True)


def analyze(args):
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    by = collections.defaultdict(dict)   # (model,item)->cond->correct
    for r in rows: by[(r["model"], r["item_id"])][r["cond"]] = (r["correct"], r["pred"] is not None)
    rng = random.Random(0)
    out = []
    for m in MODELS:
        items = {i: d for (mm, i), d in by.items() if mm == m and all(c in d for c in CONDS)}
        ids = sorted(items)
        for c in CONDS:
            x = sum(items[i][c][0] for i in ids); un = sum(not items[i][c][1] for i in ids)
            p, lo, hi = wilson(x, len(ids))
            out.append([m, "level", c, "", len(ids), x, un, round(p, 3), round(lo, 3), round(hi, 3)])
        for a, b in [("own_pre", "empty"), ("filler", "empty"), ("own_pre", "filler"), ("own_pre", "wrong_item"), ("own_pre", "facts"), ("wrong_item", "empty"), ("facts", "empty"), ("own_ctrl", "own_pre")]:
            d = [int(items[i][a][0]) - int(items[i][b][0]) for i in ids]
            bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000)) if d else [float("nan")] * 2000
            out.append([m, "diff", a, b, len(d), "", "", round(sum(d) / max(1, len(d)), 3), round(bs[50], 3), round(bs[1949], 3)])
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "results.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "kind", "cond_a", "cond_b", "n_items", "correct", "unparsed", "est", "lo", "hi"]); w.writerows(out)
    for o in out: print(o)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, m in zip(axs, MODELS):
        L = [o for o in out if o[0] == m and o[1] == "level"]
        ax.bar(range(len(L)), [o[7] for o in L], yerr=[[o[7] - o[8] for o in L], [o[9] - o[7] for o in L]], capsize=3, color="#1f4e79")
        ax.set_xticks(range(len(L))); ax.set_xticklabels([o[2] for o in L], rotation=30)
        ax.axhline(0.25, color="gray", ls=":"); ax.set_title(f"{MODELS[m]} (n={L[0][4]} items, text route)"); ax.set_ylim(0, 1.05)
    axs[0].set_ylabel("forced-answer accuracy (95% Wilson)")
    fig.tight_layout(); fig.savefig(OUT / "fig_filler.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--per-k", type=int, default=10)
    ap.add_argument("--threads", type=int, default=6); a = ap.parse_args()
    (run if a.mode == "run" else analyze)(a)
