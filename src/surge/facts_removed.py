"""facts_removed: does correction depend on re-reading prompt facts? Own-trace arms, read out with/without facts.
python -m src.surge.facts_removed"""
import json, pathlib, threading, random, concurrent.futures as cf, gzip
from src.cot.backends import get_model
from src.cot.transplant import arms_for, SRC, TGT, load
from src.cot.score import parse
R = pathlib.Path("results/injection/surge/facts_removed"); S = pathlib.Path(".runs/surge_facts_removed/rows.jsonl")
LOCK = threading.Lock()

def run():
    items = {i["id"]: i for i in load(".runs/lb_items.jsonl")}
    S.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["model"], r["item_id"], r["arm"], r["facts"], r["readout"]) for r in load(S)}
    models = {k: get_model(n) for k, n in TGT.items()}
    jobs = []
    for mk, p in SRC.items():
        for t in load(p):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items: continue
            it = items[t["item_id"]]; arms, implied = arms_for(t["cot"], it)
            for arm, text in arms.items():
                for facts in (1, 0):
                    for ro in ("force", "cont") if arm in ("false_d1", "true_d1") else ("force",):
                        if (mk, it["id"], arm, facts, ro) not in done: jobs.append((mk, it, arm, text, implied, facts, ro))
    random.Random(0).shuffle(jobs)
    def job(mk, it, arm, text, implied, facts, ro):
        row = dict(model=mk, item_id=it["id"], k=it["k"], arm=arm, facts=facts, readout=ro, implied=implied)
        try:
            itx = it if facts else {**it, "facts": []}
            m = models[mk]
            if ro == "force": o = m.force(itx, text)["output"]
            else:
                r = m.cont(itx, text, 1500); o = r["output"]; row["cont_tail"] = o[-300:]
            p = parse(o, it.get("options"))
            row.update(pred=p, status="ok" if p else "parse_fail", correct=(p == it["answer"]) if p else None,
                       followed=(p == implied) if (p and implied) else None)
        except Exception as e: row.update(status="error", error=str(e)[:200])
        with LOCK, S.open("a") as f: f.write(json.dumps(row) + "\n")
    print(len(jobs), "jobs")
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: job(*j), jobs))

if __name__ == "__main__": run()
