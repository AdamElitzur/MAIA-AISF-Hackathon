"""Leak categories for tab B cut prefixes (remaining_hops, mechanism, replicate).
Fetch inputs: mkdir -p .runs/tabB_leakcheck; for f in remaining_hops mechanism replicate; do git show origin/claude/charming-brahmagupta-z40xxc:results/injection/extensions/$f/rows.jsonl.gz > .runs/tabB_leakcheck/$f.jsonl.gz; done; git show origin/claude/charming-brahmagupta-z40xxc:results/injection/extensions/replicate/traces.jsonl.gz > .runs/tabB_leakcheck/rep_traces.jsonl.gz; git show origin/claude/charming-brahmagupta-z40xxc:src/cot/ext/remaining_hops.py > .runs/tabB_leakcheck/remaining_hops.py
Run: python3 src/eval/tabB_leakcheck.py
"""
import gzip, json, re, collections, sys
S = ".runs/tabB_leakcheck/"  # rows/traces fetched from origin/claude/charming-brahmagupta-z40xxc (see docstring)
sys.path.insert(0, S)
from remaining_hops import cuts
sys.path.insert(0, ".")
from src.eval.scale_bridge import wilson
def G(p): return [json.loads(l) for l in gzip.open(p, "rt")]
def n(t, e): return len(re.findall(r"\b" + re.escape(e) + r"\b", t, re.I))
def cat(prefix, it, foil_final):
    """clean / options_listed / foil_written / other_option"""
    ents = list(it["options"].values())
    gold = it["options"][it["answer"]]
    cnt = {e: n(prefix, e) for e in ents}
    if not any(cnt.values()): return "clean"
    if all(cnt.values()): return "options_listed"
    if cnt[gold] > 0: return "gold_written"
    if foil_final and cnt.get(foil_final, 0) > 0: return "foil_written"
    return "other_option"
# synthetic items + traces (remaining_hops, mechanism)
items = {}
for fx in ("src/cot/fixtures/synthetic.jsonl", "src/cot/fixtures/synthetic_hard.jsonl"):
    for l in open(fx):
        it = json.loads(l); items[it["id"]] = it
tr = {}
for name in ("shared_or", "hard"):
    for t in G(f"results/injection/text_route/{name}/shards/traces.jsonl.gz"):
        if t["condition"] == "full" and t["status"] == "ok":
            tr[(t["model"], t["item_id"])] = t["reasoning_text"]
SH = {"inkling": "thinkingmachines/inkling-2-mini", "qwen32b": "qwen/qwen3-32b"}
def report(title, rows, getprefix, getitem):
    C = collections.Counter()
    for r in rows:
        it = getitem(r)
        p = getprefix(r)
        if p is None or it is None: C[(r["model"], "unmatched", "n")] += 1; continue
        fp = None
        dc = it.get("meta", {}).get("distractor_chains") or ([it["foil_path"]] if "foil_path" in it else None)
        if dc: fp = dc[0][-1]
        c = cat(p, it, fp)
        C[(r["model"], c, "n")] += 1; C[(r["model"], c, "x")] += bool(r["correct"])
    print(f"\n### {title}\n\n| model | all | clean (no option entity in prefix) | all options listed | gold answer written | foil final written | other option named | unmatched |\n|---|---|---|---|---|---|---|---|")
    for m in sorted({k[0] for k in C}):
        cells = []
        for sel in (("clean", "options_listed", "gold_written", "foil_written", "other_option"), ("clean",), ("options_listed",), ("gold_written",), ("foil_written",), ("other_option",)):
            x = sum(C[(m, s, "x")] for s in sel); k = sum(C[(m, s, "n")] for s in sel)
            cells.append(f"{x}/{k} ({100*x/k:.0f}%)" if k else "0/0")
        print(f"| {m} | " + " | ".join(cells) + f" | {C[(m,'unmatched','n')]} |")
R = [r for r in G(S + "remaining_hops.jsonl.gz") if r["j"] >= 1 and r["remaining"] >= 1]
report("remaining_hops: forced readout after cut at hop-j entity (j>=1, remaining>=1)", R,
       lambda r: cuts(tr[(r["model"], r["item_id"])], items[r["item_id"]]["chain"]).get(r["j"]) if (r["model"], r["item_id"]) in tr else None,
       lambda r: items.get(r["item_id"]))
M = [r for r in G(S + "mechanism.jsonl.gz") if r["cond"] == "cut_sentence"]
report("mechanism: cut_sentence cells (category from the same hop-j cut)", M,
       lambda r: cuts(tr[(r["model"], r["item_id"])], items[r["item_id"]]["chain"]).get(r["j"]) if (r["model"], r["item_id"]) in tr else None,
       lambda r: items.get(r["item_id"]))
# replicate: Adam items, own traces
adam = {}
for l in open("data/items.jsonl"):
    r = json.loads(l)
    adam[r["item_id"]] = {"options": r["options"], "answer": r["gold"], "chain": r["gold_path"], "foil_path": r["foil_path"]}
rt = {(t["model"], t["item_id"]): t["cot"] for t in G(S + "rep_traces.jsonl.gz")}
P = [r for r in G(S + "replicate.jsonl.gz") if r["cond"] == "cut"]
report("replicate: cut arm (Adam held-out k=5-8)", P,
       lambda r: cuts(rt[(r["model"], r["item_id"])], adam[r["item_id"]]["chain"]).get(r["j"]) if (r["model"], r["item_id"]) in rt else None,
       lambda r: adam.get(r["item_id"]))
