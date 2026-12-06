"""Score verified pre-answer edits on one H100 without generating more reasoning."""
import json
import os
from pathlib import Path
import sys

import modal

app = modal.App("maia-qwen-preanswer")
image = modal.Image.from_registry("pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime").pip_install(
    "transformers==4.57.6", "peft==0.18.1"
).add_local_file("src/exp/replay.py", "/pilot/replay.py", copy=True)
cache = modal.Volume.from_name("maia-qwen-smoke-cache")


@app.function(gpu="H100", image=image, volumes={"/model-cache": cache}, timeout=300)
def score(manifest, prompts, edits):
    os.environ.update(HF_HOME="/model-cache", HF_HUB_OFFLINE="1")
    sys.path.insert(0, "/pilot")
    from replay import make_backend

    backend = make_backend(manifest=manifest)
    responses = backend.answer_batch([{
        "input_token_ids": prompts[edit["trace_id"]] + edit["reasoning_ids"]
        + manifest["closure_ids"] + manifest["answer_slot_ids"],
        "label_token_ids": manifest["label_token_ids"],
    } for edit in edits])
    fields = ("item_id", "trace_id", "pair_id", "intervention", "hop_count", "hop_index",
              "steps_remaining", "gold", "intended_foil")
    return [dict({key: edit[key] for key in fields}, answer=response["answer"],
                 candidate_probabilities=response["candidate_probabilities"])
            for edit, response in zip(edits, responses)]


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


@app.local_entrypoint()
def main(run: str, output: str):
    root = Path(run)
    target = Path(output)
    if not target.resolve().is_relative_to(Path(".runs").resolve()) or target.exists():
        raise ValueError("Choose a new output file under .runs/")
    manifest = json.loads((root / "answer_manifest.json").read_text())
    traces = read_rows(root / "traces.jsonl")
    prompts = {row["trace_id"]: row["prompt_ids"] for row in traces if row["status"] == "ok"}
    pairs = {}
    for row in read_rows(root / "edits_preanswer.jsonl"):
        if row.get("eligible") and row["checks"]["length_matched"]:
            pairs.setdefault(row["pair_id"], []).append(row)
    edits = []
    for pair_id, pair in pairs.items():
        if {row["intervention"] for row in pair} != {"true_preanswer", "false_preanswer"} or len(pair) != 2:
            raise ValueError(f"Expected a matched true/false pair: {pair_id}")
        if len({len(row["reasoning_ids"]) for row in pair}) != 1:
            raise ValueError(f"Unequal token count: {pair_id}")
        if any(row["trace_id"] not in prompts for row in pair):
            raise ValueError(f"Missing exact prompt: {pair_id}")
        edits.extend(pair)
    if not edits:
        raise ValueError("No verified pairs to score")
    rows = score.remote(manifest, prompts, edits)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as file:
        file.writelines(json.dumps(row) + "\n" for row in rows)
    print(f"Scored {len(rows)} readouts on {len(pairs)} pairs across {len({r['item_id'] for r in rows})} items")
