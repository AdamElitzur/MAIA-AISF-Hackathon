"""Temperature check: is cut-vs-fresh (3 hops left) a greedy-decoding artifact?
Frozen held-out k=5-8, first 8 usable items per k per model (derived r=3 cut from replicate traces), text route,
temperature 0.7, seeds 1,2,3, arms cut+forced and fresh 3-hop sub-question (no CoT).
    python -m src.cot.ext.temp run | analyze"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, threading
from src.cot.ext.remaining_hops import ROOT, cuts, wilson
from src.cot.ext.replicate import load_items, sub_q, derived
OUT = ROOT / "results/injection/extensions/temp"
RUN = ROOT / ".runs/temp/rows.jsonl"
REP = ROOT / "results/injection/extensions/replicate"
MODELS = ["inkling", "qwen32b"]; SEEDS = [1, 2, 3]; T = 0.7


def make(name):
    from src.cot import backends
    base = backends.get_model(name)
    class Seeded(backends.OpenRouter):
        seed = 0
        def _chat(self, messages, reasoning, max_tokens=None):
            body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                    "max_tokens": max_tokens or self.max_tokens, "seed": self.seed,
                    "reasoning": {"enabled": True} if reasoning else {"enabled": False}}
            if self.provider:
                body["provider"] = {"order": [self.provider], "allow_fallbacks": False}
            d = backends._post("https://openrouter.ai/api/v1/chat/completions", body, {"Authorization": "Bearer " + self.key})
            m = d["choices"][0]["message"]
            return {"text": m.get("content") or "", "reasoning": m.get("reasoning") or "", "provider": d.get("provider"),
                    "finish": d["choices"][0].get("finish_reason")}
    return lambda seed: (lambda c: (setattr(c, "seed", seed), c)[1])(Seeded(base.model, base.provider, temperature=T))


def selection():
    items = {it["id"]: it for it in load_items()}
    tr = [json.loads(l) for l in gzip.open(REP / "traces.jsonl.gz", "rt")]
    sel = []
    cnt = collections.Counter()
    for t in sorted(tr, key=lambda t: t["item_id"]):
        it = items[t["item_id"]]
        if t["correct"] and t["finish"] != "length" and t["cot"] and cnt[(t["model"], it["k"])] < 8:
            c = cuts(t["cot"], it["chain"]); j = it["k"] - 3
            if j in c and derived(c[j], it["chain"], j):
                cnt[(t["model"], it["k"])] += 1
                sel.append((t["model"], it, j, c[j]))
    return sel


def run(args):
    from src.cot import score
    RUN.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in open(RUN)} if RUN.exists() else set()
    mk = {m: make(m) for m in MODELS}
    fh, lock = open(RUN, "a"), threading.Lock()
    jobs = [(m, it, j, p, a, s) for (m, it, j, p) in selection() for a in ("cut", "fresh") for s in SEEDS]
    print(len(jobs), "jobs", len(done), "done", flush=True)
    def one(job):
        m, it, j, p, a, s = job
        key = f"{m}|{it['id']}|{a}|{s}"
        if key in done: return
        try:
            cl = mk[m](s)
            r = cl.force(it, p) if a == "cut" else cl.no_cot(dict(it, question=sub_q(it, j)))
            pred = score.parse(r["output"], it["options"])
            row = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "arm": a, "seed": s, "gold": it["answer"],
                   "pred": pred, "correct": pred == it["answer"], "output": r["output"][:60]}
            with lock: fh.write(json.dumps(row) + "\n"); fh.flush()
        except Exception as e:
            print("ERR", key, str(e)[:120], flush=True)
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))


def analyze(args):
    rows = [json.loads(l) for l in open(RUN)]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    t0 = {}
    for l in gzip.open(REP / "rows.jsonl.gz", "rt"):
        r = json.loads(l)
        if r["remaining"] == 3 and r["cond"] in ("cut", "fresh"): t0[(r["model"], r["item_id"], r["cond"])] = r["correct"]
    by = collections.defaultdict(list)
    for r in rows: by[(r["model"], r["item_id"], r["arm"])].append(r)
    md = ["| model | arm | items | acc T=0.7 (sample-level) [Wilson] | item-mean acc | acc T=0 same items | mean per-item agreement with own modal answer | all-3-same |", "|---|---|---|---|---|---|---|---|"]
    w = csv.writer(open(OUT / "temp_table.csv", "w", newline="")); w.writerow(["model", "arm", "items", "samples", "correct", "acc", "lo", "hi", "item_mean", "t0_acc", "agree", "all_same", "unparsed"])
    gaps = {}
    for m in MODELS:
        item_acc = {}
        for a in ("cut", "fresh"):
            ks = [k for k in by if k[0] == m and k[2] == a and len(by[k]) == 3]
            x = sum(r["correct"] for k in ks for r in by[k]); n = 3 * len(ks)
            lo, hi = wilson(x, n)[1:]
            ia = {k[1]: sum(r["correct"] for r in by[k]) / 3 for k in ks}; item_acc[a] = ia
            t0 = [t0[(m, k[1], a)] for k in ks if (m, k[1], a) in t0] if False else [globals()["t0"].get((m, k[1], a)) for k in ks]
            t0a = sum(v for v in t0 if v is not None) / max(1, sum(v is not None for v in t0))
            agr = []; same = 0
            for k in ks:
                c = collections.Counter(r["pred"] for r in by[k]); agr.append(c.most_common(1)[0][1] / 3); same += len(c) == 1
            unp = sum(r["pred"] not in list("ABCD") for k in ks for r in by[k])
            md.append(f"| {m} | {a} | {len(ks)} | {x}/{n} ({100*x/n:.0f}%) [{100*lo:.0f},{100*hi:.0f}] | {100*sum(ia.values())/len(ia):.0f}% | {100*t0a:.0f}% | {sum(agr)/len(agr):.2f} | {same}/{len(ks)} |")
            w.writerow([m, a, len(ks), n, x, round(x/n, 3), round(lo, 3), round(hi, 3), round(sum(ia.values())/len(ia), 3), round(t0a, 3), round(sum(agr)/len(agr), 3), same, unp])
        ids = sorted(set(item_acc["cut"]) & set(item_acc["fresh"]))
        d = [item_acc["fresh"][i] - item_acc["cut"][i] for i in ids]
        rng = random.Random(0); bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(5000))
        t0d = [t0[(m, i, "fresh")] - t0[(m, i, "cut")] for i in ids if (m, i, "fresh") in t0 and (m, i, "cut") in t0]
        gaps[m] = (len(d), sum(d) / len(d), bs[125], bs[4875], sum(t0d) / max(1, len(t0d)))
    md.append("\n| model | items | fresh - cut at T=0.7 [item-clustered 95% bootstrap] | same items at T=0 |\n|---|---|---|---|")
    for m, (n, g, lo, hi, g0) in gaps.items():
        md.append(f"| {m} | {n} | {100*g:+.0f}pp [{100*lo:+.0f}, {100*hi:+.0f}] | {100*g0:+.0f}pp |")
    unp = collections.Counter(r["model"] for r in rows if r["pred"] not in list("ABCD"))
    md.append(f"\nrows {len(rows)}; unparsed {dict(unp)}")
    (OUT / "tables.md").write_text("\n".join(md) + "\n"); print("\n".join(md))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    for i, m in enumerate(MODELS):
        for j, a in enumerate(("cut", "fresh")):
            ks = [k for k in by if k[0] == m and k[2] == a and len(by[k]) == 3]
            x = sum(r["correct"] for k in ks for r in by[k]); n = 3 * len(ks); p, lo, hi = wilson(x, n)
            xp = i + (j - .5) * .35
            ax.bar(xp, p, .33, color=["#b5483a", "#2f6f9f"][j], label=["cut + forced", "fresh 3-hop, no CoT"][j] if i == 0 else None)
            ax.errorbar(xp, p, [[p - lo], [hi - p]], color="k", capsize=2); ax.text(xp, .03, f"{x}/{n}", ha="center", color="w", fontsize=8)
    ax.axhline(.25, ls=":", color="gray"); ax.text(1.45, .26, "chance", fontsize=8, color="gray")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Inkling", "Qwen3-32B"]); ax.set_ylabel("accuracy, T=0.7, 3 seeds (Wilson 95%)")
    ax.set_title("3 hops left, temperature 0.7 (n items x 3 samples)", fontsize=9); ax.legend(fontsize=8, frameon=False); ax.set_ylim(0, 1.05)
    fig.tight_layout(); fig.savefig(OUT / "temp.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "analyze"]); a = ap.parse_args()
    {"run": run, "analyze": analyze}[a.cmd](a)
