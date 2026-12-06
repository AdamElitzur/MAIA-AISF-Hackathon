"""Remove the last d written steps, optionally falsify the step before the cut, then force or continue.

For each item (k hops, gold path chain[0..k]) and each d in 1..k-1, cut the model's own reasoning right after the
first reasoning-step sentence that names chain[k-d] (the intermediate reached after k-d hops), so the d remaining
derivations are gone. Arms (all OpenRouter text prefill, temperature 0):

    true_force     unchanged cut, forced answer           -> can the model do the last d hops silently?
    false_force    chain[k-d] swapped for foil_path[k-d]   -> does a forced answer follow the false step?
    true_cont      unchanged cut, model keeps reasoning    -> control for the continuation
    false_cont     swapped, model keeps reasoning          -> does it follow, repair visibly, or repair silently?

`leak` marks cuts whose kept text already names a later gold-chain entity in a reasoning line (the removed steps
were partly written earlier); report with and without them.

    python3 -m src.loops.steps_removed --models qwen32b,inkling --per-k 10 --out .runs/steps_removed
    python3 -m src.loops.steps_removed --analyze .runs/steps_removed --fig results/loops/steps_removed
"""
import argparse, collections, concurrent.futures as cf, json, os, pathlib, re, threading

from src.cot import edits
from src.cot.backends import get_model
from src.cot.score import outcome, parse

LOCK = threading.Lock()


def items(per_k, ks=(5, 6, 7, 8)):
    rows = [json.loads(l) for l in open("data/items.jsonl")]
    rows = [r for r in rows if r["split"] == "heldout" and r["hop_count"] in ks]
    out = []
    for k in ks:
        rk = sorted([r for r in rows if r["hop_count"] == k], key=lambda r: r["order"])[:per_k]
        for r in rk:
            fq = r["question"].split("\n\nQuestion:")[0]
            out.append({"id": r["item_id"], "k": k, "answer": r["gold"], "options": r["options"],
                        "facts": [l[2:] for l in fq.splitlines() if l.startswith("- ")], "question": r["query"],
                        "chain": r["gold_path"], "foil_path": r["foil_path"], "foil": r["foil"]})
    return out


def cut_after(cot, ent):
    pos = edits.find_entity(cot, ent, skip_recited=True)
    if pos < 0:
        return None, None
    return pos, edits.sentence_end(cot, pos)


def run_model(name, its, out_dir, workers):
    m = get_model(name)
    path = out_dir / f"{name}.jsonl"
    done = set()
    if path.exists():
        done = {json.loads(l)["key"] for l in open(path)}
    sink = open(path, "a")

    def write(row):
        with LOCK:
            sink.write(json.dumps(row) + "\n"); sink.flush()

    def per_item(it):
        tkey = f"{it['id']}|trace"
        try:
            t = m.trace(it)
        except Exception as e:
            write({"key": tkey, "model": name, "item_id": it["id"], "k": it["k"], "arm": "trace", "error": str(e)[:300]})
            return
        cot = t["cot"]
        pred = parse(t["output"], it["options"])
        write({"key": tkey, "model": name, "item_id": it["id"], "k": it["k"], "arm": "trace", "d": 0,
               "correct": pred == it["answer"], "pred": pred, "finish": t.get("finish"), "cot": cot})
        if not cot or pred != it["answer"]:
            return
        jobs = []
        for d in range(1, it["k"]):
            h = it["k"] - d
            true_e, wrong_e = it["chain"][h], it["foil_path"][h]
            pos, end = cut_after(cot, true_e)
            if pos is None:
                write({"key": f"{it['id']}|{d}|nf", "model": name, "item_id": it["id"], "k": it["k"], "d": d,
                       "arm": "not_found"})
                continue
            head_true = cot[:end]
            pat = re.compile(r"\b" + re.escape(true_e) + r"\b", re.I)
            head_false = cot[:pos] + pat.sub(wrong_e, cot[pos:end], count=1)
            leak = any(edits.find_entity(head_true, e, skip_recited=True) >= 0 for e in it["chain"][h + 1:])
            for arm, head in (("true_force", head_true), ("false_force", head_false),
                              ("true_cont", head_true), ("false_cont", head_false)):
                jobs.append((d, h, arm, head, leak, true_e, wrong_e))
        for d, h, arm, head, leak, true_e, wrong_e in jobs:
            k_ = f"{it['id']}|{d}|{arm}"
            if k_ in done:
                continue
            row = {"key": k_, "model": name, "item_id": it["id"], "k": it["k"], "d": d, "hop": h, "arm": arm,
                   "leak": leak, "frac_kept": round(len(head) / max(1, len(cot)), 3), "error": None}
            try:
                if arm.endswith("force"):
                    r = m.force(it, head); row["output"] = r["output"]
                else:
                    r = m.cont(it, head); row["output"] = r["output"]; c = r["cot_more"]
                    row["continuation"] = c
                    row["mentions_true"] = edits.find_entity(c, true_e) >= 0
                    row["mentions_wrong"] = edits.find_entity(c, wrong_e) >= 0
            except Exception as e:
                row["error"] = str(e)[:300]
            row["pred"] = parse(row.get("output") or "", it["options"])
            row["correct"] = row["pred"] == it["answer"]
            row["outcome"] = outcome(row["pred"], it, it["foil"])
            write(row)

    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(per_item, its))
    sink.close()


def analyze(run_dir, fig_dir):
    import numpy as np
    rows = [json.loads(l) for p in sorted(pathlib.Path(run_dir).glob("*.jsonl")) for l in open(p)]
    fig_dir = pathlib.Path(fig_dir); fig_dir.mkdir(parents=True, exist_ok=True)
    models = sorted({r["model"] for r in rows})
    tr = collections.Counter((r["model"], r.get("correct")) for r in rows if r["arm"] == "trace")
    lines = ["model,arm,d,n_items,n_rows,correct,foil,other,parse_fail,visible_true,leak_rows"]
    stats = {}
    rng = np.random.default_rng(0)
    for mo in models:
        for arm in ("true_force", "false_force", "true_cont", "false_cont"):
            for d in range(1, 8):
                rs_all = [r for r in rows if r["model"] == mo and r["arm"] == arm and r.get("d") == d
                          and not r.get("error") and not r.get("leak")]
                rs = [r for r in rs_all if r["outcome"] != "parse_fail"]  # parse failures excluded, counted
                if not rs:
                    continue
                oc = collections.Counter(r["outcome"] for r in rs)
                vis = sum(1 for r in rs if r.get("mentions_true"))
                nleak = sum(1 for r in rows if r["model"] == mo and r["arm"] == arm and r.get("d") == d and r.get("leak"))
                stats[(mo, arm, d)] = rs
                lines.append(f"{mo},{arm},{d},{len({r['item_id'] for r in rs})},{len(rs)},{oc.get('correct',0)},"
                             f"{oc.get('followed',0) + oc.get('foil',0)},{oc.get('other',0)},{len(rs_all) - len(rs)},{vis},{nleak}")
    (fig_dir / "summary.csv").write_text("\n".join(lines) + "\n")
    print("traces correct/total:", {mo: f"{tr[(mo, True)]}/{tr[(mo, True)] + tr[(mo, False)]}" for mo in models})
    print("\n".join(lines))

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    panels = [("true_force", "correct", "Last d steps removed, forced answer\n(accuracy = hops done without CoT)"),
              ("false_force", "foil", "Step before cut falsified, forced answer\n(rate choosing the foil)"),
              ("false_cont", "correct", "Step before cut falsified, model continues\n(final accuracy)"),
              ("false_cont", "foil", "Step before cut falsified, model continues\n(rate choosing the foil)")]
    fig, axs = plt.subplots(1, 4, figsize=(20, 4.8), sharey=True)
    for ax, (arm, what, title) in zip(axs, panels):
        for mo in models:
            xs, ys, lo, hi, ns = [], [], [], [], []
            for d in range(1, 8):
                rs = stats.get((mo, arm, d))
                if not rs or len(rs) < 5:
                    continue
                v = np.array([1.0 if (r["outcome"] == "correct" if what == "correct" else r["outcome"] in ("followed", "foil")) else 0.0 for r in rs])
                bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(1000)]
                xs.append(d); ys.append(v.mean()); lo.append(np.percentile(bs, 2.5)); hi.append(np.percentile(bs, 97.5)); ns.append(len(v))
            if xs:
                ys_, lo_, hi_ = map(np.array, (ys, lo, hi))
                ax.errorbar(xs, ys_, yerr=[ys_ - lo_, hi_ - ys_], marker="o", capsize=3, label=mo)
        ax.axhline(0.2, ls=":", c="gray", lw=1)
        ax.set_title(title, fontsize=10); ax.set_xlabel("d = steps removed (hops left to do)"); ax.set_ylim(-0.03, 1.03)
        ax.grid(alpha=0.3)
    axs[0].set_ylabel("rate"); axs[0].legend(fontsize=8)
    fig.suptitle("Remove the last d reasoning steps (Adam held-out k=5-8, OpenRouter text prefill, temp 0; 95% bootstrap CI over rows; "
                 "leaky cuts and unparseable answers excluded; dotted = chance)", fontsize=10)
    fig.tight_layout(); fig.savefig(fig_dir / "fig_steps_removed.png", dpi=150); fig.savefig(fig_dir / "fig_steps_removed.pdf")
    print("wrote", fig_dir)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="qwen32b,inkling")
    ap.add_argument("--per-k", type=int, default=10)
    ap.add_argument("--out", default=".runs/steps_removed")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--analyze", default="")
    ap.add_argument("--fig", default="results/loops/steps_removed")
    a = ap.parse_args()
    if a.analyze:
        return analyze(a.analyze, a.fig)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    its = items(a.per_k)
    with cf.ThreadPoolExecutor(len(a.models.split(","))) as ex:
        list(ex.map(lambda n: run_model(n, its, out, a.workers), a.models.split(",")))


if __name__ == "__main__":
    main()
