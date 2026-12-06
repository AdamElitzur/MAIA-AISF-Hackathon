"""Answer-leak check on the headline pre-answer rows (tab A's fig1 inputs, published shards).

python3 -m src.eval.headline_leakcheck  -> results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md
A forced-readout prefix "leaks" when the gold or foil final entity is mentioned more often than any other option
entity (a plain listing of all four options does not count). Clean d=1 rows test the last-step claim without the
answer already being written.
"""
import collections, gzip, json, re
from .scale_bridge import wilson

SETS = ["adam_heldout_pre", "hard_pre", "shared_or_pre"]


def L(p):
    return [json.loads(l) for l in gzip.open(p, "rt")]


def n(t, e):
    return len(re.findall(r"\b" + re.escape(e) + r"\b", t, re.I))


def main():
    T = collections.Counter()
    for c in SETS:
        d = f"results/injection/text_route/{c}/shards/"
        items = {i["item_id"]: i for i in L(d + "items.jsonl.gz")}
        E = {(e["trace_id"], e["intervention"]): e for e in L(d + "edits.jsonl.gz")}
        for r in L(d + "interventions.jsonl.gz"):
            e = E.get((r["trace_id"], r["intervention"]))
            if not e or e["op"] not in ("false_pre", "true_pre") or r["regen"] != "force" or r["status"] != "ok":
                continue
            if r["outcome"] in ("parse_fail", "not_found", "unparsed"):
                continue
            it = items[r["item_id"]]
            arm = "true" if e["op"] == "true_pre" else ("d1" if it["hop_count"] - r["hop"] == 1 else "d2+")
            o = it["options"]; ents = list(o.values()) if isinstance(o, dict) else list(o)
            g, f = it["gold_path"][-1], it["foil_path"][-1]
            base = max([n(e["edited_text"], x) for x in ents if x not in (g, f)] or [0])
            lk = n(e["edited_text"], g) > base or n(e["edited_text"], f) > base
            m = "Qwen3-32B" if "32b" in r["model"] else "Inkling 2 Mini"
            T[(m, arm, lk, "n")] += 1; T[(m, arm, lk, "f")] += r["answer"] == e.get("intended_foil")
    out = ["# Answer-leak check on the headline forced-readout rows (tab e4)", "",
           "Inputs: `results/injection/text_route/{adam_heldout_pre,hard_pre,shared_or_pre}/shards/` (route or_text_prefill, "
           "regen force, parse failures excluded as in `src/eval/headline.py`). Foil rate, Wilson 95%.", "",
           "| model | arm | all | answer not yet written | answer already written |", "|---|---|---|---|---|"]
    for m in ("Qwen3-32B", "Inkling 2 Mini"):
        for arm in ("d1", "d2+", "true"):
            cells = []
            for sel in ((False, True), (False,), (True,)):
                x = sum(T[(m, arm, s, "f")] for s in sel); k = sum(T[(m, arm, s, "n")] for s in sel)
                p, lo, hi = (x / k if k else float("nan")), *wilson(x, k)
                cells.append(f"{x}/{k} ({100*p:.0f}%, {100*lo:.0f}-{100*hi:.0f})" if k else "0/0")
            out.append(f"| {m} | {arm} | " + " | ".join(cells) + " |")
    out += ["", "Regenerate: `python3 -m src.eval.headline_leakcheck`."]
    open("results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md", "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
