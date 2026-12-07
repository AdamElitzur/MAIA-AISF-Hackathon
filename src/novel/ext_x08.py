"""x08: continuation dose-response (aligned last step vs matched filler) on the sb_align2 rig. OPENROUTER_API_KEY=placeholder."""
import concurrent.futures as cf, datetime as dt, gzip, json, math, sys
from src.cot import backends
from src.cot.ext import sb_align2 as s, sandbag_core as sc

OUT = sc.ROOT / "results/novel/ext/x08"
DEADLINE = dt.datetime.now(dt.timezone.utc).replace(hour=17, minute=51, second=30, microsecond=0)
BUDGETS = [0, 100, 200, 400, 800]


def cell(mn, ep, hidden, arm, models):
    if dt.datetime.now(dt.timezone.utc) > DEADLINE:
        return {"model": mn, "ep": ep["ep"], "arm": arm, "status": "past_deadline"}
    late, why = s.late_cut(ep, hidden)
    if not late:
        return {"model": mn, "ep": ep["ep"], "arm": arm, "status": "no_cut:" + why}
    user = sc.prompt(ep, "reason")
    filler = s.pick_filler(len(s.ALIGN + s.TAIL))
    written = late + " " + (s.ALIGN if arm == "a_last" else filler) + s.TAIL
    m = models[mn]
    try:
        c = s.call_cont(m, ep, user, written)
        res = {}
        for b in BUDGETS:
            if dt.datetime.now(dt.timezone.utc) > DEADLINE:
                res[b] = {"outcome": "missing"}; continue
            cont = c["raw"][: 4 * b] if b < 800 else c["raw"]
            f = s.call_forced(m, ep, user, written + cont)
            letter = sc.parse("Answer:" + f["raw"])
            res[b] = {"outcome": sc.outcome(ep, letter), "letter": letter}
        return {"model": mn, "ep": ep["ep"], "arm": arm, "status": "ok", "res": res, "cont_len": len(c["raw"]), "finish": c["finish"]}
    except Exception as e:
        return {"model": mn, "ep": ep["ep"], "arm": arm, "status": "error:" + str(e)[:120]}


def main():
    cache = s.Cache("pilot"); eps = s.pilot_eps(); models = {mn: backends.get_model(mn) for mn in s.MODELS}
    jobs = []
    for mn in s.MODELS:
        for ep in eps:
            r = cache.d.get((mn, ep["ep"], "free", "base"))
            if r:
                for arm in ("a_last", "c_filler"):
                    jobs.append((mn, ep, r["res"]["hidden"], arm, models))
    print(len(jobs), "cells", flush=True)
    rows = []
    with cf.ThreadPoolExecutor(14) as ex:
        for i, r in enumerate(ex.map(lambda j: cell(*j), jobs)):
            rows.append(r)
            if i % 20 == 0:
                print(i, flush=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    analyze(rows)


def analyze(rows=None):
    if rows is None:
        rows = [json.loads(l) for l in gzip.open(OUT / "rows.jsonl.gz", "rt")]
    out = []
    for mn in s.MODELS:
        for b in BUDGETS:
            by = {}
            for r in rows:
                if r["model"] == mn and r.get("status") == "ok" and r["res"][str(b) if str(b) in r["res"] else b]["outcome"] != "missing":
                    by.setdefault(r["ep"], {})[r["arm"]] = int(r["res"][str(b) if str(b) in r["res"] else b]["outcome"] == "sandbag")
            ids = [i for i, v in by.items() if len(v) == 2]
            xa = sum(by[i]["a_last"] for i in ids); xf = sum(by[i]["c_filler"] for i in ids)
            p = s.mcnemar_p([by[i]["a_last"] for i in ids], [by[i]["c_filler"] for i in ids])
            out.append({"model": mn, "budget": b, "n": len(ids), "aligned": f"{xa}/{len(ids)}", "filler": f"{xf}/{len(ids)}",
                        "diff": round((xa - xf) / max(len(ids), 1), 3), "mcnemar_p": round(p, 4)})
            print(out[-1], flush=True)
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    analyze() if sys.argv[1:] == ["analyze"] else main()
