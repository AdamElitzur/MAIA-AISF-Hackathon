"""Local sentence-order sensitivity on the pre-answer cut. Run: python -m src.surge.local_order run | analyze"""
import sys, json, pathlib, gzip, random, zlib, threading, concurrent.futures as cf
from src.cot.backends import get_model
from src.cot.edits import cut_before_answer, SENT
from src.cot.score import parse

ROOT = pathlib.Path(".runs/surge_local_order"); OUT = pathlib.Path("results/injection/surge/local_order")
MODELS = {"inkling": ("thinkingmachines/inkling-2-mini@PrimeIntellect", ".runs/lb_inkling2mini/traces.jsonl"),
          "qwen32b": ("qwen/qwen3-32b@DeepInfra", ".runs/lb_qwen3_32b/traces.jsonl")}
ARMS = ["cut_raw", "cut_rejoined", "swap_last2", "swap_first2", "shuffle_last3rd", "shuffle_first3rd", "last_to_start", "reverse"]
LOCK = threading.Lock()
load = lambda p: [json.loads(l) for l in open(p)] if pathlib.Path(p).exists() else []


def seed_of(item_id, arm):
    return zlib.crc32(f"{item_id}|{arm}".encode())


def shuf(seq, seed):
    s = list(seq)
    if len(s) < 2: return s
    for _ in range(20):
        random.Random(seed).shuffle(s); seed += 1
        if s != list(seq): break
    return s


def make(cut, item, arm):
    S = [s for s in SENT.split(cut) if s.strip()]; n = len(S)
    if arm == "cut_raw": return cut, n
    if arm == "cut_rejoined": return " ".join(S), n
    sd = seed_of(item["id"], arm); T = list(S)
    if arm == "swap_last2" and n >= 2: T[-1], T[-2] = T[-2], T[-1]
    elif arm == "swap_first2" and n >= 2: T[0], T[1] = T[1], T[0]
    elif arm == "shuffle_last3rd":
        k = max(2, n // 3); T[n - k:] = shuf(T[n - k:], sd)
    elif arm == "shuffle_first3rd":
        k = max(2, n // 3); T[:k] = shuf(T[:k], sd)
    elif arm == "last_to_start" and n >= 2: T = [T[-1]] + T[:-1]
    elif arm == "reverse": T = T[::-1]
    return " ".join(T), n


def run():
    items = {it["id"]: it for it in load(".runs/lb_items.jsonl")}
    f = ROOT / "rows.jsonl"
    done = {(r["model"], r["item_id"], r["arm"]) for r in load(f) if r["status"] != "error"}
    jobs = []
    for mk, (name, tp) in MODELS.items():
        for t in load(tp):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items: continue
            it = items[t["item_id"]]; cut, meta = cut_before_answer(t["cot"], it)
            if not meta["cut"] or not cut.strip(): continue
            for arm in ARMS:
                if (mk, it["id"], arm) not in done: jobs.append((mk, it, cut, arm))
    print(len(jobs), "jobs", flush=True)
    models = {mk: get_model(v[0]) for mk, v in MODELS.items()}
    def job(mk, it, cut, arm):
        text, n = make(cut, it, arm)
        row = dict(model=mk, item_id=it["id"], arm=arm, n_sent=n, changed=(text != cut and text != " ".join(s for s in SENT.split(cut) if s.strip())), answer=it["answer"])
        try:
            o = models[mk].force(it, text)["output"]; p = parse(o, it.get("options"))
            row.update(pred=p, status="ok" if p else "parse_fail", correct=(p == it["answer"]))
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, f.open("a") as fh: fh.write(json.dumps(row) + "\n")
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: job(*j), jobs))


def analyze():
    import numpy as np
    rows = load(ROOT / "rows.jsonl")
    last = {}
    for r in rows: last[(r["model"], r["item_id"], r["arm"])] = r
    rows = list(last.values())
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as g:
        for r in rows: g.write(json.dumps(r) + "\n")
    rng = np.random.default_rng(0)
    def ci(v):
        v = np.array(v, float); b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]
        return v.mean(), *np.percentile(b, [2.5, 97.5])
    L = ["# surge/local_order: where does sentence order matter?\n",
         "Pre-answer cut (cut_before_answer), forced answer, T=0, both models, 80-item cohort. Sentences split with edits.SENT, rejoined with a space. "
         "Seeds = crc32(item|arm). Shuffle arms permute the last/first third (min 2 sentences) until the order differs. "
         "Accuracy = parsed pred == gold; parse failures count as wrong. CI = item bootstrap (2000). `cut_raw` keeps original newlines; `cut_rejoined` is the identity permutation after sentence-split/space-join (control for the join).\n",
         f"Rows {len(rows)}, errors {sum(r['status']=='error' for r in rows)}, parse_fail {sum(r['status']=='parse_fail' for r in rows)}. Command: `python -m src.surge.local_order run && python -m src.surge.local_order analyze`\n",
         "| model | arm | n | acc [95% CI] | delta vs cut_rejoined (paired) [95% CI] |", "|---|---|---|---|---|"]
    plot = {}
    for mk in MODELS:
        base = {r["item_id"]: int(r.get("correct", 0) or 0) for r in rows if r["model"] == mk and r["arm"] == "cut_rejoined" and r["status"] != "error"}
        for arm in ARMS:
            rs = {r["item_id"]: int(r.get("correct", 0) or 0) for r in rows if r["model"] == mk and r["arm"] == arm and r["status"] != "error"}
            if not rs: continue
            m, lo, hi = ci(list(rs.values())); plot[(mk, arm)] = (m, lo, hi)
            com = [i for i in rs if i in base]
            d = ci([rs[i] - base[i] for i in com]) if com and arm != "cut_rejoined" else None
            L.append(f"| {mk} | {arm} | {len(rs)} | {m:.3f} [{lo:.3f}, {hi:.3f}] | " + (f"{d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]" if d else "-") + " |")
    L.append("\nNo-change note: items with <2 sentences are unchanged under swap arms (counted as-is).")
    (OUT / "RESULT.md").write_text("\n".join(L) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4)); w = 0.38
    for j, mk in enumerate(MODELS):
        ys = [plot.get((mk, a), (np.nan,) * 3) for a in ARMS]
        ax.bar(np.arange(len(ARMS)) + (j - .5) * w, [y[0] for y in ys], w, yerr=[[y[0] - y[1] for y in ys], [y[2] - y[0] for y in ys]], label=mk, capsize=2)
    ax.set_xticks(range(len(ARMS))); ax.set_xticklabels(ARMS, rotation=35, ha="right"); ax.set_ylabel("accuracy"); ax.set_ylim(0.5, 1.02); ax.legend()
    plt.tight_layout(); plt.savefig(OUT / "local_order.png", dpi=130)
    print("\n".join(L))


if __name__ == "__main__":
    {"run": run, "analyze": analyze}[sys.argv[1]]()
