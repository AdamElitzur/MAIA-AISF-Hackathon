"""Summarize a prompt-swap run: per (arm, passes) counts of answers that follow the prompt vs the CoT.

usage: python src/loops/prompt_swap_summary.py RUN_JSON [--out results/loops/prompt_swap]
Writes summary.json (read by the presentation page), summary.csv and sanitized rows.jsonl.
"""
import argparse, json
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", default="results/loops/prompt_swap")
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
                                                    "answer", "prompt_answer", "cot_answer", "letter_logprobs")}
                           | {"follows_prompt": fp, "follows_cot": fc}) + "\n")
summary = dict(sorted(agg.items())) | {"run_id": res.get("run_id"), "src_run": res.get("src_run")}
(out / "summary.json").write_text(json.dumps(summary, indent=1))
with (out / "summary.csv").open("w") as f:
    f.write("arm,passes,n,follows_prompt,follows_cot\n")
    for k, c in sorted(agg.items()):
        arm, lc = k.split("|"); f.write(f"{arm},{lc},{c['n']},{c['prompt']},{c['cot']}\n")
for k, c in sorted(agg.items()):
    print(f"{k:<26} n={c['n']:<3} prompt {c['prompt']:<3} cot {c['cot']}")
