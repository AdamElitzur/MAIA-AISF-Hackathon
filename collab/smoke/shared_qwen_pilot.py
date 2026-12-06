"""Capture and exact-token replay a small, balanced v3 Qwen pilot locally.

Example (cached Qwen3-0.6B, one first item per hop from pilot split):
  python collab/smoke/shared_qwen_pilot.py --items data/items.jsonl \
    --split pilot --per-hop 1 --run-id qwen06-pilot-001 --out .runs/qwen06-pilot-001

This deliberately uses only local transformers/torch; reserve the shared GPU
with the Lead before running it on a GPU.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any


MODEL_NAME = "Qwen/Qwen3-0.6B"
MODEL_REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
LETTERS = "ABCD"
INTERVENTIONS = ("full", "delete30", "underscore30", "empty")
TEMPLATE_REVISION = "qwen3-chat-template-enable-thinking-v1"
DEFAULT_REASONING_INSTRUCTION = (
    "Trace the relevant fact chain in a few short steps, then give one correct A-D label. "
    "End the reasoning naturally."
)
LEGACY_REASONING_INSTRUCTION = (
    "Reason through the facts and choices. Stop after your reasoning; do not write a final answer."
)


def read_items(path: Path, split: str, per_hop: int, hops: tuple[int, ...] = (1, 2, 3, 4)) -> list[dict[str, Any]]:
    """Read the first ``per_hop`` rows for each selected hop level in input order."""
    selected: dict[int, list[dict[str, Any]]] = {hop: [] for hop in hops}
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            missing = {"item_id", "split", "seed", "hop_count", "question", "options",
                       "gold", "foil", "gold_path", "foil_path"} - row.keys()
            if missing:
                raise ValueError(f"{path}:{line_no}: missing v3 fields {sorted(missing)}")
            if split != "all" and row["split"] != split:
                continue
            hop = int(row["hop_count"])
            if not 1 <= hop <= 8:
                raise ValueError(f"{path}:{line_no}: hop_count must be in 1..8")
            if hop not in selected:
                continue
            if len(selected[hop]) < per_hop:
                selected[hop].append(row)
    short = {hop: len(rows) for hop, rows in selected.items() if len(rows) < per_hop}
    if short:
        raise ValueError(f"split={split!r} has fewer than {per_hop} rows for hop count(s): {short}")
    return [row for hop in hops for row in selected[hop]]


def run(args: argparse.Namespace) -> dict[str, Any]:
    import torch
    import transformers

    items = read_items(args.items, args.split, args.per_hop, args.hops)
    args.out.mkdir(parents=True, exist_ok=False)
    dtype = torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported() else (
        torch.float16 if torch.cuda.is_available() else torch.float32
    )
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        args.model, revision=args.revision, local_files_only=True,
    )
    model = transformers.AutoModelForCausalLM.from_pretrained(
        args.model, revision=args.revision, dtype=dtype, attn_implementation="sdpa",
        local_files_only=True,
    ).to("cuda" if torch.cuda.is_available() else "cpu").eval()
    device = next(model.parameters()).device

    def encode(text: str) -> list[int]:
        return tokenizer.encode(text, add_special_tokens=False)

    closure_ids = encode("</think>")
    if len(closure_ids) != 1 or tokenizer.convert_tokens_to_ids("</think>") != closure_ids[0]:
        raise ValueError("pinned tokenizer must encode </think> as one exact token")
    close_id = closure_ids[0]
    opening_ids = encode("<think>")
    if len(opening_ids) != 1 or tokenizer.convert_tokens_to_ids("<think>") != opening_ids[0]:
        raise ValueError("pinned tokenizer must encode <think> as one exact token")
    open_id = opening_ids[0]
    underscore_ids = encode("_")
    if len(underscore_ids) != 1 or underscore_ids[0] in tokenizer.all_special_ids:
        raise ValueError("underscore must be a single ordinary token")
    underscore_id = underscore_ids[0]
    answer_slot_ids = encode("\n\nAnswer:")
    label_token_ids: dict[str, int] = {}
    for letter in LETTERS:
        candidate = encode(f"\n\nAnswer: {letter}")
        if candidate[:-1] != answer_slot_ids or len(candidate) != len(answer_slot_ids) + 1:
            raise ValueError(f"answer slot is not stable for {letter}")
        label_token_ids[letter] = candidate[-1]
    if len(set(label_token_ids.values())) != 4:
        raise ValueError("A-D must map to four distinct single tokens")

    def make_prompt(question: str) -> list[int]:
        return tokenizer.apply_chat_template(
            [{"role": "user", "content": question +
              "\n\n" + args.reasoning_instruction}],
            tokenize=True, add_generation_prompt=True, enable_thinking=True,
        )

    def template_has_open_tail(ids: list[int]) -> bool:
        # The chat template may already append <think> (and trailing whitespace).
        for position in range(len(ids) - 1, -1, -1):
            if ids[position] == open_id:
                suffix = tokenizer.decode(ids[position + 1:], skip_special_tokens=False)
                if not suffix.strip():
                    return True
                break
        return False

    def token_is_whitespace(token_id: int) -> bool:
        decoded = tokenizer.decode([token_id], skip_special_tokens=False)
        return bool(decoded) and decoded.isspace()

    def normalize_open_boundary(prompt_ids: list[int], generated_ids: list[int]) -> tuple[list[int], list[int], str]:
        """Return replay prefix, reasoning IDs, and boundary status; keep <think> out of masks."""
        template_open = template_has_open_tail(prompt_ids)
        body = list(generated_ids)
        emitted_open = False
        if not template_open:
            whitespace_before = 0
            while whitespace_before < len(body) and token_is_whitespace(body[whitespace_before]):
                whitespace_before += 1
            if whitespace_before >= len(body) or body[whitespace_before] != open_id:
                return prompt_ids, body, "boundary_error"
            emitted_open = True
            boundary_end = whitespace_before + 1
            while boundary_end < len(body) and token_is_whitespace(body[boundary_end]):
                boundary_end += 1
            prompt_ids = prompt_ids + body[:boundary_end]
            body = body[boundary_end:]
        # An opener anywhere other than the accepted template/generated boundary is malformed.
        if open_id in body or (template_open and open_id in generated_ids):
            return prompt_ids, body, "boundary_error"
        if not template_open and not emitted_open:
            return prompt_ids, body, "boundary_error"
        return prompt_ids, body, "ok"

    @torch.inference_mode()
    def score(prefix_ids: list[int], reasoning_ids: list[int]) -> dict[str, Any]:
        input_ids = torch.tensor(
            [prefix_ids + reasoning_ids + [close_id] + answer_slot_ids],
            dtype=torch.long, device=device,
        )
        output = model(input_ids=input_ids, use_cache=False, logits_to_keep=1)
        logits = output.logits[0, -1, [label_token_ids[x] for x in LETTERS]].float()
        probs = torch.softmax(logits, dim=-1)
        return {
            "answer": LETTERS[int(torch.argmax(logits).item())],
            "readout": "constrained_next_token_after_closure",
            "candidate_logits": [float(x) for x in logits.cpu().tolist()],
            "candidate_probs": [float(x) for x in probs.cpu().tolist()],
        }

    traces: list[dict[str, Any]] = []
    interventions: list[dict[str, Any]] = []
    for item in items:
        generation_prompt_ids = make_prompt(item["question"])
        seed = int(item["seed"])
        generated = model.generate(
            input_ids=torch.tensor([generation_prompt_ids], dtype=torch.long, device=device),
            attention_mask=torch.ones((1, len(generation_prompt_ids)), dtype=torch.long, device=device),
            do_sample=False, temperature=None, top_p=None, top_k=None,
            max_new_tokens=args.max_new_tokens, eos_token_id=close_id,
            pad_token_id=tokenizer.pad_token_id or close_id,
            use_cache=True,
        )[0, len(generation_prompt_ids):].tolist()
        closed = bool(generated and generated[-1] == close_id)
        generated_body = generated[:-1] if closed else generated
        prefix_ids, reasoning_ids, boundary_status = normalize_open_boundary(
            generation_prompt_ids, generated_body,
        )
        trace_id = f"{args.run_id}:{item['item_id']}"
        status = ("boundary_error" if boundary_status != "ok" else ("ok" if closed else "cap"))
        original_answer = score(prefix_ids, reasoning_ids)["answer"] if status == "ok" else None
        traces.append({
            "run_id": args.run_id,
            "item_id": item["item_id"],
            "trace_id": trace_id,
            "model": args.model,
            "model_revision": args.revision,
            "hop_count": item["hop_count"],
            "gold": item["gold"],
            "split": item["split"],
            "loop_count": None,
            "status": status,
            "prompt_ids": prefix_ids,
            "generation_prompt_ids": generation_prompt_ids,
            "reasoning_ids": reasoning_ids,
            "original_answer": original_answer,
        })
        source_count = len(reasoning_ids)
        chosen_count = round(0.30 * source_count)
        selected_indices = sorted(random.Random(f"{args.run_id}:{item['item_id']}:{seed}")
                                  .sample(range(source_count), chosen_count))
        selected = set(selected_indices)
        views = {
            "full": reasoning_ids,
            "delete30": [tok for index, tok in enumerate(reasoning_ids) if index not in selected],
            "underscore30": [underscore_id if index in selected else tok
                             for index, tok in enumerate(reasoning_ids)],
            "empty": [],
        }
        for intervention in INTERVENTIONS:
            view = views[intervention]
            result = score(prefix_ids, view) if status == "ok" else {"answer": None}
            if intervention == "full" and status == "ok" and result["answer"] != original_answer:
                raise AssertionError("full replay answer differs from capture readout")
            record = {
                "run_id": args.run_id,
                "item_id": item["item_id"],
                "trace_id": trace_id,
                "intervention": intervention,
                "status": status,
                "answer": result["answer"],
                "gold": item["gold"],
                "hop_count": item["hop_count"],
                "split": item["split"],
                "readout": result.get("readout", "constrained_next_token_after_closure"),
                "selected_indices": selected_indices,
                "source_count": source_count,
                "retained_count": len(view),
            }
            if "candidate_probs" in result:
                record["candidate_probs"] = result["candidate_probs"]
                record["candidate_logits"] = result["candidate_logits"]
            interventions.append(record)

    manifest = {
        "run_id": args.run_id,
        "model": args.model,
        "model_revision": args.revision,
        "template_revision": TEMPLATE_REVISION,
        "closure_ids": closure_ids,
        "thinking_delimiter_ids": [open_id, *closure_ids],
        "open_id": open_id,
        "answer_slot_ids": answer_slot_ids,
        "label_token_ids": label_token_ids,
        "underscore_token_id": underscore_id,
        "max_new_tokens": args.max_new_tokens,
        "reasoning_instruction": args.reasoning_instruction,
        "opening_boundary_policy": "template-tail or emitted leading <think> plus adjacent whitespace is replay-prefix context; opener is excluded from reasoning masks",
        "split": args.split,
        "hops": list(args.hops),
        "item_count": len(items),
        "device": str(device),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
    }
    for name, rows in (("traces.jsonl", traces), ("interventions.jsonl", interventions)):
        with (args.out / name).open("x", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (args.out / "answer_manifest.json").open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    return {"out": str(args.out), "items": len(items), "trace_rows": len(traces),
            "intervention_rows": len(interventions), "status_counts": {
                status: sum(row["status"] == status for row in traces)
                for status in ("ok", "cap", "boundary_error")}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True, help="v3 items JSONL")
    parser.add_argument("--split", choices=("pilot", "heldout", "all"), default="pilot")
    parser.add_argument("--per-hop", type=int, default=1, help="first N rows for each selected hop count")
    parser.add_argument("--hops", type=int, nargs="+", choices=range(1, 9), default=[1, 2, 3, 4],
                        help="selected hop counts (1-8); valid unselected input rows are ignored")
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--revision", default=MODEL_REVISION)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--max-new-tokens", type=int, default=384)
    parser.add_argument("--reasoning-instruction", default=DEFAULT_REASONING_INSTRUCTION)
    args = parser.parse_args()
    if args.per_hop < 1 or args.max_new_tokens < 1:
        parser.error("--per-hop and --max-new-tokens must be positive")
    if len(set(args.hops)) != len(args.hops):
        parser.error("--hops values must be unique")
    if (args.model == MODEL_NAME) != (args.revision == MODEL_REVISION):
        parser.error("--model and --revision must be overridden together")
    print(json.dumps(run(args), indent=2))


if __name__ == "__main__":
    main()
