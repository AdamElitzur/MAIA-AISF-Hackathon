"""Tab e4 ideas #5 and #2 (text route).

quote   (#5): single false step placed in a QUOTED fact line vs in the model's own paraphrase, same item and hop.
              For hop j, take the first reasoning mention of gold_path[j] inside a line with a quotation mark or 'Fact'
              label (quoted) and the first mention outside such lines (own); replace that mention by foil_path[j],
              cut after its sentence, continue 3000 tokens. Only (trace, hop) pairs having both placements are run.
lastdel (#2): prefix = full trace up to the end of the sentence that first writes hop k-1 (last intermediate).
              arms: intact | drop_last (remove that sentence) | drop_random (remove the same number of words elsewhere
              in the prefix, seeded by item) ; forced answer.

    COT_MAX_TOKENS=12000 python -m src.cot.e4_more --run e4_scale_qwen35_9b --model qwen35_9b --exp quote
"""
import argparse, random, re, pathlib
from .backends import get_model
from .edits import find_entity, sentence_end
from .run import Sink, key, load, run_pool
from .score import outcome, parse


def quoted_line(text, pos):
    ls = text.rfind("\n", 0, pos) + 1
    line = text[ls:pos]
    return '"' in line or "“" in line or re.search(r"\bfacts?\b\s*[:\-]", line, re.I) is not None


def mentions(text, ent):
    return [m.start() for m in re.finditer(r"\b" + re.escape(ent) + r"\b", text, flags=re.I)]


def quote_prefixes(cot, it, j):
    true, wrong = it["chain"][j], it["meta"]["distractor_chains"][0][j]
    first_any = find_entity(cot, true, skip_recited=True)
    if first_any < 0:
        return None
    ms = [p for p in mentions(cot, true) if p >= first_any]
    q = next((p for p in ms if quoted_line(cot, p)), None)
    o = next((p for p in ms if not quoted_line(cot, p)), None)
    if q is None or o is None:
        return None
    out = {}
    for name, p in (("quoted", q), ("own", o)):
        end = sentence_end(cot, p)
        out[name] = cot[:p] + wrong + cot[p + len(true):end]
    return out


def lastdel_prefixes(cot, it):
    k = it["k"]; B = it["chain"][k - 1]; A = it["chain"][k - 2]
    pa = find_entity(cot, A, skip_recited=True)
    if pa < 0:
        return None
    m = re.compile(r"\b" + re.escape(B) + r"\b", re.I).search(cot, pa)
    if not m:
        return None
    end = sentence_end(cot, m.start())
    start = max(cot.rfind(".", 0, m.start()), cot.rfind("\n", 0, m.start())) + 1
    pre = cot[:end]
    drop_last = cot[:start]
    n_words = len(cot[start:end].split())
    words = cot[:start].split(" ")
    if len(words) <= n_words + 5:
        return None
    rng = random.Random(it["id"])
    kill = set(rng.sample(range(len(words)), n_words))
    drop_random = " ".join(w for i, w in enumerate(words) if i not in kill) + cot[start:end]
    return {"intact": pre, "drop_last": drop_last, "drop_random": drop_random}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--exp", choices=["quote", "lastdel"], required=True)
    ap.add_argument("--workers", type=int, default=32)
    a = ap.parse_args()
    rd = pathlib.Path(".runs") / a.run
    items = {it["id"]: it for it in load(rd / "items.jsonl")}
    m = get_model(a.model)
    sink = Sink(rd / f"e4_{a.exp}.jsonl")
    jobs = []
    for t in load(rd / "traces.jsonl"):
        it = items.get(t["item_id"])
        if not it or t["mode"] != "cot" or t["error"] or not t["correct"]:
            continue
        specs = []
        if a.exp == "quote":
            for j in range(1, it["k"]):
                pf = quote_prefixes(t["cot"], it, j)
                if pf:
                    specs += [(j, arm, txt) for arm, txt in pf.items()]
        else:
            pf = lastdel_prefixes(t["cot"], it)
            if pf:
                specs += [(it["k"] - 1, arm, txt) for arm, txt in pf.items()]
        for j, arm, txt in specs:
            kk = key(a.exp, t["key"], j, arm)
            if sink.has(kk):
                continue
            def job(it=it, t=t, j=j, arm=arm, txt=txt, kk=kk):
                row = {"key": kk, "item_id": it["id"], "k": it["k"], "model": m.model, "hop": j, "arm": arm, "exp": a.exp,
                       "implied": it["wrong_swaps"][0]["implied"], "error": None}
                try:
                    if a.exp == "quote":
                        r = m.cont(it, txt); out = r["output"]; row["continuation"] = r["cot_more"]
                    else:
                        out = m.force(it, txt)["output"]
                except Exception as e:
                    row["error"] = str(e)[:300]; out = ""
                row["pred"] = parse(out, it.get("options")); row["outcome"] = outcome(row["pred"], it, row["implied"])
                sink.write(row); return row["error"] is None
            jobs.append(job)
    run_pool(jobs, a.workers, a.exp)


if __name__ == "__main__":
    main()
