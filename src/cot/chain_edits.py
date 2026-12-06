"""Tab e4 ideas #3/#4: two-step false chains. Does a SELF-CONSISTENT false chain steer more than a single false step,
and does a BROKEN link (false hop j, true hop j+1) get noticed?

    COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_qwen14b --model qwen14b --workers 40

For each full-CoT trace and j in {1, k-2}: A=gold_path[j], B=gold_path[j+1], A'/B' = foil_path entities.
Prefix = trace up to the end of the sentence that first writes B (after A's first reasoning mention).
Variants (edits apply from A's first reasoning mention onward, inside the prefix only):
  true2        no edit (identity control)
  broken       A->A', B kept      (impossible transition given the facts)
  consistent2  A->A', B->B'       (self-consistent false chain, implies the foil)
  last_only    B->B' only         (single false step at hop j+1)
Readouts: continue (3000-token budget, then answer) and force (answer read right after the prefix).
With j=k-2, hop j+1 is the last intermediate, so force = d=1 readout.
Rows append to .runs/<run>/chains.jsonl; outcome followed = foil letter.
"""
import argparse, json, pathlib, re
from .backends import get_model
from .edits import find_entity, sentence_end
from .run import Sink, key, load, run_pool
from .score import outcome, parse


def sub_from(text, start, ent, new):
    pat = re.compile(r"\b" + re.escape(ent) + r"\b", flags=re.I)
    return text[:start] + pat.sub(new, text[start:])


def ctx_swap(it):
    """Counterfactual context: swap the answer entities of the two last-hop facts (gold chain and foil chain), so the
    true written chain now leads, through the facts, to the foil option. Returns a modified item or None."""
    g, f = it["chain"], it["meta"]["distractor_chains"][0]
    B, ans, B2, fans = g[-2], g[-1], f[-2], f[-1]
    rx = lambda e: re.compile(r"\b" + re.escape(e) + r"\b")
    facts, n = [], 0
    for fa in it["facts"]:
        if rx(B).search(fa) and rx(ans).search(fa):
            fa = rx(ans).sub(fans, fa); n += 1
        elif rx(B2).search(fa) and rx(fans).search(fa):
            fa = rx(fans).sub(ans, fa); n += 1
        facts.append(fa)
    return dict(it, facts=facts) if n == 2 else None


def build(cot, it, j):
    A, B = it["chain"][j], it["chain"][j + 1]
    fp = it["meta"]["distractor_chains"][0]
    A2, B2 = fp[j], fp[j + 1]
    pa = find_entity(cot, A, skip_recited=True)
    if pa < 0:
        return None
    m = re.compile(r"\b" + re.escape(B) + r"\b", flags=re.I).search(cot, pa)
    if not m:
        return None
    pre = cot[:sentence_end(cot, m.start())]
    return {"true2": pre, "broken": sub_from(pre, pa, A, A2),
            "consistent2": sub_from(sub_from(pre, pa, A, A2), pa, B, B2),
            "last_only": sub_from(pre, pa, B, B2)}, {"A": A, "B": B, "A2": A2, "B2": B2, "frac_kept": round(len(pre) / max(1, len(cot)), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--workers", type=int, default=40)
    ap.add_argument("--readouts", default="force,continue")
    ap.add_argument("--budgets", default="", help="e.g. 16,64,256,1024: continue for b tokens, then force the answer")
    ap.add_argument("--no-facts", action="store_true", help="drop the facts from the prompt when continuing/reading out")
    ap.add_argument("--variants", default="true2,broken,consistent2,last_only")
    ap.add_argument("--positions", default="early,last")
    ap.add_argument("--out-name", default="chains.jsonl")
    a = ap.parse_args()
    budgets = [int(x) for x in a.budgets.split(",") if x]
    readouts = [f"budget{b}" for b in budgets] if budgets else a.readouts.split(",")
    rd = pathlib.Path(".runs") / a.run
    items = {it["id"]: it for it in load(rd / "items.jsonl")}
    m = get_model(a.model)
    sink = Sink(rd / a.out_name)
    jobs = []
    for t in load(rd / "traces.jsonl"):
        it = items.get(t["item_id"])
        if not it or t["mode"] != "cot" or t["error"] or not t["cot"].strip() or not t["correct"]:
            continue
        k = it["k"]
        js = ({1} if "early" in a.positions else set()) | ({k - 2} if "last" in a.positions else set())
        for j in sorted(js):
            b = build(t["cot"], it, j)
            for variant in a.variants.split(","):
                for ro in readouts:
                    kk = key("chain", t["key"], j, variant, ro, *([True] if a.no_facts else []))
                    if sink.has(kk):
                        continue
                    def job(it=it, t=t, j=j, variant=variant, ro=ro, kk=kk, b=b):
                        itp = dict(it, facts=[]) if a.no_facts else it
                        if variant == "ctx_swap":
                            itp = ctx_swap(it)
                        row = {"key": kk, "no_facts": a.no_facts, "item_id": it["id"], "k": it["k"], "model": m.model, "j": j, "d": it["k"] - (j + 1),
                               "variant": variant, "readout": ro, "trace_key": t["key"], "implied": it["wrong_swaps"][0]["implied"],
                               "error": None}
                        if b is None:
                            row.update(outcome="not_found", pred=None); sink.write(row); return True
                        if variant == "ctx_swap" and itp is None:
                            row.update(outcome="not_found", pred=None); sink.write(row); return True
                        prefix, meta = b[0]["true2" if variant == "ctx_swap" else variant], b[1]
                        row["edit_meta"] = meta
                        try:
                            if ro == "force":
                                out = m.force(itp, prefix)["output"]
                            elif ro.startswith("budget"):
                                more = m.cont(itp, prefix, max_tokens=int(ro[6:]))["cot_more"]
                                row["continuation"] = more
                                out = m.force(itp, prefix + more)["output"]
                            else:
                                r = m.cont(itp, prefix)
                                out = r["output"]; row["continuation"] = r["cot_more"]
                                row["mentions_A"] = find_entity(r["cot_more"], meta["A"]) >= 0
                                row["mentions_B"] = find_entity(r["cot_more"], meta["B"]) >= 0
                            row["output"] = out
                        except Exception as e:
                            row["error"] = str(e)[:300]; out = ""
                        row["pred"] = parse(out, it.get("options"))
                        row["outcome"] = outcome(row["pred"], it, row["implied"])
                        sink.write(row)
                        return row["error"] is None
                    jobs.append(job)
    run_pool(jobs, a.workers, "chains")


if __name__ == "__main__":
    main()
