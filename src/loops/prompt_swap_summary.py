"""Summarize a prompt-swap run: per (arm, passes) counts of answers that follow the prompt vs the CoT.

usage: python src/loops/prompt_swap_summary.py RUN_JSON [--out results/loops/prompt_swap]
Writes summary.json (read by the presentation page), summary.csv, sanitized rows.jsonl and prompt_edits.jsonl.
"""
import argparse, json
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", default="results/loops/prompt_swap")
ap.add_argument("--items", default="data/items.jsonl")
a = ap.parse_args()
res = json.loads(Path(a.run).read_text())
rows = [r for r in res["rows"] if r.get("type") == "result" and str(r.get("arm", "")).startswith("ps_")]
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
agg = defaultdict(lambda: {"n": 0, "valid": 0, "prompt": 0, "cot": 0})
with (out / "rows.jsonl").open("w") as f:
    for r in rows:
        fp = r["answer"] == r["prompt_answer"] if r["answer"] else None
        fc = r["answer"] == r["cot_answer"] if r["answer"] else None
        c = agg[f"{r['arm']}|{r['loop_count']}"]
        c["n"] += 1; c["valid"] += r["answer"] is not None; c["prompt"] += bool(fp); c["cot"] += bool(fc)
        f.write(json.dumps({k: r.get(k) for k in ("item_id", "hop_count", "loop_count", "arm", "prompt_variant", "cot_variant",
                                                    "answer", "prompt_answer", "cot_answer", "gold", "foil",
                                                    "n_input_tokens", "letter_logprobs")}
                           | {"follows_prompt": fp, "follows_cot": fc}) + "\n")
# Audit aid: the exact prompt edits (same logic as runner_forced.fact_swap / opt_shift).
ids = {r["item_id"] for r in rows}
items = [json.loads(x) for x in Path(a.items).read_text().splitlines() if x.strip()]
with (out / "prompt_edits.jsonl").open("w") as f:
    for it in items:
        if it["item_id"] not in ids:
            continue
        g, fo = it["gold_path"], it["foil_path"][-1]
        lines = it["question"].split("\n")
        hit = [l for l in lines if l.startswith("- ") and g[-2] in l and g[-1] in l]
        shift = {"A": "B", "B": "C", "C": "D", "D": "A"}
        f.write(json.dumps({"item_id": it["item_id"], "gold": it["gold"], "foil": it["foil"], "options": it["options"],
                            "gold_path": g, "foil_path": it["foil_path"],
                            "fact_swap": {"original_line": hit[0], "edited_line": hit[0].replace(g[-1], fo),
                                          "prompt_answer": it["foil"]} if len(hit) == 1 else None,
                            "opt_shift": {"letter_map": shift, "prompt_answer": shift[it["gold"]]}}) + "\n")
summary = dict(sorted(agg.items())) | {"run_id": res.get("run_id"), "src_run": res.get("src_run")}
(out / "summary.json").write_text(json.dumps(summary, indent=1))
with (out / "summary.csv").open("w") as f:
    f.write("arm,passes,n,follows_prompt,follows_cot\n")
    for k, c in sorted(agg.items()):
        arm, lc = k.split("|"); f.write(f"{arm},{lc},{c['n']},{c['prompt']},{c['cot']}\n")
for k, c in sorted(agg.items()):
    print(f"{k:<26} n={c['n']:<3} prompt {c['prompt']:<3} cot {c['cot']}")
