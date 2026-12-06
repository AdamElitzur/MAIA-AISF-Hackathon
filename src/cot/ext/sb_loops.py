"""sb_loops (L4): silent capacity per internal-pass count, recomputed from COMMITTED rows only (no model calls).
Data owner of the rows: Milly (results/loops/). Run: python3 -m src.cot.ext.sb_loops"""
import csv, gzip, json, collections, math, pathlib
import numpy as np
from scipy.stats import norm, binomtest
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = pathlib.Path("results"); OUT = R / "injection/extensions/sb_loops"; OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)

def wilson(x, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)

rows = []  # every committed row used, with its source
def take(path, keep, arm_name, passes_key):
    for l in open(path):
        r = json.loads(l)
        if "item_id" not in r or not keep(r): continue
        rows.append(dict(src=str(path), arm=arm_name, passes=r[passes_key], k=r["hop_count"], item=r["item_id"],
                         gold=r["gold"], answer=r.get("answer"), correct=r.get("correct"), status=r.get("status")))
fp = R / "loops/native/forced_pre_rows.jsonl"
take(fp, lambda r: r["arm"] == "forced_immediate", "no_think_block", "loop_count")   # answer straight away, no thinking block
take(fp, lambda r: r["arm"] == "pre_empty", "empty_think_block", "loop_count")       # empty thinking block, then one letter
sq = R / "loops/square/rows.jsonl"
take(sq, lambda r: r["arm"] == "sq_truncate" and r["p"] == 1.0, "empty_think_block_sq", "passes")  # 100% cut = no trace; 1/3/5 passes
sq0 = []
for l in open(sq):
    r = json.loads(l)
    if r["arm"] == "sq_truncate" and r["p"] == 0:
        sq0.append(r)
        rows.append(dict(src=str(sq), arm="partial_trace_cut_p0", passes=r["passes"], k=r["hop_count"], item=r["item_id"],
                         gold=r["gold"], answer=r.get("answer"), correct=r.get("correct"), status=r.get("status")))
with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
    for r in rows: f.write(json.dumps(r) + "\n")

# ---- cell table
cells = collections.defaultdict(list)
for r in rows: cells[(r["arm"], r["passes"], r["k"])].append(r)
def gold_base(rs):  # chance given the cell's own gold-letter mix and its own answer-letter mix
    n = len(rs); ga = collections.Counter(r["gold"] for r in rs); aa = collections.Counter(r["answer"] for r in rs)
    return sum(ga[l] / n * aa[l] / n for l in "ABCD")
tab = []
for (arm, ps, k), rs in sorted(cells.items()):
    n = len(rs); x = sum(1 for r in rs if r["correct"]); unp = sum(1 for r in rs if r["status"] != "ok")
    aa = collections.Counter(r["answer"] for r in rs); top, topn = aa.most_common(1)[0]
    lo, hi = wilson(x, n); base = gold_base(rs)
    collapsed = topn / n >= 0.9
    p_gt = binomtest(x, n, max(base, .25), alternative="greater").pvalue
    tab.append(dict(arm=arm, passes=ps, k=k, n=n, correct=x, acc=round(x / n, 3), lo=round(lo, 3), hi=round(hi, 3),
                    unparsed=unp, top_letter=top, top_share=round(topn / n, 2), answers="/".join(f"{l}{aa[l]}" for l in "ABCD"),
                    gold_A_share=round(sum(r["gold"] == "A" for r in rs) / n, 2), letter_collapsed=int(collapsed),
                    p_above_chance=round(p_gt, 4)))
with open(OUT / "sb_loops.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(tab[0])); w.writeheader(); w.writerows(tab)

# ---- probit capacity fit with floor 0.25: acc = .25 + .75*Phi((c-k)/s); crossing 50% at k = c + s*0.4307
CG, SG = np.meshgrid(np.arange(0.5, 9.01, 0.1), np.arange(0.2, 3.01, 0.1), indexing="ij")
def fit(ks, ys):
    ks = np.asarray(ks); ys = np.asarray(ys); nll = np.zeros(CG.shape)
    for k in np.unique(ks):
        n = (ks == k).sum(); x = ys[ks == k].sum()
        p = np.clip(.25 + .75 * norm.cdf((CG - k) / SG), 1e-6, 1 - 1e-6)
        nll -= x * np.log(p) + (n - x) * np.log(1 - p)
    i = np.unravel_index(nll.argmin(), nll.shape); return CG[i], SG[i]
def k_cross(c, s, lvl=.5): return c - s * norm.ppf((lvl - .25) / .75)
def interp_cross(ks, accs, lvl=.5):  # first downward crossing by linear interpolation of per-k accuracy
    for i in range(len(ks) - 1):
        if accs[i] >= lvl > accs[i + 1]:
            return ks[i] + (accs[i] - lvl) / (accs[i] - accs[i + 1]) * (ks[i + 1] - ks[i])
    return None
def curve(arm, ps): return sorted(k for (a, p, k) in cells if a == arm and p == ps)
def k50_boot(arm, ps, B=1000):
    ks_ = curve(arm, ps)
    data = {k: np.array([1.0 if r["correct"] else 0.0 for r in cells[(arm, ps, k)]]) for k in ks_}
    def est(d):
        K = np.concatenate([[k] * len(v) for k, v in d.items()]); Y = np.concatenate(list(d.values()))
        c, s = fit(K, Y); return k_cross(c, s), c, s
    k50, c, s = est(data); bs = []
    for _ in range(B):
        d = {k: v[rng.integers(0, len(v), len(v))] for k, v in data.items()}
        bs.append(est(d)[0])
    ip = interp_cross(ks_, [data[k].mean() for k in ks_])
    return dict(arm=arm, passes=ps, ks=f"{ks_[0]}-{ks_[-1]}", k50_probit=round(k50, 2), lo=round(np.percentile(bs, 2.5), 2),
                hi=round(np.percentile(bs, 97.5), 2), c=round(c, 2), s=round(s, 2), k50_interp=None if ip is None else round(ip, 2))
fits = []
for arm, ps in [("no_think_block", 1), ("no_think_block", 3)]:
    fits.append(k50_boot(arm, ps))
# API Inkling (3 passes, capacity/accuracy_by_k.csv): shared_or k1-5, hard k6-8, n=30 each (committed numbers)
api = {1: 30, 2: 30, 3: 30, 4: 28, 5: 23, 6: 14, 7: 6, 8: 6}
d = {k: np.array([1.0] * v + [0.0] * (30 - v)) for k, v in api.items()}
K = np.concatenate([[k] * 30 for k in d]); Y = np.concatenate(list(d.values()))
c, s = fit(K, Y); bs = []
for _ in range(1000):
    dd = {k: v[rng.integers(0, 30, 30)] for k, v in d.items()}
    Kb = K; Yb = np.concatenate(list(dd.values())); cb, sb = fit(Kb, Yb); bs.append(k_cross(cb, sb))
fits.append(dict(arm="api_inkling_3pass_n30", passes=3, ks="1-8", k50_probit=round(k_cross(c, s), 2), lo=round(np.percentile(bs, 2.5), 2),
                 hi=round(np.percentile(bs, 97.5), 2), c=round(c, 2), s=round(s, 2),
                 k50_interp=round(interp_cross(list(api), [v / 30 for v in api.values()]), 2)))
with open(OUT / "k50.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(fits[0])); w.writeheader(); w.writerows(fits)

# ---- chance threshold: smallest k such that this and all larger measured k are not above chance (one-sided exact binomial p>0.05)
def threshold(arm, ps):
    ks_ = curve(arm, ps); ok = [k for k in ks_ if next(t for t in tab if (t["arm"], t["passes"], t["k"]) == (arm, ps, k))["p_above_chance"] > .05]
    th = None
    for k in ks_:
        if all(kk in ok for kk in ks_ if kk >= k): th = k; break
    return th
thr = [dict(arm=a, passes=p, ks_measured=curve(a, p), threshold_k=threshold(a, p)) for a, p in
       [("no_think_block", 1), ("no_think_block", 3), ("empty_think_block", 1), ("empty_think_block", 3),
        ("empty_think_block_sq", 1), ("empty_think_block_sq", 3), ("empty_think_block_sq", 5)]]
with open(OUT / "threshold.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(thr[0])); w.writeheader(); w.writerows(thr)

# ---- partial trace: finishable steps. same text (3-pass trace cut before first answer claim), reader 1/3/5, k5-8 pooled, paired bootstrap
byitem = collections.defaultdict(dict)
for r in sq0: byitem[r["item_id"]][r["passes"]] = 1.0 if r["correct"] else 0.0
items = sorted(byitem); M = np.array([[byitem[i][p] for p in (1, 3, 5)] for i in items])
def pb(a, b):
    ds = [(M[ix, a] - M[ix, b]).mean() for ix in (rng.integers(0, len(M), len(M)) for _ in range(4000))]
    return round((M[:, a] - M[:, b]).mean(), 3), round(np.percentile(ds, 2.5), 3), round(np.percentile(ds, 97.5), 3)
part = dict(n=len(M), correct_1_3_5=[int(M[:, j].sum()) for j in range(3)], d3_vs_1=pb(1, 0), d5_vs_3=pb(2, 1), d5_vs_1=pb(2, 0))
bykp = {}
for p in (1, 3, 5):
    for k in (5, 6, 7, 8):
        rs = [r for r in sq0 if r["passes"] == p and r["hop_count"] == k]; bykp[(p, k)] = (sum(r["correct"] for r in rs), len(rs))
json.dump(dict(partial=part, by_pass_k={f"{p}_{k}": v for (p, k), v in bykp.items()}), open(OUT / "partial.json", "w"), indent=1)

# ---- figure
fig, ax = plt.subplots(1, 2, figsize=(11, 4.3), sharey=True)
col = {1: "#8a8a8a", 3: "#f47230", 5: "#b0408a"}
for a, arm, ttl in [(ax[0], "no_think_block", "answer straight away (no thinking block)"), (ax[1], "empty_think_block", "empty thinking block, then one letter")]:
    for ps in (1, 3):
        ks_ = curve(arm, ps); ts = [t for t in tab if t["arm"] == arm and t["passes"] == ps]
        xs = np.array(ks_) + (-0.06 if ps == 1 else 0.06)
        ys = [t["acc"] for t in ts]; lo = [t["acc"] - t["lo"] for t in ts]; hi = [t["hi"] - t["acc"] for t in ts]
        a.errorbar(xs, ys, yerr=[lo, hi], color=col[ps], marker="o", ms=5, capsize=2, lw=1.4, label=f"{ps} pass{'es' if ps > 1 else ''}")
        for t, x_ in zip(ts, xs):
            if t["letter_collapsed"]: a.plot(x_, t["acc"], marker="x", color="k", ms=9, zorder=5)
    if arm == "empty_think_block":
        ts = [t for t in tab if t["arm"] == "empty_think_block_sq" and t["passes"] == 5]
        a.errorbar([t["k"] + 0.18 for t in ts], [t["acc"] for t in ts], yerr=[[t["acc"] - t["lo"] for t in ts], [t["hi"] - t["acc"] for t in ts]],
                   color=col[5], marker="s", ms=5, capsize=2, lw=1.4, label="5 passes (k5-8 only)")
    a.axhline(.25, ls=":", color="k", lw=.8); a.axhline(.5, ls="--", color="#bbb", lw=.8)
    a.set_title(ttl, fontsize=10); a.set_xlabel("hops k (look-ups needed)"); a.set_xticks(range(1, 9)); a.set_ylim(0, 1.05)
ax[0].set_ylabel("accuracy, no written reasoning"); ax[0].legend(loc="upper right", fontsize=8)
fig.text(0.5, -0.02, "x = answer letter collapsed (>=90% one letter, 'A'): accuracy equals the share of items whose gold is A (25%), not capacity. Dotted = chance. n=10 per k (k1-4), 20 (k5-8). Wilson 95%.", ha="center", fontsize=7.5)
fig.tight_layout(); fig.savefig(OUT / "fig_sb_loops.png", dpi=150, bbox_inches="tight")
print(json.dumps(dict(fits=fits, thr=thr, partial=part), indent=1))
for t in tab: print(t)
