"""Capture body-only Qwen reasoning and its constrained original answer."""

import argparse
import hashlib
import json
from pathlib import Path

from src.exp.replay import make_backend

DEFAULT_INSTRUCTION = "Trace the relevant fact chain in a few short steps, then give one correct A-D label."
LABELS = "ABCD"


def select_items(data, split, hops, per_hop):
    counts = dict.fromkeys(hops, 0)
    accepted = []
    for line in data.splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        hop = item["hop_count"]
        if item["split"] == split and counts.get(hop, per_hop) < per_hop:
            accepted.append(item)
            counts[hop] += 1
    if any(count != per_hop for count in counts.values()):
        raise ValueError(f"Expected {per_hop} items per hop in {split}: {counts}")
    return accepted


def split_reasoning(tokenizer, prompt, generated, opener, closer):
    def whitespace(ids):
        return not tokenizer.decode(ids, skip_special_tokens=False).strip()

    closed = bool(generated) and generated[-1] == closer
    body = generated[:-1] if closed else generated
    if opener not in prompt or not whitespace(prompt[prompt.index(opener) + 1:]):
        if opener not in body or not whitespace(body[:body.index(opener)]):
            return prompt, body, "boundary_error"
        end = body.index(opener) + 1
        while end < len(body) and whitespace(body[end:end + 1]):
            end += 1
        prompt, body = prompt + body[:end], body[end:]
    if opener in body or closer in body:
        return prompt, body, "boundary_error"
    return prompt, body, "ok" if closed else "cap"


def capture(backend, items, output, manifest):
    torch = backend.torch
    tokenizer = backend.tokenizer()
    model = backend.model
    opener = tokenizer.convert_tokens_to_ids("<think>")
    closer = tokenizer.convert_tokens_to_ids("</think>")
    slot = tokenizer.encode("\n\nAnswer:", add_special_tokens=False)
    manifest.update({
        "thinking_delimiter_ids": [opener, closer],
        "closure_ids": [closer],
        "answer_slot_ids": slot,
        "item_ids": [item["item_id"] for item in items],
        "template_sha256": hashlib.sha256(tokenizer.chat_template.encode()).hexdigest(),
        "readout": "argmax over the four answer tokens after the canonical slot",
    })
    if tokenizer.encode("<think>", add_special_tokens=False) != [opener] or (
        tokenizer.encode("</think>", add_special_tokens=False) != [closer]
    ):
        raise ValueError("Expected Qwen's single-token thinking delimiters")
    for letter, label_id in manifest["label_token_ids"].items():
        if tokenizer.encode(f"\n\nAnswer: {letter}", add_special_tokens=False) != slot + [label_id]:
            raise ValueError(f"The answer slot does not preserve its prefix for {letter}")

    output.mkdir(parents=True, exist_ok=False)
    (output / "answer_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    with (output / "traces.jsonl").open("x", encoding="utf-8") as file:
        for item in items:
            question = item["question"] + "\n\n" + manifest["reasoning_instruction"]
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": question}], tokenize=True,
                add_generation_prompt=True, enable_thinking=True,
            )
            inputs = torch.tensor([prompt], device=backend.device)
            with torch.inference_mode():
                generated = model.generate(
                    input_ids=inputs, attention_mask=torch.ones_like(inputs),
                    max_new_tokens=manifest["max_new_tokens"], eos_token_id=closer,
                    pad_token_id=tokenizer.pad_token_id, do_sample=False,
                    temperature=None, top_p=None, top_k=None, use_cache=True,
                )[0, len(prompt):].tolist()
            prefix, body, status = split_reasoning(tokenizer, prompt, generated, opener, closer)
            # Scores come from the original sequence before splitting its opening boundary.
            original = None
            if status == "ok":
                original = backend.answer_batch([{
                    "input_token_ids": prompt + generated + slot,
                    "label_token_ids": manifest["label_token_ids"],
                }])[0]["answer"]
                if prefix + body + [closer] != prompt + generated:
                    raise AssertionError("The split changed the original token sequence")
            row = {key: item[key] for key in ("item_id", "gold", "hop_count", "split", "seed")}
            row.update(
                run_id=manifest["run_id"], trace_id=f'{manifest["run_id"]}:{item["item_id"]}',
                model=manifest["model"], model_revision=manifest["model_revision"],
                loop_count=None, prompt_ids=prefix, reasoning_ids=body,
                status=status, original_answer=original,
            )
            file.write(json.dumps(row) + "\n")
            file.flush()
            print(f"{item['item_id']} {status} {len(body)}", flush=True)


def main():
    from transformers import AutoTokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--split", choices=("pilot", "heldout"), default="pilot")
    parser.add_argument("--hops", type=int, nargs="+", default=list(range(1, 9)))
    parser.add_argument("--per-hop", type=int, default=1)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--reasoning-instruction", default=DEFAULT_INSTRUCTION)
    args = parser.parse_args()
    if min(args.per_hop, args.max_new_tokens) < 1 or len(set(args.hops)) != len(args.hops):
        parser.error("Choose distinct hops and positive counts and caps")
    data = args.items.read_text(encoding="utf-8")
    items = select_items(data, args.split, args.hops, args.per_hop)
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    labels = {
        letter: tokenizer.encode(f"\n\nAnswer: {letter}", add_special_tokens=False)[-1]
        for letter in LABELS
    }
    manifest = {
        "run_id": args.run_id, "model": args.model, "model_revision": args.revision,
        "label_token_ids": labels, "max_new_tokens": args.max_new_tokens, "split": args.split,
        "reasoning_instruction": args.reasoning_instruction,
        "items_sha256": hashlib.sha256(args.items.read_bytes()).hexdigest(),
    }
    capture(make_backend(manifest=manifest), items, args.out, manifest)


if __name__ == "__main__":
    main()
