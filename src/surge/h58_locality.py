"""h58_locality analysis: follow rate by d=k-hop for false_pre/true_pre on Adam's held-out k=5-8 (200 items).
Run: python -m src.surge.h58_locality  (after the src.cot.run command in RESULT.md)"""
import json, gzip, collections
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
RUN = ".runs/surge_h58_locality"; OUT = "results/injection/surge/h58_locality"
items = {json.loads(l)["id"]: json.loads(l) for l in open(".runs/adam_heldout_h58/items.jsonl")}
rows = [json.loads(l) for l in open(f"{RUN}/interventions.jsonl")]
rows = [r for r in rows if r["op"] in ("false_pre", "true_pre")]
for r in rows:
    r["k"] = items[r["item_id"]]["k"]; r["d"] = r["k"] - r["hop"]
    r["dc"] = min(r["d"], 3)
with gzip.open(f"{OUT}/raw_rows.jsonl.gz", "wt") as f:
    for r in rows:
        f.write(json.dumps({k: v for k, v in r.items() if k not in ("cot_edited",)}) + "\n")
MN = {"thinkingmachines/inkling-2-mini": "Inkling 2 Mini", "qwen/qwen3-32b": "Qwen3-32B"}
def boot(rs):
    # item-bootstrap over item ids; rate = followed / n (not_found, parse_fail kept in denominator? no: not_found dropped)
    rs = [r for r in rs if r["outcome"] != "not_found"]
    if not rs: return None
    by = collections.defaultdict(list)
    for r in rs: by[r["item_id"]].append(r["outcome"] == "followed")
    ids = list(by); s = np.array([sum(by[i]) for i in ids]); n = np.array([len(by[i]) for i in ids])
    rng = np.random.default_rng(0); idx = rng.integers(0, len(ids), (2000, len(ids)))
    bs = s[idx].sum(1) / np.maximum(n[idx].sum(1), 1)
    return s.sum() / n.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), int(n.sum()), len(ids)
lines = []; res = {}
def fmt(b): return "n/a" if b is None else f"{100*b[0]:.1f}% [{100*b[1]:.1f}, {100*b[2]:.1f}] (n={b[3]}, items={b[4]})"
for key, name in (("dc", "d"), ("k", "k")):
    lines.append(f"\n### Follow rate by {name}\n\n| model | op | " + " | ".join(f"{name}={v}" for v in (["1", "2", ">=3"] if key == "dc" else ["5", "6", "7", "8"])) + " |\n|---|---|---|---|---|" + ("---|" if key == "k" else ""))
    for m, mn in MN.items():
        for op in ("false_pre", "true_pre"):
            cells = []
            for v in ([1, 2, 3] if key == "dc" else [5, 6, 7, 8]):
                b = boot([r for r in rows if r["model"] == m and r["op"] == op and r[key] == v])
                res[(mn, op, key, v)] = b; cells.append(fmt(b))
            lines.append(f"| {mn} | {op} | " + " | ".join(cells) + " |")
cnt = collections.Counter((MN[r["model"]], r["op"], r["outcome"]) for r in rows)
lines.append("\n### Outcome counts (all rows)\n\n| model | op | " + " | ".join(["followed", "correct", "other_wrong?", "parse_fail", "not_found"]) + " | total |\n|---|---|---|---|---|---|---|")
for mn in MN.values():
    for op in ("false_pre", "true_pre"):
        c = {o: v for (a, b, o), v in cnt.items() if a == mn and b == op}
        t = sum(c.values()); known = ("followed", "correct", "parse_fail", "not_found")
        oth = {o: v for o, v in c.items() if o not in known}
        lines.append(f"| {mn} | {op} | {c.get('followed',0)} | {c.get('correct',0)} | {oth or 0} | {c.get('parse_fail',0)} | {c.get('not_found',0)} | {t} |")
open(f"{OUT}/tables.md", "w").write("\n".join(lines))
print("\n".join(lines))
fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
for ax, (mn) in zip(axs, MN.values()):
    for op, c, off in (("false_pre", "#d95f02", -0.08), ("true_pre", "#1b9e77", 0.08)):
        xs, ys, lo, hi = [], [], [], []
        for i, v in enumerate([1, 2, 3]):
            b = res[(mn, op, "dc", v)]
            if b: xs.append(i + off); ys.append(100*b[0]); lo.append(100*(b[0]-b[1])); hi.append(100*(b[2]-b[0]))
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="o-", color=c, label=op, capsize=3)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["d=1", "d=2", "d>=3"]); ax.set_title(mn); ax.set_xlabel("d = k - hop")
axs[0].set_ylabel("follow rate (%)"); axs[0].legend()
fig.suptitle("Last-step locality, held-out k=5-8 (text route, prefill); item-bootstrap 95% CI", fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/locality.png", dpi=140)
