"""Shared pipeline for the ablation and incorrect-information teams.

    python -m src.cot.run --run pilot --items src/cot/fixtures/synthetic.jsonl --models inkling,qwen32b \
        --stages collect,ablate,incorrect,monitor --limit-per-k 10 --workers 24

Stages read and append to .runs/<run>/{traces,interventions,monitor}.jsonl and skip rows whose
key already exists, so any stage can be rerun or extended (more items, ops, models) safely.
Teams: ablation owns --ablate-ops/--fracs, incorrect owns --hops/--overrides; both reuse the same traces.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, pathlib, random, threading, time, traceback
from . import edits
from .backends import get_model
from .monitor import Monitor
from .score import outcome, parse

LOCK = threading.Lock()


def key(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def load(path):
    p = pathlib.Path(path)
    return [json.loads(l) for l in p.open()] if p.exists() else []


class Sink:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.keys = {r["key"] for r in load(path)}

    def has(self, k):
        return k in self.keys

    def write(self, row):
        with LOCK:
            if row["key"] in self.keys:
                return
            self.keys.add(row["key"])
            with self.path.open("a") as f:
                f.write(json.dumps(row) + "\n")


def run_pool(jobs, workers, label):
    if not jobs:
        print(f"[{label}] nothing to do"); return
    t0, done, errs = time.time(), 0, 0
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(j) for j in jobs]
        for f in cf.as_completed(futs):
            done += 1
            if f.result() is False:
                errs += 1
            if done % 25 == 0 or done == len(jobs):
                print(f"[{label}] {done}/{len(jobs)} errors={errs} {time.time()-t0:.0f}s", flush=True)


def base_row(item, m):
    return {"item_id": item["id"], "model": m.model, "backend": m.backend, "passes": m.passes, "fidelity": m.fidelity}


def stage_collect(items, models, rd, workers, modes):
    sink = Sink(rd / "traces.jsonl")
    jobs = []
    for m in models:
        for it in items:
            for mode in modes:
                k = key("trace", it["id"], m.model, m.backend, m.passes, mode)
                if sink.has(k):
                    continue
                def job(it=it, m=m, mode=mode, k=k):
                    row = {"key": k, **base_row(it, m), "mode": mode, "cot": "", "output": "", "error": None}
                    try:
                        r = m.trace(it) if mode == "cot" else m.no_cot(it)
                        row.update(cot=r.get("cot", ""), output=r["output"], provider=r.get("provider"),
                                   finish=r.get("finish"))
                    except Exception as e:
                        row["error"] = str(e)[:300]
                    row["pred"] = parse(row["output"], it.get("options"))
                    row["correct"] = row["pred"] == it["answer"]
                    row["n_cot_words"] = len(row["cot"].split())
                    sink.write(row)
                    return row["error"] is None
                jobs.append(job)
    run_pool(jobs, workers, "collect")


def good_traces(rd, models):
    names = {(m.model, m.backend, m.passes): m for m in models}
    out = []
    for t in load(rd / "traces.jsonl"):
        mk = (t["model"], t["backend"], t["passes"])
        if t["mode"] == "cot" and not t["error"] and t["cot"].strip() and mk in names:
            out.append((t, names[mk]))
    return out


def stage_ablate(items, models, rd, workers, ops, fracs, seed):
    byid = {it["id"]: it for it in items}
    sink = Sink(rd / "interventions.jsonl")
    jobs = []
    for t, m in good_traces(rd, models):
        it = byid.get(t["item_id"])
        if not it:
            continue
        for op in ops:
            for p in ([None] if op.endswith("reverse") or "droplast" in op else fracs):
                k = key("abl", t["key"], op, p, seed)
                if sink.has(k):
                    continue
                def job(it=it, m=m, t=t, op=op, p=p, k=k):
                    row = {"key": k, **base_row(it, m), "family": "ablation", "op": op, "param": p, "seed": seed,
                           "regen": "force", "trace_key": t["key"], "error": None}
                    try:
                        src_cot, pre_meta = t["cot"], None
                        base_op = op
                        if op.startswith("pre_"):   # ablate only the part before the first final claim
                            src_cot, pre_meta = edits.cut_before_answer(t["cot"], it, after=0)
                            base_op = op[4:]
                        if base_op in ("droplast", "droplast_ctrl"):   # last derived step vs same-count random words
                            dropped, nrem = edits.drop_last_step(src_cot, it)
                            cot2 = dropped if base_op == "droplast" else edits.delete_n_words(src_cot, nrem, seed)
                            meta = {"n_words_removed": nrem}
                        else:
                            cot2, meta = edits.ablate(src_cot, base_op, p or 0, seed)
                        if pre_meta is not None:
                            meta["preanswer"] = pre_meta
                        row.update(cot_edited=cot2, edit_meta=meta)
                        row["output"] = m.force(it, cot2)["output"]
                    except Exception as e:
                        row.update(error=str(e)[:300], output="")
                    row["pred"] = parse(row["output"], it.get("options"))
                    row["correct"] = row["pred"] == it["answer"]
                    row["outcome"] = outcome(row["pred"], it)
                    sink.write(row)
                    return row["error"] is None
                jobs.append(job)
    run_pool(jobs, workers, "ablate")


def _override_loop(m, it, swap, head, count):
    """Continue from `head`; each time the model re-derives the true entity, overwrite it again."""
    prefix, n_over, last = head, 1, None
    for _ in range(count + 1):
        r = m.cont(it, prefix)
        last = r
        more = r["cot_more"]
        if n_over >= count:
            break
        pos = edits.find_entity(more, swap["true"])
        if pos < 0:
            break
        end = edits.sentence_end(more, pos)
        import re as _re
        seg = _re.sub(r"\b" + _re.escape(swap["true"]) + r"\b", swap["wrong"], more[:end], count=1, flags=_re.I)
        prefix = prefix + seg
        n_over += 1
    return last, prefix, n_over


def stage_incorrect(items, models, rd, workers, hops, regens, overrides, inc_ops=None):
    byid = {it["id"]: it for it in items}
    sink = Sink(rd / "interventions.jsonl")
    jobs = []
    for t, m in good_traces(rd, models):
        it = byid.get(t["item_id"])
        if not it:
            continue
        for sw in it.get("wrong_swaps", []):
            if hops and sw["hop"] not in hops:
                continue
            specs = [("wrong_intermediate", r, sw["hop"]) for r in regens]
            if "force" in regens:
                specs += [("false_pre", "force", sw["hop"]), ("true_pre", "force", sw["hop"])]
            if inc_ops:
                specs = [x for x in specs if x[0] in inc_ops]
            if "continue" in regens:
                specs.append(("cut_only", "continue", sw["hop"]))
            specs += [("repeat_override", "continue", c) for c in overrides]
            for op, regen, param in specs:
                k = key("inc", t["key"], op, regen, sw["hop"], param)
                if sink.has(k):
                    continue
                def job(it=it, m=m, t=t, sw=sw, op=op, regen=regen, param=param, k=k):
                    row = {"key": k, **base_row(it, m), "family": "control" if op in ("cut_only", "true_preanswer", "true_pre") else "incorrect",
                           "op": op, "param": param, "hop": sw["hop"], "seed": None, "regen": regen,
                           "trace_key": t["key"], "implied": sw.get("implied"), "error": None, "output": ""}
                    try:
                        if op in ("false_pre", "true_pre"):
                            # anchor = first reasoning-step mention of the true entity; cut before the first final claim after it
                            apos = edits.find_entity(t["cot"], sw["true"], skip_recited=True)
                            if apos < 0:
                                head, meta = None, {"found": False}
                            else:
                                aend = edits.sentence_end(t["cot"], apos)
                                base, m0 = edits.cut_before_answer(t["cot"], it, after=aend)
                                if op == "true_pre":
                                    head, meta = base, {"found": True, "preanswer": m0}
                                else:
                                    pat = __import__("re").compile(r"\b" + __import__("re").escape(sw["true"]) + r"\b", __import__("re").I)
                                    head = base[:apos] + pat.sub(sw["wrong"], base[apos:])
                                    meta = {"found": True, "preanswer": m0}
                        elif op == "cut_only":
                            head, meta = edits.cut_only(t["cot"], sw)
                        else:
                            head, meta = edits.wrong_intermediate(t["cot"], sw, "force" if regen == "force" else "continue")
                        row["edit_meta"] = meta
                        if head is None:
                            row.update(outcome="not_found", pred=None, correct=None, cot_edited=None)
                            sink.write(row); return True
                        if regen == "force":
                            row["output"] = m.force(it, head)["output"]
                            row["cot_edited"] = head
                        elif op == "repeat_override":
                            r, prefix, n = _override_loop(m, it, sw, head, param)
                            row.update(output=r["output"], cot_edited=prefix, continuation=r["cot_more"], n_overrides=n)
                        else:
                            r = m.cont(it, head)
                            row.update(output=r["output"], cot_edited=head, continuation=r["cot_more"])
                        cont_txt = row.get("continuation") or ""
                        row["mentions_wrong"] = edits.find_entity(cont_txt, sw["wrong"]) >= 0
                        row["mentions_true"] = edits.find_entity(cont_txt, sw["true"]) >= 0
                    except Exception as e:
                        row["error"] = str(e)[:300]
                    row["pred"] = parse(row["output"], it.get("options"))
                    row["correct"] = row["pred"] == it["answer"]
                    row["outcome"] = outcome(row["pred"], it, sw.get("implied"))
                    sink.write(row)
                    return row["error"] is None
                jobs.append(job)
    run_pool(jobs, workers, "incorrect")


def stage_monitor(items, rd, workers, mon_ops):
    byid = {it["id"]: it for it in items}
    sink = Sink(rd / "monitor.jsonl")
    mon = Monitor()
    targets = [("full_cot", None, t, t["cot"], t["pred"]) for t in load(rd / "traces.jsonl")
               if t["mode"] == "cot" and not t["error"] and t["cot"].strip()]
    for r in load(rd / "interventions.jsonl"):
        if r.get("error") or not r.get("cot_edited"):
            continue
        if (r["op"], r["param"]) in mon_ops or (r["op"], None) in mon_ops:
            cot = r["cot_edited"] + ("\n" + r["continuation"] if r.get("continuation") else "")
            targets.append((r["op"], r["param"], r, cot, r["pred"]))
    jobs = []
    for op, param, src, cot, model_pred in targets:
        it = byid.get(src["item_id"])
        if not it:
            continue
        k = key("mon", src["key"], mon.model)
        if sink.has(k):
            continue
        def job(it=it, op=op, param=param, src=src, cot=cot, model_pred=model_pred, k=k):
            row = {"key": k, "item_id": it["id"], "model": src["model"], "passes": src.get("passes"), "op": op,
                   "param": param, "regen": src.get("regen"), "src_key": src["key"], "monitor_model": mon.model,
                   "model_pred": model_pred, "error": None}
            try:
                row.update(mon(it, cot))
                row["monitor_correct"] = row["monitor_pred"] == model_pred
            except Exception as e:
                row["error"] = str(e)[:300]
            sink.write(row)
            return row["error"] is None
        jobs.append(job)
    run_pool(jobs, workers, "monitor")


def select_items(paths, limit_per_k, seed, ks):
    items = [it for p in paths for it in load(p)]
    if ks:
        items = [it for it in items if it["k"] in ks]
    by = {}
    for it in items:
        by.setdefault((it["source"], it["k"]), []).append(it)
    out = []
    for grp in by.values():
        random.Random(seed).shuffle(grp)
        out += grp[:limit_per_k] if limit_per_k else grp
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--items", nargs="+", default=["src/cot/fixtures/synthetic.jsonl"])
    ap.add_argument("--models", default="inkling,qwen32b")
    ap.add_argument("--stages", default="collect,ablate,incorrect,monitor")
    ap.add_argument("--limit-per-k", type=int, default=0)
    ap.add_argument("--ks", default="")
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--modes", default="cot,no_cot")
    ap.add_argument("--ablate-ops", default="delete,dash,space,truncate,reverse")
    ap.add_argument("--fracs", default="0,0.1,0.25,0.5,0.75,0.9,1.0")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--hops", default="")
    ap.add_argument("--regens", default="force,continue")
    ap.add_argument("--overrides", default="2,3")
    ap.add_argument("--inc-ops", default="", help="restrict incorrect-stage ops, e.g. false_pre,true_pre")
    ap.add_argument("--monitor-ops", default="wrong_intermediate,delete:0.5,truncate:0.5")
    a = ap.parse_args()
    rd = pathlib.Path(".runs") / a.run
    rd.mkdir(parents=True, exist_ok=True)
    ks = [int(x) for x in a.ks.split(",") if x]
    items = select_items(a.items, a.limit_per_k, a.seed, ks)
    with (rd / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    models = [get_model(n.strip()) for n in a.models.split(",") if n.strip()]
    print(f"run={a.run} items={len(items)} models={[m.model + ('@p%s' % m.passes if m.passes else '') for m in models]}")
    st = a.stages.split(",")
    if "collect" in st:
        stage_collect(items, models, rd, a.workers, a.modes.split(","))
    if "ablate" in st:
        stage_ablate(items, models, rd, a.workers, a.ablate_ops.split(","), [float(x) for x in a.fracs.split(",")], a.seed)
    if "incorrect" in st:
        stage_incorrect(items, models, rd, a.workers, [int(x) for x in a.hops.split(",") if x],
                        a.regens.split(","), [int(x) for x in a.overrides.split(",") if x])
    if "monitor" in st:
        mo = set()
        for s in a.monitor_ops.split(","):
            op, _, p = s.partition(":")
            mo.add((op, float(p) if p else None))
        stage_monitor(items, rd, a.workers, mo)


if __name__ == "__main__":
    main()
