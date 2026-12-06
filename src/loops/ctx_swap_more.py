"""Tab e4's context-pointer swap (src.cot.chain_edits ctx_swap, position last) on Inkling 2 Mini and Qwen3-32B,
reusing the correct traces collected by src.loops.steps_removed. Prefix = own true trace cut after the last
intermediate (d=1); the two last-hop facts are swapped between gold and foil chains. Readouts: force, continue;
control = same prefix, original facts.

    python3 -m src.loops.ctx_swap_more --models inkling,qwen32b --runs .runs/steps_removed --out .runs/ctx_swap_more
    python3 -m src.loops.ctx_swap_more --analyze .runs/ctx_swap_more
"""
import argparse, collections, concurrent.futures as cf, json, pathlib, re, threading

from src.cot.backends import get_model
from src.cot.chain_edits import build, ctx_swap
from src.cot.edits import find_entity
from src.cot.score import outcome, parse
from src.loops.steps_removed import items

LOCK = threading.Lock()


def run(name, runs, out, workers):
    its = {it["id"]: dict(it, meta={"distractor_chains": [it["foil_path"]]}) for it in items(10)}
    traces = [json.loads(l) for l in open(pathlib.Path(runs) / f"{name}.jsonl")]
    traces = [t for t in traces if t["arm"] == "trace" and t.get("correct") and t.get("cot")]
    m = get_model(name)
    path = pathlib.Path(out) / f"{name}.jsonl"
    done = {r["item_id"] for r in map(json.loads, open(path))} if path.exists() else set()  # resume: skip finished items
    sink = open(path, "a")
    jobs = []
    for t in [t for t in traces if t["item_id"] not in done]:
        it = its[t["item_id"]]
        b = build(t["cot"], it, it["k"] - 2)
        swapped = ctx_swap(it)
        for variant in ("ctx_swap", "control"):
            for ro in ("force", "continue"):
                jobs.append((it, t, b, swapped, variant, ro))

    def job(a):
        it, t, b, swapped, variant, ro = a
        row = {"model": name, "item_id": it["id"], "k": it["k"], "variant": variant, "readout": ro, "error": None}
        itp = swapped if variant == "ctx_swap" else it
        if b is None or itp is None:
            row["outcome"] = "not_found"
        else:
            prefix = b[0]["true2"]
            # answer already written in a reasoning line (recited fact/option lines ignored, as in tab e4)
            row["leak"] = any(find_entity(prefix, e, skip_recited=True) >= 0 for e in (it["chain"][-1], it["foil_path"][-1]))
            try:
                if ro == "force":
                    out = m.force(itp, prefix)["output"]
                else:
                    r = m.cont(itp, prefix); out = r["output"]; row["continuation"] = r["cot_more"]
            except Exception as e:
                row["error"] = str(e)[:300]; out = ""
            row["output"] = out
            row["pred"] = parse(out, it["options"])
            row["outcome"] = outcome(row["pred"], it, it["foil"])
        with LOCK:
            sink.write(json.dumps(row) + "\n"); sink.flush()

    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, jobs))


def analyze(d):
    rows = [json.loads(l) for p in sorted(pathlib.Path(d).glob("*.jsonl")) for l in open(p)]
    print("model,variant,readout,foil,n_valid,correct,other,parse_fail,leak_excluded,not_found")
    for key in sorted({(r["model"], r["variant"], r["readout"]) for r in rows}):
        rs = [r for r in rows if (r["model"], r["variant"], r["readout"]) == key]
        ok = [r for r in rs if r["outcome"] not in ("not_found", "parse_fail") and not r.get("leak") and not r.get("error")]
        c = collections.Counter(r["outcome"] for r in ok)
        print(",".join(map(str, [*key, c["followed"], len(ok), c["correct"], c["other"],
                                 sum(r["outcome"] == "parse_fail" for r in rs), sum(bool(r.get("leak")) for r in rs),
                                 sum(r["outcome"] == "not_found" for r in rs)])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="inkling,qwen32b")
    ap.add_argument("--runs", default=".runs/steps_removed")
    ap.add_argument("--out", default=".runs/ctx_swap_more")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--analyze", default="")
    a = ap.parse_args()
    if a.analyze:
        return analyze(a.analyze)
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda n: run(n, a.runs, a.out, a.workers), a.models.split(",")))


if __name__ == "__main__":
    main()
