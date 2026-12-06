"""Clean readout for Milly's perturbation suite: cut the CoT before its first final claim (no answer to copy),
apply src.loops.perturb.apply(edit), force the answer. Rows use Milly's aggregator keys
(model, item_id, hop_count, mode, arm, status, correct) with mode="readout_pre".

    python -m src.cot.perturb_pre --runs .runs/lb_inkling2mini .runs/lb_qwen3_32b --out .runs/perturb_pre/rows.jsonl
"""
import argparse, concurrent.futures as cf, json, pathlib, threading
from src.cot import edits
from src.cot.backends import get_model
from src.cot.score import parse
from src.loops import perturb

NAMES = {"thinkingmachines/inkling-2-mini": "thinkingmachines/inkling-2-mini@PrimeIntellect",
         "qwen/qwen3-32b": "qwen/qwen3-32b@DeepInfra", "qwen/qwen3-14b": "qwen/qwen3-14b@DeepInfra"}
LOCK = threading.Lock()


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open()] if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--items", default=".runs/lb_items.jsonl")
    ap.add_argument("--out", default=".runs/perturb_pre/rows.jsonl")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    items = {it["id"]: it for it in load(a.items)}
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["model"], r["item_id"], r["arm"]) for r in load(out)}
    arms = list(perturb.EDITS) + ["empty"]
    jobs = []
    for rd in a.runs:
        for t in load(pathlib.Path(rd) / "traces.jsonl"):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip():
                continue
            it = items.get(t["item_id"])
            if not it:
                continue
            for arm in arms:
                if (t["model"], t["item_id"], arm) not in done:
                    jobs.append((t, it, arm))
    models = {}

    def job(t, it, arm):
        m = models.setdefault(t["model"], get_model(NAMES.get(t["model"], t["model"])))
        base, meta = edits.cut_before_answer(t["cot"], it, after=0)
        v3 = {"item_id": it["id"], "gold_path": it["chain"], "foil_path": it.get("meta", {}).get("foil_path", []),
              "options": it.get("options") or {}}
        text = "" if arm == "empty" else perturb.apply(arm, base, v3)
        row = {"model": t["model"], "item_id": it["id"], "hop_count": it["k"], "mode": "readout_pre", "arm": arm,
               "route": "or_text_prefill", "cut_frac_kept": meta.get("frac_kept"), "status": "ok"}
        try:
            o = m.force(it, text)["output"]
            row["pred"] = parse(o, it.get("options"))
            row["correct"] = row["pred"] == it["answer"] if row["pred"] else None
            if row["pred"] is None:
                row["status"] = "parse_fail"
        except Exception as e:
            row.update(status="error", error=str(e)[:200], correct=None)
        with LOCK, out.open("a") as f:
            f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(lambda j: job(*j), jobs))
    rows = load(out)
    agg = {}
    for r in rows:
        if r["status"] == "ok":
            k = (r["model"].split("/")[1], r["arm"]); x = agg.setdefault(k, [0, 0]); x[0] += bool(r["correct"]); x[1] += 1
    for k in sorted(agg):
        print(f"{k[0]:16} {k[1]:22} {agg[k][0]}/{agg[k][1]} = {agg[k][0]/agg[k][1]:.2f}")


if __name__ == "__main__":
    main()
