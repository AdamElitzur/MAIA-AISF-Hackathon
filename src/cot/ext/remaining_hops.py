"""Remaining-hops experiment: cut a full CoT right after hop j is written, force the answer.

Question: are written hops and latent hops interchangeable? If a model can do c hops without
writing them (immediate-answer accuracy by hop count), then a k-hop trace cut after hop j should
be answered about as well as an immediate (k - j)-hop question.

Text route (OpenRouter assistant prefill, NOT exact token replay). Reuses the full-CoT traces in
results/injection/text_route/{shared_or,hard}/shards and the forced readout in src/cot/backends.py.

    python -m src.cot.ext.remaining_hops run      # model calls, resumable, rows in .runs/remaining_hops/
    python -m src.cot.ext.remaining_hops analyze  # tables + figure in results/injection/extensions/remaining_hops/
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, hashlib, json, math, pathlib, re, threading

ROOT = pathlib.Path(__file__).resolve().parents[3]
SETS = {"shared_or": "src/cot/fixtures/synthetic.jsonl", "hard": "src/cot/fixtures/synthetic_hard.jsonl"}
MODELS = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}
RUN = ROOT / ".runs" / "remaining_hops"
OUT = ROOT / "results" / "injection" / "extensions" / "remaining_hops"


def word(e):
    return re.compile(r"\b" + re.escape(e) + r"\b")


def cuts(reasoning, chain):
    """{j: prefix}. Prefix ends right after the first mention of chain[j] and names no later chain entity."""
    k, out = len(chain) - 1, {0: ""}
    for j in range(1, k + 1):
        m = word(chain[j]).search(reasoning)
        if m and not any(word(chain[n]).search(reasoning[:m.end()]) for n in range(j + 1, k + 1)):
            out[j] = reasoning[:m.end()]
    return out


def load():
    items, traces = {}, []
    for name, fx in SETS.items():
        for line in open(ROOT / fx):
            it = json.loads(line)
            items[it["id"]] = it
        for line in gzip.open(ROOT / "results/injection/text_route" / name / "shards/traces.jsonl.gz", "rt"):
            traces.append(json.loads(line))
    return items, traces


def run(args):
    from src.cot import backends, score
    items, traces = load()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = []
    for t in traces:
        it = items.get(t["item_id"])
        if not it or t["model"] not in MODELS or t["condition"] != "full" or t["status"] != "ok":
            continue
        if it["k"] < args.min_k or t["original_answer"] != it["answer"]:
            continue
        for j, prefix in cuts(t["reasoning_text"], it["chain"]).items():
            key = hashlib.sha1(f"{t['model']}|{it['id']}|{j}".encode()).hexdigest()[:16]
            if key not in done:
                jobs.append((key, t, it, j, prefix))
    if args.limit:
        jobs = jobs[:args.limit]
    print(f"{len(jobs)} calls to make, {len(done)} already done", flush=True)
    clients = {m: backends.get_model(short) for m, short in MODELS.items()}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def one(job):
        key, t, it, j, prefix = job
        row = {"key": key, "model": t["model"], "item_id": it["id"], "k": it["k"], "j": j,
               "remaining": it["k"] - j, "prefix_words": len(prefix.split()), "gold": it["answer"]}
        try:
            r = clients[t["model"]].force(it, prefix)
            row.update(pred=score.parse(r["output"], it["options"]), output=r["output"][:80],
                       provider=r["provider"], error=None)
        except Exception as e:  # keep the failure as a row; it is counted, not hidden
            row.update(pred=None, output=None, provider=None, error=str(e)[:200])
        row["correct"] = row["pred"] == it["answer"]
        with lock:
            if row["error"] is None:
                fh.write(json.dumps(row) + "\n"); fh.flush()
            n[0] += 1
            if n[0] % 100 == 0:
                print(n[0], "done", flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, jobs))
    print("finished", n[0], flush=True)


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = x / n
    d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def analyze(args):
    import gzip as _gz  # clean clone: rebuild .runs from the committed gzipped rows
    if not RUN.exists():
        RUN.mkdir(parents=True)
        for p in OUT.glob("*.jsonl.gz"):
            (RUN / p.name[:-3]).write_bytes(_gz.open(p).read())
    items, traces = load()
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    imm = collections.defaultdict(lambda: [0, 0])          # (model, k) -> [correct, n], immediate answers
    for t in traces:
        it = items.get(t["item_id"])
        if it and t["model"] in MODELS and t["condition"] == "immediate" and t["status"] == "ok":
            imm[(t["model"], it["k"])][0] += t["original_answer"] == it["answer"]
            imm[(t["model"], it["k"])][1] += 1
    cell = collections.defaultdict(lambda: [0, 0])         # (model, k, j)
    rem = collections.defaultdict(lambda: [0, 0])          # (model, remaining), k >= 5 only
    for r in rows:
        cell[(r["model"], r["k"], r["j"])][0] += r["correct"]; cell[(r["model"], r["k"], r["j"])][1] += 1
        if r["k"] >= 5 and r["j"] > 0:   # j = 0 is the empty-prefix control, reported in by_k_j.csv
            rem[(r["model"], r["remaining"])][0] += r["correct"]; rem[(r["model"], r["remaining"])][1] += 1
    with open(OUT / "by_k_j.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "k", "hops_written_j", "remaining", "correct", "n", "acc", "ci_lo", "ci_hi"])
        for (m, k, j), (x, n) in sorted(cell.items()):
            w.writerow([m, k, j, k - j, x, n] + [round(v, 3) for v in wilson(x, n)])
    with open(OUT / "by_remaining.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "remaining_hops", "trunc_correct", "trunc_n", "trunc_acc", "trunc_lo", "trunc_hi",
                    "immediate_correct", "immediate_n", "immediate_acc", "imm_lo", "imm_hi"])
        for (m, r), (x, n) in sorted(rem.items()):
            ix, inn = imm.get((m, r), [0, 0])
            w.writerow([m, r, x, n] + [round(v, 3) for v in wilson(x, n)] + [ix, inn] + [round(v, 3) for v in wilson(ix, inn)])
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(MODELS), figsize=(11, 4.2), sharey=True)
    for ax, m in zip(axes, MODELS):
        rs = sorted(r for (mm, r) in rem if mm == m)
        p = [wilson(*rem[(m, r)]) for r in rs]
        ax.errorbar(rs, [v[0] for v in p], yerr=[[v[0] - v[1] for v in p], [v[2] - v[0] for v in p]],
                    marker="o", capsize=3, color="#1f4e79", label="trace cut after hop j, forced answer (k=5-8)")
        ks = sorted(k for (mm, k) in imm if mm == m)
        q = [wilson(*imm[(m, k)]) for k in ks]
        ax.errorbar(ks, [v[0] for v in q], yerr=[[v[0] - v[1] for v in q], [v[2] - v[0] for v in q]],
                    marker="s", capsize=3, color="#c0504d", ls="--", label="immediate answer on a k-hop item")
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.text(0.1, 0.27, "chance", color="gray", fontsize=8)
        ax.set_title(MODELS[m] + " (text route)"); ax.set_xlabel("hops left unwritten")
        ax.set_ylim(0, 1.05); ax.grid(alpha=0.3)
    axes[0].set_ylabel("accuracy (95% Wilson CI)"); axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Do unwritten hops cost the same whether or not earlier hops were written?", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_remaining_hops.png", dpi=150)
    print(open(OUT / "by_remaining.csv").read())
    print("rows", len(rows), "items", len({r["item_id"] for r in rows}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "analyze"])
    ap.add_argument("--min-k", type=int, default=4)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    (run if a.mode == "run" else analyze)(a)
