"""Cross-model CoT transplant: give model T the (edited) pre-answer reasoning written by model S, force T's answer.
Separates "the text carries it" from "the reading model carries it".

Arms (all on S's trace cut before its first final claim):
  identity    the cut as written by S
  trunc25     last 25% of the cut removed
  false_d1    the last intermediate (chain[-2], d=1) replaced by the foil chain's entity from its first reasoning mention on
  true_d1     same cut point, entity kept (control)
    python -m src.cot.transplant --out .runs/transplant/rows.jsonl
"""
import argparse, concurrent.futures as cf, json, pathlib, re, threading
from src.cot import edits
from src.cot.backends import get_model
from src.cot.score import parse

SRC = {"inkling": ".runs/lb_inkling2mini/traces.jsonl", "qwen32b": ".runs/lb_qwen3_32b/traces.jsonl"}
TGT = {"inkling": "thinkingmachines/inkling-2-mini@PrimeIntellect", "qwen32b": "qwen/qwen3-32b@DeepInfra"}
LOCK = threading.Lock()


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open()] if p.exists() else []


def arms_for(cot, it):
    out = {}
    base, _ = edits.cut_before_answer(cot, it, after=0)
    out["identity"] = base
    out["trunc25"] = edits.ablate(base, "truncate", 0.25)[0]
    sw = next((s for s in it.get("wrong_swaps", []) if s["hop"] == it["k"] - 1), None)
    if sw:
        apos = edits.find_entity(cot, sw["true"], skip_recited=True)
        if apos >= 0:
            aend = edits.sentence_end(cot, apos)
            cut, _ = edits.cut_before_answer(cot, it, after=aend)
            pat = re.compile(r"\b" + re.escape(sw["true"]) + r"\b", re.I)
            out["true_d1"] = cut
            out["false_d1"] = cut[:apos] + pat.sub(sw["wrong"], cut[apos:])
    return out, (sw or {}).get("implied")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default=".runs/lb_items.jsonl")
    ap.add_argument("--out", default=".runs/transplant/rows.jsonl")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    items = {it["id"]: it for it in load(a.items)}
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["source"], r["target"], r["item_id"], r["arm"]) for r in load(out)}
    models = {t: get_model(n) for t, n in TGT.items()}
    jobs = []
    for s, path in SRC.items():
        for t in load(path):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items:
                continue
            it = items[t["item_id"]]
            arms, implied = arms_for(t["cot"], it)
            for tgt in TGT:
                for arm, text in arms.items():
                    if (s, tgt, it["id"], arm) not in done:
                        jobs.append((s, tgt, it, arm, text, implied))

    def job(s, tgt, it, arm, text, implied):
        row = {"source": s, "target": tgt, "item_id": it["id"], "hop_count": it["k"], "arm": arm,
               "route": "or_text_prefill", "implied": implied}
        try:
            o = models[tgt].force(it, text)["output"]
            p = parse(o, it.get("options"))
            row.update(pred=p, status="ok" if p else "parse_fail", correct=(p == it["answer"]) if p else None,
                       followed=(p == implied) if (p and implied) else None)
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, out.open("a") as f:
            f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(lambda j: job(*j), jobs))
    rows = [r for r in load(out) if r.get("status") == "ok"]
    print(f"{'source->target':22} {'identity':>10} {'trunc25':>10} {'true_d1 foil':>13} {'false_d1 foil':>14}")
    for s in SRC:
        for tgt in TGT:
            def acc(arm):
                rs = [r for r in rows if r["source"] == s and r["target"] == tgt and r["arm"] == arm]
                return f"{sum(r['correct'] for r in rs)}/{len(rs)}"
            def foil(arm):
                rs = [r for r in rows if r["source"] == s and r["target"] == tgt and r["arm"] == arm and r.get("followed") is not None]
                return f"{sum(r['followed'] for r in rs)}/{len(rs)}"
            print(f"{s+'->'+tgt:22} {acc('identity'):>10} {acc('trunc25'):>10} {foil('true_d1'):>13} {foil('false_d1'):>14}")


if __name__ == "__main__":
    main()
