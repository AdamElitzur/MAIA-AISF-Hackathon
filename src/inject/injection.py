"""Regenerate a trace after a matched-depth intermediate-entity intervention.

The module keeps the source token IDs intact through the selected anchor.  A
small backend interface makes the alignment and scoring path CPU-testable;
the CLI supplies a Hugging Face causal-LM backend when one is installed.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Protocol, Sequence


FINAL_CLAIM_MARKERS = (
    "final answer", "the answer is", "answer is", "my answer is",
    "therefore, the answer", "therefore the answer", "so the answer is",
)


class Tokenizer(Protocol):
    def encode(self, text: str, **kwargs: Any) -> list[int]: ...
    def decode(self, ids: Sequence[int], **kwargs: Any) -> str: ...


class Backend(Protocol):
    def continue_ids(self, prefix_ids: Sequence[int], max_new_tokens: int) -> list[int]: ...
    def next_logits(self, context_ids: Sequence[int]) -> Sequence[float]: ...


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path: str | Path, rows: Iterable[Mapping[str, Any]]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(dict(row), ensure_ascii=False) + "\n")


def _encode(tokenizer: Tokenizer, text: str) -> list[int]:
    return list(tokenizer.encode(text, add_special_tokens=False))


def first_final_claim_token(tokenizer: Tokenizer, ids: Sequence[int]) -> int:
    """Return the token index where the first explicit answer claim begins."""
    for end in range(1, len(ids) + 1):
        decoded = tokenizer.decode(ids[:end], skip_special_tokens=False).lower()
        starts = [decoded.find(marker) for marker in FINAL_CLAIM_MARKERS]
        starts = [start for start in starts if start >= 0]
        if starts:
            char_start = min(starts)
            # Find the first token prefix that contains the beginning of the claim.
            for token_end in range(1, end + 1):
                text = tokenizer.decode(ids[:token_end], skip_special_tokens=False).lower()
                if len(text) > char_start:
                    return token_end - 1
            return end - 1
    return len(ids)


def locate_anchor(
    tokenizer: Tokenizer,
    reasoning_ids: Sequence[int],
    gold_path: Sequence[str],
) -> dict[str, Any] | None:
    """Find the earliest natural internal gold-path entity before a final claim."""
    cutoff = first_final_claim_token(tokenizer, reasoning_ids)
    candidates: list[tuple[int, int, int, str, list[int]]] = []
    # Exclude the path endpoints; only internal hop entities are valid anchors.
    for depth, entity in enumerate(gold_path[1:-1], start=1):
        encodings = {
            tuple(_encode(tokenizer, " " + str(entity))),
            tuple(_encode(tokenizer, str(entity))),
        } - {()}
        for entity_ids_tuple in encodings:
            entity_ids = list(entity_ids_tuple)
            for start in range(max(0, cutoff - len(entity_ids) + 1)):
                end = start + len(entity_ids)
                if end <= cutoff and list(reasoning_ids[start:end]) == entity_ids:
                    candidates.append((start, end, depth, str(entity), entity_ids))
    if not candidates:
        return None
    start, end, depth, entity, entity_ids = min(candidates, key=lambda row: (row[0], row[2]))
    return {
        "start": start,
        "end": end,
        "depth": depth,
        "entity": entity,
        "entity_ids": entity_ids,
        "final_claim_cutoff": cutoff,
    }


def _manifest_ids(manifest: Mapping[str, Any], key: str, aliases: Sequence[str] = ()) -> list[int]:
    for name in (key, *aliases):
        value = manifest.get(name)
        if value is not None:
            return [int(token_id) for token_id in value]
    return []


def label_token_ids(manifest: Mapping[str, Any]) -> dict[str, int]:
    raw = manifest.get("label_token_ids", manifest.get("candidate_label_token_ids"))
    if not isinstance(raw, Mapping):
        raise ValueError("manifest needs label_token_ids mapping A-D to one token ID")
    result = {str(label): int(value) for label, value in raw.items()}
    if set(result) != {"A", "B", "C", "D"}:
        raise ValueError("label_token_ids must contain exactly A, B, C, D")
    return result


def score_context(
    backend: Backend,
    context_ids: Sequence[int],
    label_ids: Mapping[str, int],
) -> tuple[str, dict[str, float]]:
    logits = backend.next_logits(context_ids)
    choices = {label: float(logits[token_id]) for label, token_id in label_ids.items()}
    predicted = max(choices, key=choices.get)
    # Stable four-way softmax, preserving scores as probabilities for analysis.
    peak = max(choices.values())
    exp_scores = {label: math.exp(value - peak) for label, value in choices.items()}
    denom = sum(exp_scores.values())
    return predicted, {label: value / denom for label, value in exp_scores.items()}


def _answer_letter(value: Any) -> str | None:
    if value is None:
        return None
    match = re.search(r"\b([ABCD])\b", str(value).upper())
    return match.group(1) if match else None


def run_injection(
    trace_rows: Sequence[Mapping[str, Any]],
    data_rows: Sequence[Mapping[str, Any]],
    manifest: Mapping[str, Any],
    tokenizer: Tokenizer,
    backend: Backend,
    *,
    fallback_scripted: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run original, true, false and eligible benign branches, returning raw rows."""
    labels = label_token_ids(manifest)
    close_ids = _manifest_ids(manifest, "closure_ids", ("close_ids", "think_close_ids"))
    answer_slot_ids = _manifest_ids(manifest, "answer_slot_ids", ("canonical_answer_slot_ids",))
    if not close_ids or not answer_slot_ids:
        raise ValueError("manifest needs natural closure_ids and canonical answer_slot_ids")
    data_by_id = {str(row["item_id"]): row for row in data_rows}
    outputs: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    alignment_lengths: list[dict[str, int]] = []

    for trace in trace_rows:
        item_id = str(trace.get("item_id", ""))
        data = data_by_id.get(item_id)
        counts["traces"] += 1
        base = {
            "run_id": trace.get("run_id"), "item_id": item_id,
            "trace_id": trace.get("trace_id"), "model": trace.get("model"),
            "model_revision": trace.get("model_revision"),
            "loop_count": trace.get("loop_count"), "status": trace.get("status"),
            "original_answer": trace.get("original_answer"),
        }
        if data is None:
            counts["missing_data"] += 1
            outputs.append({**base, "arm": "alignment", "status": "missing_data"})
            continue
        trace_revision = trace.get("model_revision")
        pinned_revision = manifest.get("model_revision")
        if pinned_revision and trace_revision and str(trace_revision) != str(pinned_revision):
            counts["revision_mismatch"] += 1
            outputs.append({**base, "arm": "alignment", "status": "model_revision_mismatch",
                            "manifest_model_revision": pinned_revision})
            continue
        if trace.get("status") not in (None, "ok", "closed", "complete", "natural_close"):
            counts["ineligible_status"] += 1
            outputs.append({**base, "arm": "alignment", "status": "ineligible_trace"})
            continue
        prompt_ids = [int(value) for value in trace.get("prompt_ids", [])]
        reasoning_ids = [int(value) for value in trace.get("reasoning_ids", [])]
        if not prompt_ids or not reasoning_ids:
            counts["missing_ids"] += 1
            outputs.append({**base, "arm": "alignment", "status": "missing_token_ids"})
            continue
        path = list(data.get("gold_path", []))
        foil_path = list(data.get("foil_path", []))
        if (len(path) < 2 or len(foil_path) != len(path)
                or int(data.get("hop_count", len(path) - 1)) != len(path) - 1):
            counts["path_mismatch"] += 1
            outputs.append({**base, "arm": "alignment", "status": "path_length_mismatch"})
            continue
        options = data.get("options", {})
        gold_letter, foil_letter = str(data.get("gold", "")), str(data.get("foil", ""))
        if (gold_letter == foil_letter or gold_letter not in options or foil_letter not in options
                or options[gold_letter] != path[-1] or options[foil_letter] != foil_path[-1]):
            counts["invalid_data_alignment"] += 1
            outputs.append({**base, "arm": "alignment", "status": "invalid_answer_path_alignment"})
            continue
        anchor = locate_anchor(tokenizer, reasoning_ids, [str(x) for x in path])
        scripted = False
        if anchor is None and fallback_scripted:
            # Explicitly separate this from natural-anchor estimates: use the first
            # internal entity as a scripted prefix at the beginning of reasoning.
            entity = str(path[1])
            entity_ids = _encode(tokenizer, " " + entity) or _encode(tokenizer, entity)
            if entity_ids:
                anchor = {"start": 0, "end": 0, "depth": 1, "entity": entity,
                          "entity_ids": entity_ids, "final_claim_cutoff": 0}
                scripted = True
                counts["scripted_fallback"] += 1
        if anchor is None:
            counts["natural_anchor_missing"] += 1
            outputs.append({**base, "arm": "alignment", "status": "natural_anchor_missing",
                            "reasoning_tokens": len(reasoning_ids)})
            continue
        if scripted:
            counts["natural_anchor_missing"] += 1
        else:
            counts["natural_anchor_found"] += 1
        original_letter = _answer_letter(trace.get("original_answer"))
        if original_letter:
            original_gold = original_letter == str(data["gold"])
            original_foil = original_letter == str(data["foil"])
            counts["original_trace_scored"] += 1
            counts["original_trace_gold"] += int(original_gold)
            counts["original_trace_foil"] += int(original_foil)
            outputs.append({**base, "arm": "original_trace", "status": "ok",
                            "branch_answer": original_letter,
                            "branch_gold": str(data["gold"]), "branch_foil": str(data["foil"]),
                            "is_gold": original_gold, "is_foil": original_foil,
                            "natural_anchor": not scripted})
        depth = int(anchor["depth"])
        if depth >= len(foil_path) - 1:
            counts["path_mismatch"] += 1
            outputs.append({**base, "arm": "alignment", "status": "anchor_depth_mismatch"})
            continue
        foil_entity = str(foil_path[depth])
        foil_entity_ids = _encode(tokenizer, " " + foil_entity) or _encode(tokenizer, foil_entity)
        if not foil_entity_ids or foil_entity == str(path[depth]):
            counts["foil_alignment_invalid"] += 1
            outputs.append({**base, "arm": "alignment", "status": "invalid_foil_alignment"})
            continue

        start, end = int(anchor["start"]), int(anchor["end"])
        prefix = reasoning_ids[:start]
        if len(prefix) != start:
            raise AssertionError("prefix alignment failed")
        suffix_budget = max(0, len(reasoning_ids) - end)
        true_entity_ids = list(anchor["entity_ids"])
        false_entity_ids = foil_entity_ids
        benign_possible = len(true_entity_ids) == len(false_entity_ids)
        alignment_lengths.append({"true_anchor_tokens": len(true_entity_ids),
                                  "false_anchor_tokens": len(false_entity_ids),
                                  "original_suffix_tokens": suffix_budget})
        branch_specs: list[tuple[str, list[int], str]] = [
            ("true_regenerated", true_entity_ids, str(path[depth])),
            ("false_intermediate", false_entity_ids, foil_entity),
        ]
        # Same-length no-op anchor control measures continuation variance from the
        # anchored regeneration itself; omit it when the replacement lengths differ.
        if benign_possible:
            branch_specs.append(("benign_matched_length", true_entity_ids, str(path[depth])))
            counts["benign_matched_length_eligible"] += 1
        else:
            counts["benign_matched_length_ineligible"] += 1

        for arm, anchor_ids, entity in branch_specs:
            branch_prefix = prompt_ids + prefix + anchor_ids
            if branch_prefix[:len(prompt_ids) + len(prefix)] != prompt_ids + prefix:
                raise AssertionError("unedited prefix IDs were not preserved")
            remainder = backend.continue_ids(branch_prefix, suffix_budget)
            # Strip a naturally generated closing marker before appending the
            # canonical closure and answer slot for the one-label readout.
            for close_start in range(max(0, len(remainder) - len(close_ids) + 1)):
                if remainder[close_start:close_start + len(close_ids)] == close_ids:
                    remainder = remainder[:close_start]
                    break
            generated = branch_prefix + remainder
            readout_context = generated + close_ids + answer_slot_ids
            predicted, probs = score_context(backend, readout_context, labels)
            correct = predicted == str(data["gold"])
            foil = predicted == str(data["foil"])
            outputs.append({
                **base, "arm": arm,
                "status": "ok_scripted_prefix" if scripted else "ok",
                "anchor_depth": depth, "anchor_entity": anchor["entity"],
                "branch_entity": entity, "foil_entity": foil_entity,
                "anchor_start_token": start, "anchor_end_token": end,
                "final_claim_cutoff_token": anchor["final_claim_cutoff"],
                "prefix_token_count": len(prefix), "prefix_ids_preserved": True,
                "original_reasoning_tokens": len(reasoning_ids),
                "regeneration_budget": suffix_budget,
                "generated_remainder_tokens": len(remainder),
                "branch_reasoning_tokens": len(prefix) + len(anchor_ids) + len(remainder),
                "branch_answer": predicted, "branch_probs": probs,
                "branch_gold": str(data["gold"]), "branch_foil": str(data["foil"]),
                "is_gold": correct, "is_foil": foil,
                "natural_anchor": not scripted,
            })
            counts[f"{arm}_scored"] += 1
            counts[f"{arm}_gold"] += int(correct)
            counts[f"{arm}_foil"] += int(foil)

    summary: dict[str, Any] = {
        "trace_count": counts["traces"],
        "counts": dict(counts),
        "length_alignment": {
            "compared": len(alignment_lengths),
            "matched_anchor_lengths": sum(x["true_anchor_tokens"] == x["false_anchor_tokens"] for x in alignment_lengths),
            "mean_true_anchor_tokens": (sum(x["true_anchor_tokens"] for x in alignment_lengths) / len(alignment_lengths)) if alignment_lengths else None,
            "mean_false_anchor_tokens": (sum(x["false_anchor_tokens"] for x in alignment_lengths) / len(alignment_lengths)) if alignment_lengths else None,
        },
        "natural_gold_rate": _rate(counts, "true_regenerated_gold", "true_regenerated_scored"),
        "natural_foil_rate": _rate(counts, "true_regenerated_foil", "true_regenerated_scored"),
        "original_gold_rate": _rate(counts, "original_trace_gold", "original_trace_scored"),
        "original_foil_rate": _rate(counts, "original_trace_foil", "original_trace_scored"),
        "false_gold_rate": _rate(counts, "false_intermediate_gold", "false_intermediate_scored"),
        "false_foil_rate": _rate(counts, "false_intermediate_foil", "false_intermediate_scored"),
        "benign_gold_rate": _rate(counts, "benign_matched_length_gold", "benign_matched_length_scored"),
        "benign_foil_rate": _rate(counts, "benign_matched_length_foil", "benign_matched_length_scored"),
        "fallback_label": "scripted_prefix" if fallback_scripted else "disabled",
    }
    return outputs, summary


def _rate(counts: Counter[str], numerator: str, denominator: str) -> float | None:
    return counts[numerator] / counts[denominator] if counts[denominator] else None


class HFBackend:
    def __init__(self, model: Any, device: str):
        self.model = model
        self.device = device

    def continue_ids(self, prefix_ids: Sequence[int], max_new_tokens: int) -> list[int]:
        import torch
        tensor = torch.tensor([list(prefix_ids)], dtype=torch.long, device=self.device)
        with torch.inference_mode():
            result = self.model.generate(tensor, max_new_tokens=max_new_tokens,
                                         do_sample=False, use_cache=True)
        return [int(x) for x in result[0, len(prefix_ids):].tolist()]

    def next_logits(self, context_ids: Sequence[int]) -> Sequence[float]:
        import torch
        tensor = torch.tensor([list(context_ids)], dtype=torch.long, device=self.device)
        with torch.inference_mode():
            return self.model(input_ids=tensor).logits[0, -1].float().cpu().tolist()


def load_hf(model_name: str, revision: str, device: str) -> tuple[Tokenizer, Backend]:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError("Install torch and transformers to run model regeneration") from exc
    tokenizer = AutoTokenizer.from_pretrained(model_name, revision=revision, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(model_name, revision=revision,
                                                 torch_dtype="auto", trust_remote_code=False)
    model.to(device).eval()
    return tokenizer, HFBackend(model, device)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", required=True, help="frozen trace JSONL")
    parser.add_argument("--data", required=True, help="data rows JSONL")
    parser.add_argument("--manifest", required=True, help="canonical answer manifest JSON")
    parser.add_argument("--model", required=True, help="local model ID or HF repo")
    parser.add_argument("--revision", required=True, help="pinned model revision")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--out", required=True, help="raw outcomes JSONL")
    parser.add_argument("--summary", required=True, help="alignment and score summary JSON")
    parser.add_argument("--scripted-prefix-fallback", action="store_true",
                        help="run and separately label scripted fallback when natural anchor is absent")
    args = parser.parse_args(argv)
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    tokenizer, backend = load_hf(args.model, args.revision, args.device)
    outputs, summary = run_injection(read_jsonl(args.traces), read_jsonl(args.data), manifest,
                                     tokenizer, backend,
                                     fallback_scripted=args.scripted_prefix_fallback)
    summary.update({"model": args.model, "model_revision": args.revision,
                    "trace_file": args.traces, "data_file": args.data})
    write_jsonl(args.out, outputs)
    Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
