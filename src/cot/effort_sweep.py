"""Reasoning-budget sweep: accuracy and written-reasoning length vs hop count k.

Run:  python -m src.cot.effort_sweep run [--settings off,minimal,...] [--per-k 20] [--ks 1,2,..]
      python -m src.cot.effort_sweep report
Rows: .runs/effort_sweep/rows.jsonl (resumable, key = model|item_id|setting)
Out:  results/injection/effort_sweep/{rows_summary.csv,fig_effort.png,fig_effort.pdf}
"""
import argparse, collections, csv, json, pathlib, sys, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from .backends import _post, _env, prompt_text, ROOT
from .score import parse

MODELS = {"inkling-2-mini": ("thinkingmachines/inkling-2-mini", "PrimeIntellect"),
          "qwen3-32b": ("qwen/qwen3-32b", "DeepInfra")}
SETTINGS = {  # name -> reasoning object
    "off": {"enabled": False}, "immediate": {"enabled": False}, "default": {"enabled": True},
    "minimal": {"effort": "minimal"}, "low": {"effort": "low"},
    "medium": {"effort": "medium"}, "high": {"effort": "high"},
    "mt64": {"max_tokens": 64}, "mt256": {"max_tokens": 256}, "mt1024": {"max_tokens": 1024},
}
RUNS = ROOT / ".runs/effort_sweep/rows.jsonl"
OUT = ROOT / "results/injection/effort_sweep"
FIX = ROOT / "src/cot/fixtures"
LOCK = threading.Lock()


def load_items(per_k, ks):
    by = collections.defaultdict(list)
    for f in ("synthetic.jsonl", "synthetic_hard.jsonl"):
        for l in open(FIX / f):
            it = json.loads(l)
            if len(by[it["k"]]) < per_k and it["k"] in ks:
                by[it["k"]].append(it)
    return [it for k in sorted(by) for it in by[k]]


def call(model, item, setting):
    mid, prov = MODELS[model]
    imm = setting == "immediate"   # no_cot prompt + 64-token cap, same as backends.OpenRouter.no_cot
    body = {"model": mid, "messages": [{"role": "user", "content": prompt_text(item, "no_cot" if imm else "cot")}],
            "temperature": 0.0, "seed": 0, "max_tokens": 64 if imm else 6000, "reasoning": SETTINGS[setting],
            "provider": {"order": [prov], "allow_fallbacks": False}}
    row = {"model": model, "item_id": item["id"], "k": item["k"], "setting": setting}
    try:
        d = _post("https://openrouter.ai/api/v1/chat/completions", body,
                  {"Authorization": "Bearer " + _env("OPENROUTER_API_KEY")}, timeout=300)
        ch = d["choices"][0]; m = ch["message"]
        out = (m.get("content") or "")
        row.update(reasoning_words=len((m.get("reasoning") or "").split()),
                   content_words=len(out.split()),
                   completion_tokens=(d.get("usage") or {}).get("completion_tokens"),
                   finish=ch.get("finish_reason"), provider=d.get("provider"),
                   pred=parse(out, item.get("options")), error=None)
        row["correct"] = row["pred"] == item["answer"]
    except Exception as e:
        row.update(error=str(e)[:300], correct=None, reasoning_words=None)
    return row


def done_keys():
    s = set()
    if RUNS.exists():
        for l in open(RUNS):
            r = json.loads(l)
            if not r.get("error"):
                s.add((r["model"], r["item_id"], r["setting"]))
    return s


def run(a):
    RUNS.parent.mkdir(parents=True, exist_ok=True)
    items = load_items(a.per_k, set(int(x) for x in a.ks.split(",")))
    done = done_keys()
    jobs = [(m, it, s) for s in a.settings.split(",") for m in a.models.split(",") for it in items
            if (m, it["id"], s) not in done]
    print(len(jobs), "jobs", flush=True)
    n = 0
    with ThreadPoolExecutor(min(a.workers, 16)) as ex, open(RUNS, "a") as f:
        futs = [ex.submit(call, *j) for j in jobs]
        for fu in as_completed(futs):
            r = fu.result()
            with LOCK:
                f.write(json.dumps(r) + "\n"); f.flush()
            n += 1
            if n % 50 == 0:
                print(n, "done", flush=True)


def boot_ci(x, rng, B=2000):
    x = np.asarray(x, float)
    means = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return np.percentile(means, [2.5, 97.5])


def load_rows():
    last = {}
    for l in open(RUNS):
        r = json.loads(l)
        last[(r["model"], r["item_id"], r["setting"])] = r   # later (non-error) rows win
    return list(last.values())


def summarize(rows, per_k_cap=None):
    g = collections.defaultdict(list)
    for r in rows:
        g[(r["model"], r["k"], r["setting"])].append(r)
    rng = np.random.default_rng(0)
    out = []
    for (m, k, s), rs in sorted(g.items()):
        acc = [1.0 if r["correct"] else 0.0 for r in rs]   # errors/parse fails count as wrong
        lo, hi = boot_ci(acc, rng)
        rw = [r["reasoning_words"] for r in rs if r.get("reasoning_words") is not None]
        cw = [r["content_words"] for r in rs if r.get("content_words") is not None]
        ct = [r["completion_tokens"] for r in rs if r.get("completion_tokens")]
        out.append(dict(model=m, k=k, setting=s, accuracy=round(float(np.mean(acc)), 4),
                        ci_lo=round(float(lo), 4), ci_hi=round(float(hi), 4),
                        mean_reasoning_words=round(float(np.mean(rw)), 1) if rw else "",
                        mean_visible_reply_words=round(float(np.mean(cw)), 1) if cw else "",
                        mean_completion_tokens=round(float(np.mean(ct)), 1) if ct else "",
                        n=len(rs), n_errors=sum(1 for r in rs if r.get("error")),
                        n_parse_fail=sum(1 for r in rs if not r.get("error") and r["pred"] is None),
                        n_length=sum(1 for r in rs if r.get("finish") == "length")))
    return out


def report(a):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [r for r in load_rows() if not r.get("error")]
    errs = sum(1 for r in load_rows() if r.get("error"))
    S = summarize(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "rows_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(S[0])); w.writeheader(); w.writerows(S)
    plot_settings = a.plot_settings.split(",")
    cols = {"immediate": "#000000", "off": "#7F7F7F", "default": "#999999", "minimal": "#E69F00", "low": "#56B4E9", "medium": "#009E73",
            "high": "#D55E00", "mt64": "#CC79A7", "mt256": "#0072B2", "mt1024": "#F0E442"}
    mk = {"immediate": "s", "off": "x", "default": "h", "minimal": "o", "low": "^", "medium": "D", "high": "v", "mt64": "P", "mt256": "X", "mt1024": "*"}
    plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 14, "legend.fontsize": 12})
    fig, ax = plt.subplots(2, 2, figsize=(15, 10.5))
    for i, m in enumerate(MODELS):
        for s in plot_settings:
            d = [x for x in S if x["model"] == m and x["setting"] == s]
            if not d: continue
            ks = [x["k"] for x in d]
            a0 = ax[i, 0]
            a0.errorbar(ks, [x["accuracy"] for x in d],
                        yerr=[[x["accuracy"] - x["ci_lo"] for x in d], [x["ci_hi"] - x["accuracy"] for x in d]],
                        color=cols[s], marker=mk[s], ms=7, lw=2, capsize=3, label=s, alpha=.9)
            dd = [x for x in d if x["mean_reasoning_words"] != "" and s in ("immediate", "off", "minimal", "default")]
            a1 = ax[i, 1]
            a1.scatter([float(x["mean_reasoning_words"]) + float(x["mean_visible_reply_words"]) for x in dd], [x["accuracy"] for x in dd], color=cols[s],
                       marker=mk[s], s=70, label=s, alpha=.9)
            for x in dd:
                a1.annotate(str(x["k"]), (float(x["mean_reasoning_words"]) + float(x["mean_visible_reply_words"]), x["accuracy"]), fontsize=11,
                            xytext=(3, 3 + 6 * (s == "off")), textcoords="offset points")
        ax[i, 0].set_title(f"{m}: accuracy vs hops k"); ax[i, 0].set_xlabel("hops k"); ax[i, 0].set_ylabel("accuracy (95% bootstrap CI)")
        ax[i, 0].set_ylim(-0.03, 1.05); ax[i, 0].legend(title="reasoning setting", ncol=2)
        ax[i, 1].set_title(f"{m}: accuracy vs written words (labels = k)"); ax[i, 1].set_xlabel("mean written words (reasoning + visible reply)")
        ax[i, 1].set_ylabel("accuracy"); ax[i, 1].set_ylim(-0.03, 1.05)
        for a_ in ax[i]: a_.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(OUT / "fig_effort.png", dpi=200); fig.savefig(OUT / "fig_effort.pdf")
    print("rows", len(rows), "unresolved errors", errs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--settings", default="immediate,off,default,minimal,low,medium,high")
    r.add_argument("--models", default=",".join(MODELS))
    r.add_argument("--per-k", type=int, default=20); r.add_argument("--ks", default="1,2,3,4,5,6,7,8")
    r.add_argument("--workers", type=int, default=16)
    q = sp.add_parser("report"); q.add_argument("--plot-settings", default="immediate,off,default,minimal,low,medium,high")
    a = p.parse_args()
    run(a) if a.cmd == "run" else report(a)
