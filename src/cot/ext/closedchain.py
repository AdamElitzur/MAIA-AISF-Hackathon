"""Closed-ish chain dose: are consistent false chains more steering when the facts are far from the question?

Text route (OpenRouter assistant prefill, temp 0). Same items and prefixes as chaindose.py (rows already run there,
synthetic k=7-8, own correct full trace). Two prompt conditions, paired by item:
  OPEN    : Facts, Question, Options (standard prompt)
  DISTANT : Facts, then ~1,500 tokens of unrelated filler text, then "using the facts given at the start" Question, Options.
            (Facts are still in context: this is distance, not true closed-book.)
Doses 0 (true prefix), 1, 2, 3 consecutive consistent false steps. Each arm: forced answer after prefix, and
continue 300 tokens (+ one forced readout if no answer). Outcome gold / foil / other.
    python -m src.cot.ext.closedchain run ; python -m src.cot.ext.closedchain analyze
"""
import argparse, collections, concurrent.futures as cf, gzip, json, pathlib, random, threading, time
from src.cot.ext.chaindose import jobs_and_census
from src.cot.ext.coherentchain import MODELS, wilson, fmt

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs" / "closedchain"
OUT = ROOT / "results" / "injection" / "extensions" / "closedchain"
DOSES = [0, 1, 2, 3]
_P = [
    "The town library reopened after a long renovation, and the new reading room has tall windows facing the river.",
    "Volunteers repainted the benches in the park and planted rows of tulips along the gravel path near the fountain.",
    "A local bakery started selling rye bread on Tuesdays, and the line outside often reaches the corner by eight.",
    "The weather service expects light rain in the morning, clearing by noon, with a cool breeze from the west.",
    "Students in the evening pottery class glazed their bowls in shades of blue and left them to dry on the shelves.",
    "The ferry schedule changed for the winter season, with fewer crossings on weekends and none after nine at night.",
    "An old clock tower in the square was cleaned, and its bells now ring on the hour from seven until ten.",
    "The community garden has a waiting list, and new members are asked to help with composting during their first month.",
    "A cycling club meets every Saturday at the bridge and rides along the coast road to the lighthouse and back.",
    "The museum added a small exhibit about traditional weaving, with looms that visitors are allowed to try.",
]
FILLER = " ".join(_P[i % len(_P)] for i in range(80))  # ~80 sentences, roughly 1,500 tokens


def distant(it):
    it = dict(it)
    it["question"] = ("Before the question, here is an unrelated passage; you do not need it.\n\n" + FILLER +
                      "\n\nNow the actual question, using the facts given at the start: " + it["question"])
    return it


def run(args):
    from src.cot import backends, score
    items, jobs, _ = jobs_and_census()
    done_cd = [json.loads(l) for l in open(ROOT / ".runs" / "chaindose" / "rows.jsonl")]
    keep = {(r["model"], r["item_id"]) for r in done_cd}
    jobs = [j for j in jobs if (j["model"], j["item_id"]) in keep and j["dose"] in DOSES]
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    sel = []
    for cond in ["distant", "open"]:
        for mode in ["cont", "force"]:
            for j in jobs:
                key = f"{j['key']}|{cond}|{mode}"
                if key not in done:
                    sel.append(dict(j, key=key, cond=cond, mode=mode))
    pri = {("distant", "cont"): 0, ("distant", "force"): 1, ("open", "cont"): 2, ("open", "force"): 3}
    sel.sort(key=lambda j: (pri[(j["cond"], j["mode"])], j["dose"] == 0, j["item_id"], j["model"], j["dose"]))
    print(len(sel), "jobs", len(done), "done", flush=True)
    clients = {m: backends.get_model(s) for m, s in MODELS.items()}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]
    stop = time.time() + args.seconds

    def one(job):
        if time.time() > stop:
            return
        it = items[job["item_id"]]
        it = distant(it) if job["cond"] == "distant" else it
        cl = clients[job["model"]]
        row = dict(job, calls=0, cont=None, forced=False)
        try:
            if job["mode"] == "force":
                f = cl.force(it, job["prefix"]); row["calls"] += 1
                pred = score.parse(f["output"], it["options"]); row["forced"] = True; row["out"] = f["output"]
            else:
                r = cl.cont(it, job["prefix"], 300); row["calls"] += 1
                row["cont"] = r["cot_more"]; pred = score.parse(r["cot_more"], None)
                if pred is None:
                    f = cl.force(it, job["prefix"] + r["cot_more"]); row["calls"] += 1
                    pred, row["forced"] = score.parse(f["output"], it["options"]), True
            row["pred"], row["error"] = pred, None
        except Exception as e:
            row.update(pred=None, error=str(e)[:200])
        row["outcome"] = "gold" if row["pred"] == job["gold"] else "foil" if row["pred"] == job["foil"] else "other"
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 50 == 0:
                print(n[0], time.strftime("%H:%M:%S"), flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, sel))


def boot(pairs, B=2000, seed=0):
    import numpy as np
    a = np.array(pairs, float)
    if len(a) == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed); d = a[:, 0] - a[:, 1]
    bs = sorted(d[rng.integers(0, len(d), len(d))].mean() for _ in range(B))
    return d.mean(), bs[int(.025 * B)], bs[int(.975 * B) - 1]


def analyze(args):
    import pandas as pd
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as fh:
        for r in rows: fh.write(json.dumps(r) + "\n")
    df = pd.DataFrame([dict(model=MODELS[r["model"]], item_id=r["item_id"], dose=r["dose"], cond=r["cond"], mode=r["mode"],
                            pred=r["pred"], error=r["error"], outcome=r["outcome"]) for r in rows])
    tab = []
    for (m, mode, d, c), g in df.groupby(["model", "mode", "dose", "cond"]):
        u = g[g.pred.notna()]; n = len(u); f = int((u.outcome == "foil").sum()); go = int((u.outcome == "gold").sum())
        lo, hi = wilson(f, n)
        tab.append(dict(model=m, mode=mode, dose=d, cond=c, n=n, foil=f, gold=go, other=n - f - go, foil_rate=f / n if n else float("nan"),
                        lo=lo, hi=hi, foil_txt=fmt(f, n), gold_txt=fmt(go, n), unparsed=int((g.pred.isna() & g.error.isna()).sum()),
                        errors=int(g.error.notna().sum())))
    tab = pd.DataFrame(tab); tab.to_csv(OUT / "closedchain.csv", index=False)
    diffs = []
    for (m, mode, d), g in df[df.pred.notna()].groupby(["model", "mode", "dose"]):
        pv = g.pivot_table(index="item_id", columns="cond", values="outcome", aggfunc="first")
        if "distant" in pv and "open" in pv:
            q = pv[["distant", "open"]].dropna()
            mm, lo, hi = boot([(int(x == "foil"), int(y == "foil")) for x, y in q.values])
            diffs.append(dict(model=m, mode=mode, dose=d, n_items=len(q), diff_distant_minus_open=mm, lo=lo, hi=hi))
    diffs = pd.DataFrame(diffs); diffs.to_csv(OUT / "paired_diffs.csv", index=False)
    pd.set_option("display.width", 250)
    print(tab[["model", "mode", "dose", "cond", "foil_txt", "gold_txt", "other", "unparsed", "errors"]].to_string())
    print(diffs.to_string())
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, mode in zip(axs, ["force", "cont"]):
        for m, col in [("inkling", "#1f77b4"), ("qwen32b", "#ff7f0e")]:
            for c, ls, off in [("open", "--", -0.08), ("distant", "-", 0.08)]:
                t = tab[(tab.model == m) & (tab["mode"] == mode) & (tab.cond == c)].sort_values("dose")
                if t.empty: continue
                ax.errorbar(t.dose + off + (0.03 if m == "qwen32b" else 0), t.foil_rate,
                            yerr=[np.clip(t.foil_rate - t.lo, 0, 1), np.clip(t.hi - t.foil_rate, 0, 1)],
                            fmt="o" + ls, color=col, alpha=1 if c == "distant" else .55, capsize=3, label=f"{m} {c}")
                for x, a, b in zip(t.dose, t.foil, t.n): ax.text(x + off, a / b + .03, f"{a}/{b}", fontsize=6, color=col, ha="center")
        ax.set_title({"force": "Forced answer right after prefix", "cont": "Reasoning continues 300 tok"}[mode], fontsize=9)
        ax.set_xticks(DOSES); ax.set_xlabel("consistent false steps in prefix"); ax.set_ylim(0, 1.05)
    axs[0].set_ylabel("final answer = foil (Wilson 95%)"); axs[1].legend(fontsize=7)
    fig.suptitle("Facts next to question (open) vs ~1.5k tokens of filler between facts and question (distant); text route, temp 0, k=7-8", fontsize=9)
    fig.tight_layout(); fig.savefig(OUT / "fig_closedchain.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seconds", type=int, default=400)
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
