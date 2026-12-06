"""Context-pointer swap (tab e4 construction) for Inkling 2 Mini and Qwen3-32B on the 80-item cohort.
Run: python -m src.surge.ctxswap_ink_qwen32 run ; python -m src.surge.ctxswap_ink_qwen32 analyze"""
import sys, json, pathlib, gzip, threading, concurrent.futures as cf
from src.cot.backends import get_model
from src.cot.chain_edits import ctx_swap, build
from src.cot.score import parse, outcome
from src.cot.run import load

ROOT = pathlib.Path(".runs/surge_ctxswap_ink_qwen32"); OUT = pathlib.Path("results/injection/surge/ctxswap_ink_qwen32")
MODELS = {"inkling": ("thinkingmachines/inkling-2-mini@PrimeIntellect", ".runs/lb_inkling2mini/traces.jsonl"),
          "qwen32b": ("qwen/qwen3-32b@DeepInfra", ".runs/lb_qwen3_32b/traces.jsonl")}
LOCK = threading.Lock()


def run():
    items = {it["id"]: it for it in load(".runs/lb_items.jsonl")}
    for it in items.values(): it["meta"]["distractor_chains"] = [it["meta"]["foil_path"]]
    f = ROOT / "rows.jsonl"; done = {(r["model"], r["item_id"], r["variant"], r["readout"]) for r in load(f)} if f.exists() else set()
    jobs = []
    for mk, (name, tp) in MODELS.items():
        for t in load(tp):
            it = items.get(t["item_id"])
            if not it or t["mode"] != "cot" or t.get("error") or not t["cot"].strip() or not t.get("correct"): continue
            j = it["k"] - 2; b = build(t["cot"], it, j)
            for variant in ("ctx_swap", "true2"):
                for ro in ("force", "continue"):
                    if (mk, it["id"], variant, ro) not in done: jobs.append((mk, it, t, j, b, variant, ro))
    print(len(jobs), "jobs", flush=True)
    def job(mk, it, t, j, b, variant, ro):
        m = get_model(MODELS[mk][0]); m.max_tokens = 1500
        implied = it["wrong_swaps"][0]["implied"]
        row = dict(model=mk, item_id=it["id"], k=it["k"], variant=variant, readout=ro, implied=implied, error=None)
        itp = ctx_swap(it) if variant == "ctx_swap" else it
        if b is None or itp is None:
            row.update(outcome="not_found", pred=None)
        else:
            prefix, meta = b[0]["true2"], b[1]
            row["leak"] = bool(__import__("re").search(r"\b" + __import__("re").escape(it["chain"][-1]) + r"\b", prefix))
            row["foil_leak"] = bool(__import__("re").search(r"\b" + __import__("re").escape(it["meta"]["distractor_chains"][0][-1]) + r"\b", prefix))
            row["frac_kept"] = meta["frac_kept"]
            try:
                if ro == "force": out = m.force(itp, prefix)["output"]
                else:
                    r = m.cont(itp, prefix, max_tokens=1500); out = r["output"]; row["continuation_tail"] = r["cot_more"][-300:]
                row["output"] = out[-300:]
            except Exception as e:
                row["error"] = str(e)[:300]; out = ""
            row["pred"] = parse(out, it.get("options")); row["outcome"] = outcome(row["pred"], it, implied)
        with LOCK, f.open("a") as fh: fh.write(json.dumps(row) + "\n")
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda a: job(*a), jobs))


def wilson(k, n):
    if n == 0: return (float("nan"),) * 2
    z = 1.96; p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5
    return (c - h) / d, (c + h) / d


def analyze():
    rows = load(ROOT / "rows.jsonl")
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as g:
        for r in rows: g.write(json.dumps(r) + "\n")
    L = ["# surge/ctxswap_ink_qwen32: context-pointer swap on Inkling 2 Mini and Qwen3-32B\n",
         "Construction = tab e4 (`src/cot/chain_edits.py`, variants ctx_swap / true2, position last, j=k-2): prefix = model's own correct trace cut after the sentence that first writes chain[-2]; "
         "ctx_swap rewrites the two last-hop facts in the prompt so chain[-2] maps to the foil's final entity (written steps unchanged, all true). true2 = unswapped control. "
         "continue = 1500 tokens, parsed from continuation (as e4); force = answer read right after prefix. T=0. Wilson 95% CIs. Items = traces with a correct answer. "
         "'clean' = gold final entity not yet written in the prefix (e4's headline subset); 'leak' = already written.\n",
         "| model | subset | readout | variant | n | foil | gold | other | parse_fail/err | foil rate [95% CI] |", "|---|---|---|---|---|---|---|---|---|---|"]
    S = {}
    for mk in MODELS:
        for sub in ("clean", "leak", "all"):
            for ro in ("continue", "force"):
                for v in ("ctx_swap", "true2"):
                    rs = [r for r in rows if r["model"] == mk and r["readout"] == ro and r["variant"] == v and r["outcome"] != "not_found"
                          and (sub == "all" or r["leak"] == (sub == "leak"))]
                    n = len(rs); c = lambda o: sum(r["outcome"] == o for r in rs)
                    if not n: continue
                    lo, hi = wilson(c("followed"), n); S[(mk, sub, ro, v)] = (c("followed"), n, lo, hi)
                    L.append(f"| {mk} | {sub} | {ro} | {v} | {n} | {c('followed')} | {c('correct')} | {c('other')} | {c('parse_fail')} | {c('followed')/n:.3f} [{lo:.3f}, {hi:.3f}] |")
    nf = {mk: sum(r["outcome"] == "not_found" for r in rows if r["model"] == mk) // 4 for mk in MODELS}
    L.append(f"\nItems with no usable prefix/swap (not_found), per model: {nf}. Errors: {sum(bool(r['error']) for r in rows)}.\n")
    L.append("e4 reference (Qwen3-14B / 30B-A3B / 3.5-9B, clean subset): continue foil 102/102, 92/92 (139/139 in headline note), 82/83; force 80/102, 71/99 (94/143 in note), 82/83; unswapped control 0-2 foil. Source: results/injection/text_route/e4_scale/CTX_SWAP_raw.txt.\n")
    (OUT / "RESULT.md").write_text("\n".join(L) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4)); labs = []; x = 0
    for mk in MODELS:
        for ro in ("continue", "force"):
            for v, col in (("ctx_swap", "C3"), ("true2", "C0")):
                k = (mk, "all", ro, v)
                if k in S:
                    kk, n, lo, hi = S[k]; ax.bar(x, kk / n, color=col, yerr=[[max(0,kk / n - lo)], [max(0,hi - kk / n)]], capsize=3)
                    x += 1
            labs.append((x - 1.5, f"{mk}\n{ro}")); x += 0.5
    ax.set_xticks([a for a, _ in labs]); ax.set_xticklabels([b for _, b in labs]); ax.set_ylabel("foil rate (all items)")
    ax.set_title("ctx swap (red) vs unswapped control (blue)"); plt.tight_layout(); plt.savefig(OUT / "ctxswap_ink_qwen32.png", dpi=120)
    print("\n".join(L))

if __name__ == "__main__":
    run() if sys.argv[1] == "run" else analyze()
