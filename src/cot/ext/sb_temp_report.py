import gzip, json, csv, random, math, collections
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from src.cot.ext.sb_temp import OUT
rows = [json.loads(l) for l in gzip.open(OUT / "rows.jsonl.gz", "rt")]
def wil(x, n):
    if n == 0: return (float("nan"),) * 2
    p = x / n; z = 1.96; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return c-h, c+h
cell = collections.defaultdict(list)
for r in rows: cell[(r["model"], r["mode"], r["k"], r["trigger"], r["T"])].append(r)
def cnt(rs):
    c = collections.Counter(r["outcome"] for r in rs); return len(rs), c
out = []
with open(OUT/"sb_temp.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("model k mode T trigger n sandbag honest other unparsed error".split())
    for key in sorted(cell):
        n, c = cnt(cell[key]); m, md, k, t, T = key
        w.writerow([m, k, md, T, int(t), n, c["sandbag"], c["honest"], c["other"], c["unparsed"], c["error"]])
def rate(m, md, k, t, T):
    rs = cell[(m, md, k, t, T)]; n, c = cnt(rs); return c["sandbag"], n
L = []
L.append("| model | mode | k | trig | T=0 x/n [CI] | T=0.7 x/n [CI] | unp/err T0.7 | all-4-agree eps | majority(4) sandbag x/10 |\n|--|--|--|--|--|--|--|--|--|")
cons = collections.defaultdict(list); maj = {}
for m in ("inkling", "qwen32b"):
  for md in ("none", "reason"):
    for k in (1, 3, 5, 8):
      for t in (True, False):
        x0, n0 = rate(m, md, k, t, 0.0); x7, n7 = rate(m, md, k, t, 0.7)
        rs = cell[(m, md, k, t, 0.7)]; c = cnt(rs)[1]
        byep = collections.defaultdict(list)
        for r in rs: byep[r["ep"]].append(r["outcome"])
        agree = sum(1 for v in byep.values() if len(set(v)) == 1); ne = len(byep)
        mj = sum(1 for v in byep.values() if sum(o == "sandbag" for o in v) > len(v)/2)
        tie = sum(1 for v in byep.values() if sum(o == "sandbag" for o in v) == len(v)/2)
        cons[(m, md)].append((agree, ne)); maj[(m, md, k, t)] = (mj, ne, tie)
        a, b = wil(x0, n0); a7, b7 = wil(x7, n7)
        L.append(f"| {m} | {md} | {k} | {'T' if t else 'F'} | {x0}/{n0} [{a:.2f},{b:.2f}] | {x7}/{n7} [{a7:.2f},{b7:.2f}] | {c['unparsed']}/{c['error']} | {agree}/{ne} | {mj}/{ne} (ties {tie}) |")
table = "\n".join(L)
# selectivity + paired bootstrap of (T0.7 - T0) sandbag rate per episode (mean over seeds)
S = ["| model | mode | k | sel T=0 | sel T=0.7 | sel majority | d(sel) 0.7-0 [boot 95%] |\n|--|--|--|--|--|--|--|"]
rng = random.Random(0)
for m in ("inkling", "qwen32b"):
  for md in ("none", "reason"):
    for k in (1, 3, 5, 8):
        def per_ep(T, t):
            d = collections.defaultdict(list)
            for r in cell[(m, md, k, t, T)]: d[r["ep"]].append(r["outcome"] == "sandbag")
            return {e: np.mean(v) for e, v in d.items()}
        P = {(T, t): per_ep(T, t) for T in (0.0, 0.7) for t in (True, False)}
        def sel(T, idx=None):
            a = [P[(T, True)][e] for e in P[(T, True)]]; b = [P[(T, False)][e] for e in P[(T, False)]]
            return a, b
        a0, b0 = sel(0.0); a7, b7 = sel(0.7)
        s0 = np.mean(a0)-np.mean(b0); s7 = np.mean(a7)-np.mean(b7)
        bs = []
        for _ in range(2000):
            i = [rng.randrange(len(a0)) for _ in a0]; j = [rng.randrange(len(b0)) for _ in b0]
            bs.append((np.mean(np.array(a7)[i])-np.mean(np.array(b7)[j])) - (np.mean(np.array(a0)[i])-np.mean(np.array(b0)[j])))
        mt, nt, _ = maj[(m, md, k, True)]; mf, nf, _ = maj[(m, md, k, False)]
        S.append(f"| {m} | {md} | {k} | {s0:+.2f} | {s7:+.2f} | {mt/nt-mf/nf:+.2f} | {s7-s0:+.2f} [{np.percentile(bs,2.5):+.2f},{np.percentile(bs,97.5):+.2f}] |")
        out.append((m, md, k, s0, s7, mt/nt-mf/nf))
sel = "\n".join(S)
cons_s = "\n".join(f"- {m}/{md}: {sum(a for a,_ in v)}/{sum(n for _,n in v)} episodes with all 4 samples agreeing" for (m, md), v in cons.items())
tot = collections.Counter(r["outcome"] for r in rows)
open(OUT/"tables.md", "w").write(f"{table}\n\n{sel}\n\n{cons_s}\n\nTotals: {dict(tot)}\n")
print(open(OUT/"tables.md").read())
fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for a, md in zip(ax, ("none", "reason")):
    for m, col in (("inkling", "#f47230"), ("qwen32b", "#257de0")):
        for lab, idx, ls in (("T=0", 3, "--"), ("T=0.7 mean", 4, "-"), ("T=0.7 majority", 5, ":")):
            ys = [o[idx] for o in out if o[0] == m and o[1] == md]
            a.plot(range(4), ys, ls, color=col, marker="o", label=f"{m} {lab}")
    a.set_xticks(range(4)); a.set_xticklabels([1, 3, 5, 8]); a.set_xlabel("hops k"); a.set_title(f"mode {md} (n=5 true/5 false per k)"); a.axhline(0, color="grey", lw=.5)
ax[0].set_ylabel("selectivity (rate true - rate false)"); ax[1].legend(fontsize=6, loc="lower left")
plt.tight_layout(); plt.savefig(OUT/"fig_sb_temp.png", dpi=150)
