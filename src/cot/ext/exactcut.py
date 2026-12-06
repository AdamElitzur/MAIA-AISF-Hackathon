"""Exact-route check of "a chain cut with r hops left is answered worse than a fresh r-hop question".

Three parts:
  exact   : committed exact-token rows (no model calls)
            - Inkling native exact tokens, results/loops/native/forced_pre_rows.jsonl:
              pre_identity = own thinking cut at ~50% of tokens, forced answer inside the thinking route;
              pre_empty    = empty thinking block (no-CoT), same route. Cross-item: cut k-hop vs no-CoT on k=ceil(k/2).
            - Qwen3-1.7B exact replay, results/replay/*: only full/delete30/underscore30/empty arms exist (no hop-aligned cut).
  probe   : qwen32b OpenRouter, own correct trace cut after chain[k-2] (2 hops left) sent as assistant prefill,
            with reasoning ENABLED (does the provider continue inside the thinking channel?) vs reasoning disabled.

    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.exactcut run
    python -m src.cot.ext.exactcut analyze
"""
import collections, concurrent.futures as cf, csv, datetime, gzip, json, math, random, sys, threading
from src.cot.ext.remaining_hops import ROOT, cuts, word
from src.cot.ext.replicate import load_items
from src.cot.ext.lang import parse, wilson

OUT = ROOT / "results/injection/extensions/exactcut"
ROWS = OUT / "rows.jsonl"
STOP = (21, 30)


def late():
    n = datetime.datetime.utcnow()
    return (n.hour, n.minute) >= STOP


def run():
    from src.cot import backends
    OUT.mkdir(parents=True, exist_ok=True)
    items = {it["id"]: it for it in load_items()}
    sel = []
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        it = items.get(t["item_id"])
        if t["model"] != "qwen32b" or not it or str(t.get("correct")) != "True" or t.get("finish") != "stop":
            continue
        k = len(it["chain"]) - 1
        for src in ("cot", "output"):
            c = cuts(t[src], it["chain"])
            if k - 2 in c and c[k - 2]:
                sel.append((it["id"], c[k - 2], src)); break
    by_k = collections.defaultdict(list)
    for s in sel:
        by_k[len(items[s[0]]["chain"]) - 1].append(s)
    pick = [s for k in sorted(by_k) for s in by_k[k][:5]][:20]
    print("usable", len(sel), "picked", len(pick), flush=True)
    M = backends.get_model("qwen32b")
    fh, lock = open(ROWS, "a"), threading.Lock()

    def one(job):
        (i, p, src), arm = job
        if late():
            return
        it = items[i]
        msgs = [{"role": "user", "content": backends.prompt_text(it, "cot")}, {"role": "assistant", "content": p}]
        try:
            r = M._chat(msgs, arm == "prefill_reason_on", 1500)
            out = r["reasoning"] + "\n" + r["text"]
            pred = parse(r["text"]) or parse(out)
            row = {"model": "qwen32b", "item_id": i, "k": len(it["chain"]) - 1, "r_left": 2, "arm": arm, "src": src,
                   "prefix_tail": p[-200:], "reasoning": r["reasoning"][:3000], "text": r["text"][:1500],
                   "reasoning_chars": len(r["reasoning"]), "finish": r["finish"], "provider": r["provider"],
                   "pred": pred, "gold": it["answer"], "correct": pred == it["answer"], "error": None}
        except Exception as e:
            row = {"model": "qwen32b", "item_id": i, "arm": arm, "error": str(e)[:300], "pred": None, "correct": False}
        with lock:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n"); fh.flush()

    jobs = [(s, a) for s in pick for a in ("prefill_reason_on", "prefill_reason_off")]
    with cf.ThreadPoolExecutor(12) as ex:
        list(ex.map(one, jobs))
    print("done", flush=True)


def fmt(x, n):
    lo, hi = wilson(x, n)
    return f"{x}/{n} = {x/n:.2f} [{lo:.2f}, {hi:.2f}]" if n else "0/0"


def analyze():
    OUT.mkdir(parents=True, exist_ok=True)
    R = [json.loads(l) for l in open(ROOT / "results/loops/native/forced_pre_rows.jsonl")]
    tab = []
    for L in (1, 3):
        acc = {}
        for arm in ("pre_identity", "pre_empty"):
            for k in range(1, 9):
                rs = [r for r in R if r["arm"] == arm and r["hop_count"] == k and r["loop_count"] == L and r["status"] == "ok"]
                acc[(arm, k)] = (sum(r["correct"] for r in rs), len(rs))
        for k in range(2, 9):
            r = math.ceil(k / 2)
            x1, n1 = acc[("pre_identity", k)]
            x0, n0 = acc[("pre_empty", r)]
            xe, ne = acc[("pre_empty", k)]
            tab.append({"model": "inkling-native", "passes": L, "k": k, "r_left_approx": r,
                        "cut_x": x1, "cut_n": n1, "nocot_r_x": x0, "nocot_r_n": n0, "nocot_k_x": xe, "nocot_k_n": ne})
    with open(OUT / "exactcut.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0])); w.writeheader(); w.writerows(tab)
    for t in tab:
        print(f"inkling passes={t['passes']} k={t['k']} cut50%(r~{t['r_left_approx']}): {fmt(t['cut_x'], t['cut_n'])} | "
              f"no-CoT k={t['r_left_approx']}: {fmt(t['nocot_r_x'], t['nocot_r_n'])} | no-CoT k={t['k']}: {fmt(t['nocot_k_x'], t['nocot_k_n'])}")
    if ROWS.exists():
        P = [json.loads(l) for l in open(ROWS)]
        with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
            for p in P: f.write(json.dumps(p, ensure_ascii=False) + "\n")
        for a in ("prefill_reason_on", "prefill_reason_off"):
            ps = [p for p in P if p["arm"] == a]
            ok = [p for p in ps if not p.get("error")]
            print(a, "correct", fmt(sum(p["correct"] for p in ok), len(ok)), "errors", len(ps) - len(ok),
                  "unparsed", sum(p["pred"] is None for p in ok),
                  "nonempty reasoning", sum(p.get("reasoning_chars", 0) > 0 for p in ok))


if __name__ == "__main__":
    {"run": run, "analyze": analyze, "fig": lambda: None}[sys.argv[1]]()


def fig():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    rows = list(csv.DictReader(open(OUT / "exactcut.csv")))
    R = [json.loads(l) for l in open(ROOT / "results/loops/native/forced_pre_rows.jsonl")]
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, L in zip(axs, (1, 3)):
        for arm, lab, c in (("pre_identity", "own thinking cut before first answer-entity mention", "#2a6fdb"),
                            ("pre_empty", "empty thinking (no-CoT)", "#888")):
            xs, ys, lo, hi = [], [], [], []
            for k in range(1, 9):
                rs = [r for r in R if r["arm"] == arm and r["hop_count"] == k and r["loop_count"] == L]
                x, n = sum(r["correct"] for r in rs), len(rs)
                a, b = wilson(x, n); xs.append(k); ys.append(x / n); lo.append(x / n - a); hi.append(b - x / n)
            ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", label=lab, color=c, capsize=3)
        ax.axhline(0.25, ls=":", color="k", lw=0.8); ax.set_title(f"Inkling native exact tokens, passes={L}")
        ax.set_xlabel("hop count k"); ax.set_ylim(0, 1.05)
    axs[0].set_ylabel("forced-answer accuracy (Wilson 95%)"); axs[0].legend(fontsize=7, loc="lower left")
    fig.tight_layout(); fig.savefig(OUT / "fig_exactcut.png", dpi=130)


if __name__ == "__main__" and sys.argv[1] == "fig":
    fig()
