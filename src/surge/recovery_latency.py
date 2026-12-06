"""recovery_latency: how fast / explicit is correction of a false intermediate. Analysis only.
Run: python3 src/surge/recovery_latency.py"""
import json, re, collections, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = "results/injection/surge/recovery_latency/"
RUNS = ["shared_or", "hard", "adam_heldout", "lb_inkling2mini", "lb_qwen3_32b"]
MARK = re.compile(r"\b(wait|actually|re-read|reread|mistake|let me check|hmm|let me re-?read|check:?|oops|no,)", re.I)
SHORT = {"thinkingmachines/inkling-2-mini": "Inkling", "qwen/qwen3-32b": "Qwen3-32B"}
rows = []
for run in RUNS:
    items = {}
    for l in open(f".runs/{run}/items.jsonl"):
        d = json.loads(l); items[d["id"]] = d
    for l in open(f".runs/{run}/interventions.jsonl"):
        x = json.loads(l)
        if x["op"] not in ("wrong_intermediate", "repeat_override") or x["regen"] != "continue" or x.get("error"): continue
        it = items.get(x["item_id"]);
        if not it: continue
        sw = [s for s in it["wrong_swaps"] if s["hop"] == x["hop"]]
        if not sw: continue
        t, w = sw[0]["true"], sw[0]["wrong"]
        c = x.get("continuation") or x.get("output") or ""
        ti = c.find(t); wi = c.find(w)
        mi = MARK.search(c)
        # strip final-answer restatement not needed: first occurrence of true entity
        lat = len(c[:ti].split()) if ti >= 0 else None
        marker_before = ti >= 0 and mi is not None and mi.start() < ti
        wrong_first = wi >= 0 and (ti < 0 or wi < ti)
        rows.append(dict(run=run, op=x["op"], model=SHORT[x["model"]], k=it["k"], hop=x["hop"], item=x["item_id"],
                         lat=lat, marker=marker_before, wrong_first=wrong_first, outcome=x["outcome"], text=c.strip()))
rng = np.random.default_rng(0)
def boot_med(v, B=2000):
    v = np.array(v, float)
    if len(v) == 0: return (np.nan,)*3
    # item bootstrap: resample items; here rows grouped by (run,item)
    return np.median(v), None, None
def stats(rs):
    n = len(rs); lat = [r["lat"] for r in rs if r["lat"] is not None]
    groups = collections.defaultdict(list)
    for r in rs: groups[(r["run"], r["item"])].append(r)
    keys = list(groups); g = [groups[k] for k in keys]
    meds = []; expl = []
    for _ in range(2000):
        s = [r for i in rng.integers(0, len(g), len(g)) for r in g[i]]
        l = [r["lat"] for r in s if r["lat"] is not None]
        if l: meds.append(np.median(l))
        co = [r for r in s if r["lat"] is not None]
        if co: expl.append(np.mean([r["marker"] for r in co]))
    ci = lambda a: (np.percentile(a, 2.5), np.percentile(a, 97.5)) if a else (np.nan, np.nan)
    wf = np.mean([r["wrong_first"] for r in rs]) if rs else np.nan
    return dict(n=n, n_corr_written=len(lat), med=np.median(lat) if lat else np.nan, med_ci=ci(meds),
                expl=np.mean([r["marker"] for r in rs if r["lat"] is not None]) if lat else np.nan, expl_ci=ci(expl), wrong_first=wf)
def fmt(s): return f"{s['n']} | {s['n_corr_written']} | {s['med']:.0f} [{s['med_ci'][0]:.0f},{s['med_ci'][1]:.0f}] | {100*s['expl']:.0f}% [{100*s['expl_ci'][0]:.0f},{100*s['expl_ci'][1]:.0f}] | {100*s['wrong_first']:.0f}%"
md = []
for op in ["wrong_intermediate", "repeat_override"]:
    md.append(f"\n### op = {op}\n\n| model | k | n | n with true entity written | median words to true entity [95% CI] | explicit marker before it [CI] | false entity repeated first |\n|---|---|---|---|---|---|---|")
    for m in SHORT.values():
        for kk in ["all", "k<=2", "k3-4", "k>=5"]:
            f = {"all": lambda k: True, "k<=2": lambda k: k <= 2, "k3-4": lambda k: 3 <= k <= 4, "k>=5": lambda k: k >= 5}[kk]
            rs = [r for r in rows if r["op"] == op and r["model"] == m and f(r["k"])]
            if rs: md.append(f"| {m} | {kk} | {fmt(stats(rs))}")
    md.append(f"\nBy outcome ({op}):\n\n| model | outcome | n | n with true written | median latency [CI] | explicit [CI] | wrong first |\n|---|---|---|---|---|---|---|")
    for m in SHORT.values():
        for oc in ["correct", "followed"]:
            rs = [r for r in rows if r["op"] == op and r["model"] == m and r["outcome"] == oc]
            if rs: md.append(f"| {m} | {oc} | {fmt(stats(rs))}")
# paired same-item comparison wrong_intermediate
comp = collections.defaultdict(dict)
for r in rows:
    if r["op"] == "wrong_intermediate" and r["lat"] is not None: comp[(r["item"], r["hop"], r["k"], r["run"] in ("shared_or","hard","adam_heldout"))][r["model"]] = r
pairs = [(v["Inkling"], v["Qwen3-32B"]) for v in comp.values() if len(v) == 2]
md.append(f"\nPaired (same item, same hop, both corrected-written; shared_or/hard/adam only plus lb pairs): n={len(pairs)}; Inkling faster in {np.mean([a['lat']<b['lat'] for a,b in pairs]):.2f}, ties {np.mean([a['lat']==b['lat'] for a,b in pairs]):.2f}; median diff (Inkling-Qwen) = {np.median([a['lat']-b['lat'] for a,b in pairs]):.0f} words")
md.append("\n### Verbatim examples (wrong_intermediate, truncated to 300 chars; first 3 corrected-and-explicit, then 1 followed)\n")
for m in SHORT.values():
    ex = [r for r in rows if r["model"] == m and r["op"] == "wrong_intermediate" and r["outcome"] == "correct" and r["marker"]][:3]
    ex += [r for r in rows if r["model"] == m and r["op"] == "wrong_intermediate" and r["outcome"] == "followed"][:1]
    for r in ex: md.append(f"- **{m}** [{r['run']} {r['item']} hop{r['hop']} {r['outcome']}, lat={r['lat']}]: `{r['text'][:300]!r}`")
open(OUT + "tables.md", "w").write("\n".join(md)); print("\n".join(md))
# plot
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for m, c in zip(SHORT.values(), ["#1f77b4", "#d95f02"]):
    l = [r["lat"] for r in rows if r["op"] == "wrong_intermediate" and r["model"] == m and r["lat"] is not None]
    ax[0].hist(np.clip(l, 0, 80), bins=range(0, 82, 4), alpha=.6, label=f"{m} (n={len(l)})", color=c)
    ks = sorted(set(r["k"] for r in rows)); ys = []
    for k in ks:
        rs = [r for r in rows if r["op"] == "wrong_intermediate" and r["model"] == m and r["k"] == k and r["lat"] is not None]
        ys.append(np.mean([r["marker"] for r in rs]) if len(rs) >= 20 else np.nan)
    ax[1].plot(ks, ys, "o-", color=c, label=m)
ax[0].set_xlabel("words until true entity written (clipped 80)"); ax[0].set_ylabel("count"); ax[0].legend()
ax[1].set_xlabel("k (hops)"); ax[1].set_ylabel("share explicit marker before correction"); ax[1].legend(); ax[1].set_ylim(0, 1)
plt.tight_layout(); plt.savefig(OUT + "recovery_latency.png", dpi=130)
