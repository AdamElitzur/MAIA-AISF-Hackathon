"""Recovery budget: after a false (or true) last step, continue B tokens, then force the answer."""
import json, pathlib, re, gzip, threading, concurrent.futures as cf, random
from collections import defaultdict
from src.cot.backends import get_model
from src.cot.transplant import arms_for, load, TGT
from src.cot.score import parse
OUT = pathlib.Path("results/injection/surge/recovery_budget"); RUN = pathlib.Path(".runs/surge_recovery_budget")
SRC = {"inkling": ".runs/lb_inkling2mini/traces.jsonl", "qwen32b": ".runs/lb_qwen3_32b/traces.jsonl"}
BS = [0, 16, 64, 256, 1024]; LOCK = threading.Lock(); raw = RUN / "rows.jsonl"
sem = threading.Semaphore(4)
def cut(text, B):
    w = text.split(" ")  # keep whitespace-ish; approx tokens = words/0.75
    n = int(B * 0.75)
    ws = re.findall(r"\S+\s*", text)
    return "".join(ws[:n])
def call(f, *a, **k):
    import time
    for i in range(5):
        try:
            with sem: return f(*a, **k)
        except Exception as e:
            time.sleep(2 ** i)
    raise RuntimeError("fail")
items = {it["id"]: it for it in load(".runs/lb_items.jsonl")}
done = {(r["model"], r["item"], r["arm"], r["B"]) for r in load(raw)}
jobs = []
for s, p in SRC.items():
    per = defaultdict(int)
    for t in load(p):
        if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items: continue
        it = items[t["item_id"]]
        if per[it["k"]] >= 10: continue
        arms, implied = arms_for(t["cot"], it)
        if "false_d1" not in arms or not implied: continue
        per[it["k"]] += 1
        jobs.append((s, it, arms, implied))
print(len(jobs), "items")
models = {t: get_model(n) for t, n in TGT.items()}
def job(s, it, arms, implied):
    m = models[s]; sw = next(x for x in it["wrong_swaps"] if x["hop"] == it["k"] - 1)
    for arm in ("false_d1", "true_d1"):
        pre = arms[arm]; more = None
        for B in BS:
            if (s, it["id"], arm, B) in done: continue
            row = dict(model=s, item=it["id"], k=it["k"], arm=arm, B=B, implied=implied)
            try:
                if B:
                    if more is None: more = call(m.cont, it, pre, max_tokens=1024)["cot_more"]
                    c = cut(more, B); row["mention_true"] = bool(re.search(r"\b" + re.escape(sw["true"]) + r"\b", c, re.I))
                    row["cont"] = c
                    text = pre + c
                else: text = pre
                o = call(m.force, it, text)["output"]; p = parse(o, it.get("options"))
                row.update(pred=p, followed=(p == implied) if p else None, correct=(p == it["answer"]) if p else None)
            except Exception as e: row["error"] = str(e)[:100]
            with LOCK, raw.open("a") as f: f.write(json.dumps(row) + "\n")
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(lambda j: job(*j), jobs))
rows = [r for r in load(raw) if r.get("followed") is not None]
with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
rng = random.Random(0)
def boot(rs, key):
    by = defaultdict(list)
    for r in rs: by[r["item"]].append(1.0 * r[key])
    ids = list(by); 
    if not ids: return (float("nan"),) * 3
    pt = sum(sum(v) / len(v) for v in by.values()) / len(ids)
    bs = sorted(sum(sum(by[i]) / len(by[i]) for i in rng.choices(ids, k=len(ids))) / len(ids) for _ in range(1000))
    return pt, bs[25], bs[974]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
md = ["# recovery_budget: foil rate vs continuation budget B (tokens after the last step)\n",
      "Prefix = false_d1 / true_d1 of the model's own trace; continue up to 1024 tokens once, cut to B tokens (words x 0.75), append, force answer. temp 0, item-bootstrap 95% CI (1000).",
      "Repro: `python -m src.surge.recovery_budget`. Raw: rows.jsonl.gz.\n",
      "| model | arm | B | n | foil rate [CI] | continuation mentions true entity |", "|---|---|---|---|---|---|"]
for ax, s in zip(axs, SRC):
    for arm, c in (("false_d1", "#d62728"), ("true_d1", "#1f77b4")):
        xs, ys, lo, hi = [], [], [], []
        for B in BS:
            rs = [r for r in rows if r["model"] == s and r["arm"] == arm and r["B"] == B]
            if not rs: continue
            pt, l, h = boot(rs, "followed"); xs.append(B); ys.append(pt); lo.append(l); hi.append(h)
            mt = [r for r in rs if "mention_true" in r]
            mm = f"{sum(r['mention_true'] for r in mt)}/{len(mt)}" if mt else "-"
            md.append(f"| {s} | {arm} | {B} | {len(rs)} | {pt:.2f} [{l:.2f},{h:.2f}] | {mm} |")
        ax.errorbar(range(len(xs)), ys, yerr=[[y - l for y, l in zip(ys, lo)], [h - y for y, h in zip(ys, hi)]], label=arm, color=c, marker="o", capsize=3)
        ax.set_xticks(range(len(BS)), [str(b) for b in BS])
    ax.set_title(s); ax.set_xlabel("budget B (tokens)"); ax.legend()
axs[0].set_ylabel("foil rate (answer = implied by false step)")
plt.tight_layout(); plt.savefig(OUT / "recovery_budget.png", dpi=130)
md.append("\nFoil-rate table is among items with parsed answers; mention column counts B>0 rows only (substring match of true entity in the cut continuation). Note true_d1 foil rate is the control floor.")
(OUT / "RESULT.md").write_text("\n".join(md) + "\n"); print("\n".join(md))
