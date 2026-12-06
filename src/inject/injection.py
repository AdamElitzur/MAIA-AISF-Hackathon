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


# ---------------------------------------------------------------------------
# Adam's half: construct verified true/false edit records (no model calls).
# Francesco's runner consumes these rows: prompt_ids + prefix_ids + replacement_ids,
# then continues with the same budget on both arms.
# ---------------------------------------------------------------------------

EDIT_ARMS = ("true_intermediate", "false_intermediate")
REASONING_ID_KEYS = ("reasoning_ids", "reasoning_token_ids", "cot_token_ids", "trace_ids")
REASONING_TEXT_KEYS = ("reasoning", "reasoning_text", "cot")


def token_offsets(tokenizer: Tokenizer, ids: Sequence[int]) -> tuple[str, list[int]]:
    """Return the decoded text and the character offset where each token starts.

    ``offsets`` has ``len(ids) + 1`` entries; token ``i`` covers
    ``text[offsets[i]:offsets[i + 1]]``.
    """
    ids = [int(token_id) for token_id in ids]
    text = tokenizer.decode(ids, skip_special_tokens=False)
    pieces = [tokenizer.decode([token_id], skip_special_tokens=False) for token_id in ids]
    if "".join(pieces) == text:
        offsets = [0]
        for piece in pieces:
            offsets.append(offsets[-1] + len(piece))
        return text, offsets
    # Tokens that do not decode independently (multi-byte splits, joining tokenizers).
    offsets = [0]
    for end in range(1, len(ids) + 1):
        offsets.append(len(tokenizer.decode(ids[:end], skip_special_tokens=False)))
    offsets[-1] = len(text)
    return text, offsets


def _mentions(text: str, entity: str) -> list[tuple[int, int]]:
    pattern = r"(?<![A-Za-z0-9])" + re.escape(entity) + r"(?![A-Za-z0-9])"
    return [(m.start(), m.end()) for m in re.finditer(pattern, text)]


def first_final_claim_char(text: str) -> int:
    """Character index of the first explicit answer claim, or ``len(text)``."""
    lowered = text.lower()
    starts = [lowered.find(marker) for marker in FINAL_CLAIM_MARKERS]
    starts = [start for start in starts if start >= 0]
    return min(starts) if starts else len(text)


def find_text_anchors(text: str, gold_path: Sequence[str]) -> list[dict[str, Any]]:
    """First mention of every internal gold-path entity before a final answer claim.

    Sorted by position; the earliest is the primary anchor. The first mention is used so
    that the shared prefix never states the true intermediate.
    """
    cutoff = first_final_claim_char(text)
    anchors = []
    for depth, entity in enumerate(gold_path[1:-1], start=1):
        spans = _mentions(text, str(entity))
        if spans and spans[0][1] <= cutoff:
            anchors.append({"depth": depth, "entity": str(entity), "char_start": spans[0][0],
                            "char_end": spans[0][1], "mentions_total": len(spans)})
    return sorted(anchors, key=lambda row: row["char_start"])


def _trace_reasoning(trace: Mapping[str, Any]) -> tuple[list[int] | None, str | None]:
    ids = next((trace[k] for k in REASONING_ID_KEYS if trace.get(k)), None)
    text = next((trace[k] for k in REASONING_TEXT_KEYS if trace.get(k)), None)
    return ([int(x) for x in ids] if ids else None), text


def build_edits(
    trace_rows: Sequence[Mapping[str, Any]],
    data_rows: Sequence[Mapping[str, Any]],
    tokenizer: Tokenizer | None = None,
    *,
    all_hops: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build paired true/false intermediate edits for every trace with a natural anchor.

    Returns ``(rows, summary)``. An eligible trace yields two rows per anchor (one per arm in
    ``EDIT_ARMS``) that share ``pair_id``, ``prefix_ids`` and ``budget``. Traces without a
    usable anchor yield one row with a non-``ok`` status so coverage is countable.
    With token IDs the edit is exact: ``prefix_ids + replacement_ids`` of the true arm equals
    the original reasoning through the anchor. Without IDs (text routes) only the ``*_text``
    fields are filled.
    """
    data_by_id = {str(row["item_id"]): row for row in data_rows}
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    for trace in trace_rows:
        counts["traces"] += 1
        item_id = str(trace.get("item_id", ""))
        base = {"run_id": trace.get("run_id"), "item_id": item_id, "trace_id": trace.get("trace_id"),
                "model": trace.get("model"), "model_revision": trace.get("model_revision"),
                "loop_count": trace.get("loop_count")}

        def skip(status: str, **extra: Any) -> None:
            counts[status] += 1
            rows.append({**base, "intervention": "false_intermediate", "status": status,
                         "eligible": False, **extra})

        item = data_by_id.get(item_id)
        if item is None:
            skip("missing_data")
            continue
        gold_path = [str(x) for x in item["gold_path"]]
        foil_path = [str(x) for x in item["foil_path"]]
        base.update(hop_count=int(item["hop_count"]), gold=str(item["gold"]), intended_foil=str(item["foil"]))
        if len(gold_path) != len(foil_path) or len(gold_path) != int(item["hop_count"]) + 1:
            skip("path_length_mismatch")
            continue
        if len(gold_path) < 3:
            skip("one_hop_no_intermediate")
            continue
        if trace.get("status") not in (None, "ok", "closed", "complete", "natural_close"):
            skip("ineligible_trace", trace_status=trace.get("status"))
            continue
        ids, text = _trace_reasoning(trace)
        offsets = None
        if ids is not None and tokenizer is not None:
            text, offsets = token_offsets(tokenizer, ids)
        if not text:
            skip("missing_reasoning")
            continue
        anchors = find_text_anchors(text, gold_path)
        if not anchors:
            late = any(_mentions(text, e) for e in gold_path[1:-1])
            skip("anchor_after_final_claim" if late else "natural_anchor_missing",
                 reasoning_chars=len(text), reasoning_tokens=len(ids) if ids else None)
            continue
        counts["natural_anchor_found"] += 1
        for rank, anchor in enumerate(anchors if all_hops else anchors[:1]):
            depth = anchor["depth"]
            true_entity, false_entity = gold_path[depth], foil_path[depth]
            s, e = anchor["char_start"], anchor["char_end"]
            prefix_text = text[:s]
            checks = {
                "anchor_kind": "natural", "primary": rank == 0, "mention_index": 0,
                "true_mentions_total": anchor["mentions_total"],
                "anchor_fraction": round(s / max(1, len(text)), 4),
                "true_entity_in_prefix": bool(_mentions(prefix_text, true_entity)),
                "false_entity_in_prefix": bool(_mentions(prefix_text, false_entity)),
                "gold_answer_in_prefix": bool(_mentions(prefix_text, gold_path[-1])),
                "foil_answer_in_prefix": bool(_mentions(prefix_text, foil_path[-1])),
            }
            pair = {**base, "pair_id": f"{trace.get('trace_id')}:hop{depth}", "status": "ok", "eligible": True,
                    "hop_index": depth, "steps_remaining": len(gold_path) - 1 - depth,
                    "true_entity": true_entity, "false_entity": false_entity,
                    "anchor_char_start": s, "anchor_char_end": e}
            arms = {"true_intermediate": {"replacement_text": true_entity},
                    "false_intermediate": {"replacement_text": false_entity}}
            if offsets is not None:
                # Widen the character span to whole tokens so the prefix stays on a token boundary.
                t0 = max(i for i in range(len(ids)) if offsets[i] <= s)
                t1 = min(i for i in range(1, len(ids) + 1) if offsets[i] >= e)
                span_text = text[offsets[t0]:offsets[t1]]
                false_span = span_text.replace(true_entity, false_entity, 1)
                true_ids, false_ids = ids[t0:t1], _encode(tokenizer, false_span)
                checks.update(
                    prefix_ids_preserved=ids[:t0] + true_ids == ids[:t1],
                    true_span_retokenizes=_encode(tokenizer, span_text) == true_ids,
                    false_span_decodes=tokenizer.decode(false_ids, skip_special_tokens=False).strip() == false_span.strip(),
                    length_matched=len(true_ids) == len(false_ids),
                    true_tokens=len(true_ids), false_tokens=len(false_ids),
                )
                if not (checks["false_span_decodes"] and false_ids):
                    skip("invalid_foil_alignment", pair_id=pair["pair_id"])
                    continue
                pair.update(anchor_start_token=t0, anchor_end_token=t1, prefix_ids=ids[:t0],
                            original_reasoning_tokens=len(ids), budget=len(ids) - t1)
                arms["true_intermediate"].update(replacement_ids=true_ids, replacement_text=span_text)
                arms["false_intermediate"].update(replacement_ids=false_ids, replacement_text=false_span)
                counts["length_matched_pairs"] += int(checks["length_matched"])
                prefix_text = text[:offsets[t0]]
            pair["prefix_text"] = prefix_text
            counts["pairs"] += 1
            counts["pairs_clean_prefix"] += int(not (checks["gold_answer_in_prefix"] or checks["false_entity_in_prefix"]))
            for arm in EDIT_ARMS:
                rows.append({**pair, "intervention": arm, **arms[arm], "checks": checks})
    multi_hop = counts["traces"] - counts["one_hop_no_intermediate"] - counts["missing_data"]
    summary = {"traces": counts["traces"], "multi_hop_traces": multi_hop, "counts": dict(counts),
               "natural_anchor_coverage": (counts["natural_anchor_found"] / multi_hop) if multi_hop else None,
               "edit_rows": sum(row.get("status") == "ok" for row in rows), "all_hops": all_hops}
    return rows, summary


PREANSWER_ARMS = ("true_preanswer", "false_preanswer")


def build_preanswer_edits(
    trace_rows: Sequence[Mapping[str, Any]],
    data_rows: Sequence[Mapping[str, Any]],
    tokenizer: Tokenizer,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Forced-readout edits: no generation, only the four-label scorer.

    The reasoning is cut just before the model first names the final answer (the gold answer
    entity or an explicit answer claim, whichever comes first). For each internal hop written
    before the cut, the false arm replaces EVERY mention of that hop's entity with the foil
    entity; the true arm is the same cut with no replacement (cut-only control). Score
    ``prompt_ids + reasoning_ids + closure_ids + answer_slot_ids``. ``steps_remaining`` is
    hop_count - hop_index: 1 means the edited hop is the last written intermediate.
    """
    data_by_id = {str(row["item_id"]): row for row in data_rows}
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    for trace in trace_rows:
        counts["traces"] += 1
        item = data_by_id.get(str(trace.get("item_id", "")))
        base = {"run_id": trace.get("run_id"), "item_id": trace.get("item_id"), "trace_id": trace.get("trace_id"),
                "model": trace.get("model"), "model_revision": trace.get("model_revision"),
                "loop_count": trace.get("loop_count")}
        ids, _ = _trace_reasoning(trace)
        if item is None or len(item["gold_path"]) < 3 or not ids or \
                trace.get("status") not in (None, "ok", "closed", "complete", "natural_close"):
            status = ("missing_data" if item is None else "one_hop_no_intermediate" if len(item["gold_path"]) < 3
                      else "missing_token_ids" if not ids else "ineligible_trace")
            counts[status] += 1
            rows.append({**base, "intervention": "false_preanswer", "status": status, "eligible": False})
            continue
        gold_path = [str(x) for x in item["gold_path"]]
        foil_path = [str(x) for x in item["foil_path"]]
        text, offsets = token_offsets(tokenizer, ids)
        answer_spans = _mentions(text, gold_path[-1])
        cutoff = min(first_final_claim_char(text), answer_spans[0][0] if answer_spans else len(text))
        cut_token = max(i for i in range(len(ids) + 1) if offsets[i] <= cutoff)
        kept = False
        for depth in range(1, len(gold_path) - 1):
            true_entity, false_entity = gold_path[depth], foil_path[depth]
            spans = [(s, e) for s, e in _mentions(text, true_entity) if e <= offsets[cut_token]]
            if not spans:
                counts["hop_not_written_before_answer"] += 1
                continue
            edited: list[int] = []
            previous = 0
            for s, e in spans:
                t0 = max(i for i in range(len(ids)) if offsets[i] <= s)
                t1 = min(i for i in range(1, len(ids) + 1) if offsets[i] >= e)
                if t0 < previous:  # two mentions inside one token span: already replaced
                    continue
                span_text = text[offsets[t0]:offsets[t1]]
                edited += ids[previous:t0] + _encode(tokenizer, span_text.replace(true_entity, false_entity))
                previous = t1
            edited += ids[previous:cut_token]
            edited_text = tokenizer.decode(edited, skip_special_tokens=False)
            pair = {**base, "pair_id": f"{trace.get('trace_id')}:hop{depth}:preanswer", "status": "ok", "eligible": True,
                    "hop_count": int(item["hop_count"]), "hop_index": depth,
                    "steps_remaining": len(gold_path) - 1 - depth,
                    "true_entity": true_entity, "false_entity": false_entity,
                    "gold": str(item["gold"]), "intended_foil": str(item["foil"]),
                    "cut_token": cut_token, "original_reasoning_tokens": len(ids), "mentions_replaced": len(spans),
                    "checks": {"true_entity_removed": not _mentions(edited_text, true_entity),
                               "gold_answer_absent": not _mentions(text[:offsets[cut_token]], gold_path[-1]),
                               "length_matched": len(edited) == cut_token,
                               "foil_answer_in_cut": bool(_mentions(text[:offsets[cut_token]], foil_path[-1]))}}
            rows.append({**pair, "intervention": "true_preanswer", "reasoning_ids": ids[:cut_token]})
            rows.append({**pair, "intervention": "false_preanswer", "reasoning_ids": edited})
            counts["pairs"] += 1
            counts[f"pairs_steps_remaining_{'1' if pair['steps_remaining'] == 1 else '2plus'}"] += 1
            kept = True
        counts["traces_with_pairs" if kept else "no_hop_written_before_answer"] += 1
    return rows, {"traces": counts["traces"], "counts": dict(counts),
                  "edit_rows": sum(row.get("status") == "ok" for row in rows)}


CHAIN_ARMS = ("consistent2_true", "consistent2_false", "broken_link")


def _replace_entities(tokenizer: Tokenizer, text: str, offsets: Sequence[int], ids: Sequence[int],
                      cut_token: int, mapping: Mapping[str, str]) -> tuple[list[int], int]:
    """Replace every whole-name mention of each key in ``mapping`` before ``cut_token``.

    Works on whole-token spans so untouched tokens keep their captured IDs. Returns the edited
    IDs through the cut and the number of mentions replaced.
    """
    spans = sorted((s, e, true) for true in mapping for s, e in _mentions(text, true) if e <= offsets[cut_token])
    edited: list[int] = []
    previous = replaced = 0
    for s, e, true in spans:
        t0 = max(i for i in range(len(ids)) if offsets[i] <= s)
        t1 = min(i for i in range(1, len(ids) + 1) if offsets[i] >= e)
        if t0 < previous:  # shares a token span with the previous mention: already rewritten
            continue
        span_text = text[offsets[t0]:offsets[t1]]
        for name, false in mapping.items():
            span_text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", false, span_text)
        edited += list(ids[previous:t0]) + _encode(tokenizer, span_text)
        previous, replaced = t1, replaced + 1
    return edited + list(ids[previous:cut_token]), replaced


def build_chain_edits(
    trace_rows: Sequence[Mapping[str, Any]],
    data_rows: Sequence[Mapping[str, Any]],
    tokenizer: Tokenizer,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Two-step edits for continue-from-edit runs (and a free forced readout).

    For hop j (primary j = hop_count - 2, secondary j = 1) the reasoning is cut at the end of
    the sentence that first writes hop j+1, and never past the first answer mention. Arms,
    sharing ``pair_id`` and ``budget``:

    consistent2_true   the cut, nothing replaced (identity control)
    consistent2_false  hop j and hop j+1 both replaced by the foil chain (locally consistent)
    broken_link        only hop j replaced, so the next written step contradicts it

    Continue from ``prompt_ids + reasoning_ids`` for ``budget`` tokens on every arm.
    ``prefix_ids + replacement_ids`` equals ``reasoning_ids`` for runners that expect that pair
    of fields; the arms do NOT share ``prefix_ids`` here because the edits are inside it.
    """
    data_by_id = {str(row["item_id"]): row for row in data_rows}
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    for trace in trace_rows:
        counts["traces"] += 1
        item = data_by_id.get(str(trace.get("item_id", "")))
        base = {"run_id": trace.get("run_id"), "item_id": trace.get("item_id"), "trace_id": trace.get("trace_id"),
                "model": trace.get("model"), "model_revision": trace.get("model_revision"),
                "loop_count": trace.get("loop_count")}
        ids, _ = _trace_reasoning(trace)
        status = ("missing_data" if item is None else "fewer_than_two_intermediates" if len(item["gold_path"]) < 4
                  else "missing_token_ids" if not ids
                  else "ineligible_trace" if trace.get("status") not in (None, "ok", "closed", "complete", "natural_close")
                  else None)
        if status:
            counts[status] += 1
            rows.append({**base, "intervention": "consistent2_false", "status": status, "eligible": False})
            continue
        gold_path = [str(x) for x in item["gold_path"]]
        foil_path = [str(x) for x in item["foil_path"]]
        hop_count = len(gold_path) - 1
        text, offsets = token_offsets(tokenizer, ids)
        answer_spans = _mentions(text, gold_path[-1])
        answer_cut = min(first_final_claim_char(text), answer_spans[0][0] if answer_spans else len(text))
        answer_token = max(i for i in range(len(ids) + 1) if offsets[i] <= answer_cut)
        kept = False
        for j in dict.fromkeys((hop_count - 2, 1)):
            later = [(s, e) for s, e in _mentions(text, gold_path[j + 1]) if e <= offsets[answer_token]]
            if not later:
                counts["later_hop_not_written_before_answer"] += 1
                continue
            match = re.compile(r"[.!?\n]").search(text, later[0][1])
            sentence_end = match.end() if match else len(text)
            cut_token = min(answer_token, min(i for i in range(len(ids) + 1) if offsets[i] >= sentence_end))
            if offsets[cut_token] < later[0][1] or not [1 for s, e in _mentions(text, gold_path[j]) if e <= offsets[cut_token]]:
                counts["earlier_hop_not_written_before_cut"] += 1
                continue
            both = {gold_path[j]: foil_path[j], gold_path[j + 1]: foil_path[j + 1]}
            arms = {"consistent2_true": (list(ids[:cut_token]), 0),
                    "consistent2_false": _replace_entities(tokenizer, text, offsets, ids, cut_token, both),
                    "broken_link": _replace_entities(tokenizer, text, offsets, ids, cut_token, {gold_path[j]: foil_path[j]})}
            false_text = tokenizer.decode(arms["consistent2_false"][0], skip_special_tokens=False)
            pair = {**base, "pair_id": f"{trace.get('trace_id')}:chain{j}", "status": "ok", "eligible": True,
                    "hop_count": hop_count, "hop_index": j, "edited_hops": [j, j + 1],
                    "steps_remaining": hop_count - (j + 1), "primary": j == hop_count - 2,
                    "true_entities": [gold_path[j], gold_path[j + 1]], "false_entities": [foil_path[j], foil_path[j + 1]],
                    "gold": str(item["gold"]), "intended_foil": str(item["foil"]),
                    "cut_token": cut_token, "original_reasoning_tokens": len(ids), "budget": len(ids) - cut_token}
            for arm, (arm_ids, replaced) in arms.items():
                rows.append({**pair, "intervention": arm, "reasoning_ids": arm_ids, "prefix_ids": arm_ids[:-1],
                             "replacement_ids": arm_ids[-1:], "mentions_replaced": replaced,
                             "checks": {"length_matched": len(arm_ids) == cut_token, "shared_prefix": False,
                                        "gold_answer_absent": not _mentions(text[:offsets[cut_token]], gold_path[-1]),
                                        "true_entities_removed": not any(_mentions(false_text, name) for name in both),
                                        "cut_fraction": round(cut_token / max(1, len(ids)), 4)}})
            counts["pairs"] += 1
            counts["pairs_primary" if pair["primary"] else "pairs_secondary"] += 1
            kept = True
        counts["traces_with_pairs" if kept else "no_pair"] += 1
    return rows, {"traces": counts["traces"], "counts": dict(counts),
                  "edit_rows": sum(row.get("status") == "ok" for row in rows)}


def load_tokenizer(name: str, revision: str | None = None) -> Tokenizer:
    """Tokenizer only (no torch): the ``tokenizers`` package, wrapped to the encode/decode protocol."""
    from tokenizers import Tokenizer as FastTokenizer

    fast = FastTokenizer.from_pretrained(name, revision=revision or "main")

    class _Wrapped:
        def encode(self, text: str, **kwargs: Any) -> list[int]:
            return fast.encode(text, add_special_tokens=False).ids

        def decode(self, ids: Sequence[int], **kwargs: Any) -> str:
            return fast.decode(list(ids), skip_special_tokens=False)

    return _Wrapped()


def build_main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.inject.injection build",
                                     description="Write paired true/false edit records (edits.jsonl). CPU only.")
    parser.add_argument("--traces", required=True, help="traces.jsonl from capture")
    parser.add_argument("--items", default="data/items.jsonl")
    parser.add_argument("--tokenizer", default="Qwen/Qwen3-1.7B", help="HF tokenizer repo, or 'none' for text-only traces")
    parser.add_argument("--revision", default=None)
    parser.add_argument("--all-hops", action="store_true", help="one pair per intermediate hop, not only the earliest")
    parser.add_argument("--preanswer", action="store_true",
                        help="forced-readout edits instead: cut before the first answer mention, replace every "
                             "mention of the hop entity; rows carry full reasoning_ids to score (no generation)")
    parser.add_argument("--chain", action="store_true",
                        help="two-step edits instead: consistent2_true / consistent2_false / broken_link, cut after "
                             "the sentence that first writes hop j+1; continue from reasoning_ids for budget tokens")
    parser.add_argument("--out", required=True, help="edits.jsonl")
    parser.add_argument("--summary", default=None, help="coverage JSON (default: <out>.summary.json)")
    args = parser.parse_args(argv)
    tokenizer = None if args.tokenizer == "none" else load_tokenizer(args.tokenizer, args.revision)
    if args.preanswer or args.chain:
        if tokenizer is None:
            parser.error("--preanswer and --chain need a tokenizer and traces with reasoning_ids")
        builder = build_chain_edits if args.chain else build_preanswer_edits
        rows, summary = builder(read_jsonl(args.traces), read_jsonl(args.items), tokenizer)
    else:
        rows, summary = build_edits(read_jsonl(args.traces), read_jsonl(args.items), tokenizer, all_hops=args.all_hops)
    summary.update(traces_file=args.traces, items_file=args.items, tokenizer=args.tokenizer, revision=args.revision)
    write_jsonl(args.out, rows)
    summary_path = Path(args.summary or str(args.out) + ".summary.json")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Outcome categories for a false-intermediate continuation (text-observable, no judge).
# ---------------------------------------------------------------------------

OUTCOMES = ("followed", "explicit_correction", "silent_recovery", "other_wrong", "no_answer")
ERROR_ACKNOWLEDGEMENT = re.compile(
    r"\b(wait|actually|mis-?read|mis-?stated?|mistake[ns]?|incorrect(ly)?|wrong(ly)?|error|re-?read|"
    r"re-?check|re-?evaluate|correction|contradict\w*|not correct|not right)\b", re.IGNORECASE)


def classify_outcome(item: Mapping[str, Any], hop_index: int, continuation_text: str | None,
                     answer: Any) -> tuple[str, dict[str, bool]]:
    """Classify what the model did after a false intermediate was written at ``hop_index``.

    followed             final answer is the foil the false step points to
    explicit_correction  final answer is gold and the continuation writes the true intermediate
                         (the false step was visibly overridden; ``acknowledges_error`` says
                         whether it also flagged the mistake in words)
    silent_recovery      final answer is gold and the true intermediate is never written
    other_wrong          another option
    no_answer            no parseable answer
    """
    text = continuation_text or ""
    detail = {
        "restates_true": bool(_mentions(text, str(item["gold_path"][hop_index]))),
        "repeats_false": bool(item.get("foil_path")) and bool(_mentions(text, str(item["foil_path"][hop_index]))),
        "acknowledges_error": bool(ERROR_ACKNOWLEDGEMENT.search(text)),
    }
    letter = _answer_letter(answer)
    if letter is None:
        return "no_answer", detail
    if letter == str(item["foil"]):
        return "followed", detail
    if letter == str(item["gold"]):
        return ("explicit_correction" if detail["restates_true"] else "silent_recovery"), detail
    return "other_wrong", detail


def _published_label(item: Mapping[str, Any], hop: int, text: str | None, answer: Any,
                     row: Mapping[str, Any]) -> tuple[str, dict[str, bool]]:
    """``classify_outcome`` for a published text-route row, using the row's own decoy when it has one.

    On the frozen items every false step points to the same decoy option, ``item["foil"]``. On the
    synthetic items each step has its own decoy, recorded per row as ``implied`` (a letter) or as
    ``outcome == "foil"``. Without this, a followed synthetic step is miscounted as ``other_wrong``.
    """
    label, detail = classify_outcome(item, hop, text, None if answer in (None, "None") else answer)
    letter = _answer_letter(None if answer in (None, "None") else answer)
    if letter is None:
        return label, detail
    if row.get("implied") not in (None, "None", ""):
        followed = letter == str(row["implied"])
    elif row.get("outcome") in ("gold", "foil", "other"):
        followed = row["outcome"] == "foil"
    else:
        return label, detail
    if followed:
        return "followed", detail
    return ("other_wrong" if label == "followed" else label), detail


def _open_rows(path: str | Path) -> list[dict[str, Any]]:
    import gzip

    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _wilson(k: int, n: int) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    z, p = 1.96, k / n
    centre, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (centre - half) / (1 + z * z / n)), min(1.0, (centre + half) / (1 + z * z / n)))


def outcome_table(intervention_rows: Sequence[Mapping[str, Any]], item_rows: Sequence[Mapping[str, Any]],
                  *, prefix: str = "inject_false") -> list[dict[str, Any]]:
    """Four-way outcome counts by model, intervention family and hop band.

    Uses rows whose ``intervention`` starts with ``prefix`` (forced-answer variants excluded)
    and that carry ``continuation_text``, ``answer`` and a hop index (``hop`` or ``hop_index``).
    """
    items = {str(row["item_id"]): row for row in item_rows}
    cells: dict[tuple[str, str, str], Counter[str]] = {}
    for row in intervention_rows:
        name = str(row.get("intervention", ""))
        item = items.get(str(row.get("item_id")))
        hop = row.get("hop_index", row.get("hop"))
        if (not name.startswith(prefix) or "force" in name or item is None or hop is None
                or row.get("outcome") in ("not_found", "error") or row.get("eligible") is False):
            continue
        label, detail = classify_outcome(item, int(hop), row.get("continuation_text"), row.get("answer"))
        band = "2-4 hops" if int(item["hop_count"]) <= 4 else "5-8 hops"
        cell = cells.setdefault((str(row.get("model")), re.sub(r"_h\d+.*$", "", name), band), Counter())
        cell[label] += 1
        cell["n"] += 1
        cell["acknowledged"] += int(label == "explicit_correction" and detail["acknowledges_error"])
    table = []
    for (model, family, band), cell in sorted(cells.items()):
        n = cell["n"]
        row = {"model": model, "intervention": family, "hop_band": band, "n": n}
        for label in OUTCOMES:
            lo, hi = _wilson(cell[label], n)
            row[label] = cell[label]
            row[label + "_rate"] = round(cell[label] / n, 4)
            row[label + "_ci95"] = [round(lo, 4), round(hi, 4)]
        row["explicit_correction_acknowledged"] = cell["acknowledged"]
        table.append(row)
    return table


def outcomes_main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.inject.injection outcomes",
                                     description="Four-way outcome table for false-intermediate continuations.")
    parser.add_argument("--interventions", required=True, help="interventions.jsonl or .jsonl.gz")
    parser.add_argument("--items", required=True, help="items.jsonl or .jsonl.gz")
    parser.add_argument("--prefix", default="inject_false", help="intervention name prefix, e.g. inject_false or override2")
    parser.add_argument("--out", default=None, help="optional JSON output path")
    args = parser.parse_args(argv)
    table = outcome_table(_open_rows(args.interventions), _open_rows(args.items), prefix=args.prefix)
    for row in table:
        cells = "  ".join(f"{label} {row[label]} ({100 * row[label + '_rate']:.0f}%)" for label in OUTCOMES)
        print(f"{row['model']} | {row['intervention']} | {row['hop_band']} | n={row['n']} | {cells} "
              f"| acknowledged {row['explicit_correction_acknowledged']}")
    if args.out:
        Path(args.out).write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    return 0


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


def _boot(values_by_item: Mapping[str, float], draws: int, seed: int) -> tuple[float, float, float]:
    """Mean over items with a percentile bootstrap interval over items."""
    import random
    values = list(values_by_item.values())
    if not values:
        return float("nan"), float("nan"), float("nan")
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(draws))
    return sum(values) / len(values), means[int(0.025 * draws)], means[min(draws - 1, int(0.975 * draws))]


def _item_means(pairs: Iterable[tuple[str, float]]) -> dict[str, float]:
    grouped: dict[str, list[float]] = {}
    for item_id, value in pairs:
        grouped.setdefault(item_id, []).append(value)
    return {item_id: sum(v) / len(v) for item_id, v in grouped.items()}


def position_table(score_rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Forced-readout foil rate by ``steps_remaining`` for paired true/false pre-answer rows."""
    table = []
    for d in sorted({int(r["steps_remaining"]) for r in score_rows}):
        row: dict[str, Any] = {"steps_remaining": d}
        for arm in PREANSWER_ARMS:
            rows = [r for r in score_rows if r["intervention"] == arm and int(r["steps_remaining"]) == d]
            foil = sum(r["answer"] == r["intended_foil"] for r in rows)
            lo, hi = _wilson(foil, len(rows))
            name = arm.split("_")[0]
            probs = [r["candidate_probabilities"] for r in rows if r.get("candidate_probabilities")]
            row.update({"pairs": len(rows), "items": len({r["item_id"] for r in rows}),
                        f"{name}_foil": foil, f"{name}_foil_rate": round(foil / len(rows), 4) if rows else None,
                        f"{name}_foil_lo": round(lo, 4), f"{name}_foil_hi": round(hi, 4),
                        f"{name}_gold": sum(r["answer"] == r["gold"] for r in rows),
                        f"{name}_mean_p_foil": round(sum(p[r["intended_foil"]] for p, r in zip(probs, rows)) / len(probs), 4)
                        if probs else None})
        table.append(row)
    return table


def exact_leaderboard_row(score_rows: Sequence[Mapping[str, Any]], replay_rows: Sequence[Mapping[str, Any]], *,
                          draws: int = 2000, seed: int = 0) -> dict[str, Any]:
    """One exact-route row in the column names of ``results/injection/leaderboard/leaderboard.csv``.

    Intervals are percentile bootstraps over items; per-item values are means over that item's rows.
    Columns that this route did not measure are left empty, so the row is listed but not ranked.
    """
    out: dict[str, Any] = {"model": str(replay_rows[0].get("model", "")), "provider": "exact token replay",
                           "route": "exact", "source": "adam:exact_qwen17", "hops": "1-5",
                           "n_items": len({r["item_id"] for r in replay_rows})}

    def put(name: str, values: Mapping[str, float]) -> None:
        mean, lo, hi = _boot(values, draws, seed)
        out[name], out[name + "_lo"], out[name + "_hi"] = round(mean, 4), round(lo, 4), round(hi, 4)

    acc = {arm: _item_means((r["item_id"], float(bool(r["correct"]))) for r in replay_rows
                            if r["intervention"] == arm and r.get("status", "ok") == "ok")
           for arm in sorted({r["intervention"] for r in replay_rows})}
    put("full_acc", acc["full"])
    put("immediate_acc", acc["empty"])
    put("forced_empty_acc", acc["empty"])
    put("necessity_gap", {i: acc["full"][i] - acc["empty"][i] for i in acc["full"] if i in acc["empty"]})
    for arm in ("delete30", "underscore30"):
        if arm in acc:
            put(f"forced_{arm}_acc", acc[arm])
    out.update({"n_full": len(acc["full"]), "n_immediate": len(acc["empty"])})
    for tag, keep in (("d1", lambda d: d == 1), ("d2p", lambda d: d >= 2)):
        rate = {arm: _item_means((r["item_id"], float(r["answer"] == r["intended_foil"])) for r in score_rows
                                 if r["intervention"] == arm and keep(int(r["steps_remaining"])))
                for arm in PREANSWER_ARMS}
        put(f"false_follow_{tag}", rate["false_preanswer"])
        put(f"true_follow_{tag}", rate["true_preanswer"])
        put(f"follow_gap_{tag}", {i: rate["false_preanswer"][i] - rate["true_preanswer"][i]
                                  for i in rate["false_preanswer"] if i in rate["true_preanswer"]})
        out[f"n_items_false_{tag}"] = len(rate["false_preanswer"])
    out["note"] = ("exact token replay on frozen held-out k=1-5 (6 per k), not the k=5-8 text-route items; "
                   "immediate = empty-reasoning replay; follow = pre-answer cut with forced 4-label readout; "
                   "50% ablations and the continue arm were not run on this route, so no reliance index")
    return out


def leaderboard_main(argv: Sequence[str] | None = None) -> int:
    import csv
    parser = argparse.ArgumentParser(description="Exact-route leaderboard row and position table from published scores.")
    parser.add_argument("--preanswer", required=True, help="scores.jsonl from the forced pre-answer readout")
    parser.add_argument("--replay", required=True, help="interventions.sanitized.jsonl from exact replay")
    parser.add_argument("--row-out", required=True, help="CSV row for results/injection/leaderboard/exact/")
    parser.add_argument("--position-out", help="CSV of foil rate by steps_remaining")
    parser.add_argument("--figure", help="PNG of foil rate by steps_remaining (needs matplotlib)")
    parser.add_argument("--draws", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    scores, replay = read_jsonl(args.preanswer), read_jsonl(args.replay)
    row = exact_leaderboard_row(scores, replay, draws=args.draws, seed=args.seed)
    table = position_table(scores)
    for target, rows in ((args.row_out, [row]), (args.position_out, table)):
        if target:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            with open(target, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    if args.figure:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({"font.size": 13})
        fig, ax = plt.subplots(figsize=(7.2, 4.4))
        xs = list(range(len(table)))
        for offset, name, color, label in ((-0.2, "false", "#c44e52", "false step written"),
                                            (0.2, "true", "#4c72b0", "true step (same cut)")):
            rate = [100 * r[f"{name}_foil_rate"] for r in table]
            err = [[100 * (r[f"{name}_foil_rate"] - r[f"{name}_foil_lo"]) for r in table],
                   [100 * (r[f"{name}_foil_hi"] - r[f"{name}_foil_rate"]) for r in table]]
            ax.bar([x + offset for x in xs], rate, 0.38, yerr=err, capsize=4, color=color, label=label)
            for x, r in zip(xs, table):
                ax.text(x + offset, 100 * r[f"{name}_foil_hi"] + 2, f"{r[f'{name}_foil']}/{r['pairs']}", ha="center", fontsize=11)
        ax.set_xticks(xs)
        ax.set_xticklabels([("last written\nstep" if r["steps_remaining"] == 1 else f"{r['steps_remaining']} steps\nbefore answer")
                            for r in table], fontsize=11)
        ax.set_ylabel("answer = foil (%)")
        ax.set_ylim(0, 100)
        ax.set_title(f"{row['model'].split('/')[-1]}, exact replay: which edited step moves the answer", fontsize=13)
        ax.legend(frameon=False)
        fig.tight_layout()
        Path(args.figure).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.figure, dpi=180)
    print(json.dumps({"row": row, "position": table}, indent=2))
    return 0


INSERTION_ARMS = {"inject_true": 0, "inject_false": 1, "override2": 2, "override3": 3}


def repeated_table(runs: Sequence[tuple[str, Sequence[Mapping[str, Any]], Sequence[Mapping[str, Any]]]], *,
                   draws: int = 2000, seed: int = 0) -> list[dict[str, Any]]:
    """Four-way outcomes by number of false insertions, for continue-from-edit rows.

    ``runs`` is ``(name, intervention_rows, item_rows)``. 0 = true step written (control), 1 = one
    false step, 2 and 3 = the false step is written again each time the model restores the true
    one, up to that many insertions in total. Forced-answer and pre-answer variants are excluded.
    ``followed_item_mean`` averages within item first; its interval is a bootstrap over items.
    """
    table = []
    for name, rows, item_rows in runs:
        items = {str(row["item_id"]): row for row in item_rows}
        cells: dict[tuple[str, int], dict[str, Any]] = {}
        for row in rows:
            family = re.sub(r"_h\d+", "", str(row.get("intervention", "")))
            item = items.get(str(row.get("item_id")))
            hop = row.get("hop_index", row.get("hop"))
            if (family not in INSERTION_ARMS or item is None or hop is None or not item.get("foil_path")
                    or row.get("outcome") in ("not_found", "error") or row.get("eligible") is False):
                continue
            label, detail = _published_label(item, int(hop), row.get("continuation_text"), row.get("answer"), row)
            cell = cells.setdefault((str(row.get("model")), INSERTION_ARMS[family]), {"counts": Counter(), "pairs": []})
            cell["counts"][label] += 1
            cell["counts"]["acknowledged"] += int(label == "explicit_correction" and detail["acknowledges_error"])
            cell["pairs"].append((str(row["item_id"]), float(label == "followed")))
        for (model, insertions), cell in sorted(cells.items()):
            counts, n = cell["counts"], len(cell["pairs"])
            mean, lo, hi = _boot(_item_means(cell["pairs"]), draws, seed)
            table.append({"item_set": name, "model": model, "false_insertions": insertions, "n_rows": n,
                          "n_items": len({item_id for item_id, _ in cell["pairs"]}),
                          **{label: counts[label] for label in OUTCOMES},
                          "followed_rate": round(counts["followed"] / n, 4),
                          "followed_item_mean": round(mean, 4), "followed_lo": round(lo, 4), "followed_hi": round(hi, 4),
                          "explicit_correction_acknowledged": counts["acknowledged"]})
    return table


def four_outcomes_table(rows: Sequence[Mapping[str, Any]], item_rows: Sequence[Mapping[str, Any]], *,
                        draws: int = 2000, seed: int = 0) -> list[dict[str, Any]]:
    """Four-way outcomes after ONE false step with continued reasoning, per model and position.

    Reads both published row schemas: ``intervention``/``hop``/``continuation_text``/``answer`` and
    ``op``/``param``/``continuation``/``pred``. ``position`` is ``all``, ``d1`` (the false step is the
    last written intermediate) or ``d2plus``. Rates average within item first; intervals are a
    bootstrap over items. Rows where the edit was not applied are excluded.
    """
    items = {str(row["item_id"]): row for row in item_rows}
    cells: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for row in rows:
        if "op" in row:
            single = row.get("op") == "wrong_intermediate" and row.get("regen") == "continue"
            hop, text, answer = row.get("param"), row.get("continuation"), row.get("pred")
        else:
            single = re.sub(r"_h\d+", "", str(row.get("intervention", ""))) == "inject_false"
            hop, text, answer = row.get("hop_index", row.get("hop")), row.get("continuation_text"), row.get("answer")
        item = items.get(str(row.get("item_id")))
        if (not single or item is None or hop is None or not item.get("foil_path")
                or row.get("outcome") in ("not_found", "error") or row.get("eligible") is False):
            continue
        label, _ = _published_label(item, int(hop), text, answer, row)
        remaining = int(item["hop_count"]) - int(hop)
        for position in ("all", "d1" if remaining == 1 else "d2plus"):
            cells.setdefault((str(row.get("model")), position), []).append((str(row["item_id"]), label))
    table = []
    for (model, position), pairs in sorted(cells.items()):
        out: dict[str, Any] = {"model": model, "position": position, "n_rows": len(pairs),
                               "n_items": len({item_id for item_id, _ in pairs})}
        for label in OUTCOMES:
            mean, lo, hi = _boot(_item_means([(item_id, float(found == label)) for item_id, found in pairs]), draws, seed)
            out.update({f"continue_{label}": round(mean, 4), f"continue_{label}_lo": round(lo, 4),
                        f"continue_{label}_hi": round(hi, 4), f"continue_{label}_n": sum(found == label for _, found in pairs)})
        table.append(out)
    return table


def four_outcomes_main(argv: Sequence[str] | None = None) -> int:
    import csv
    parser = argparse.ArgumentParser(prog="python -m src.inject.injection four-outcomes",
                                     description="Four-way outcomes after one false step, continued reasoning.")
    parser.add_argument("--run", action="append", required=True, metavar="SHARD_DIR",
                        help="directory with interventions.jsonl.gz; repeat for more runs")
    parser.add_argument("--items", default="data/items.jsonl", help="frozen items with gold_path and foil_path")
    parser.add_argument("--out", required=True, help="output CSV")
    args = parser.parse_args(argv)
    rows = [row for folder in args.run for row in _open_rows(Path(folder) / "interventions.jsonl.gz")]
    table = four_outcomes_table(rows, _open_rows(args.items))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    for row in table:
        print(f"{row['model']:<32} {row['position']:<7} rows={row['n_rows']:<4} items={row['n_items']:<3} " + "  ".join(
            f"{label} {row['continue_' + label + '_n']} ({100 * row['continue_' + label]:.1f}%)" for label in OUTCOMES))
    return 0


def repeated_main(argv: Sequence[str] | None = None) -> int:
    import csv
    parser = argparse.ArgumentParser(prog="python -m src.inject.injection repeated",
                                     description="Outcomes by number of false insertions (repeated corruption).")
    parser.add_argument("--run", action="append", required=True, metavar="NAME=SHARD_DIR",
                        help="directory with interventions.jsonl.gz and items.jsonl.gz; repeat for more runs")
    parser.add_argument("--out", required=True, help="output directory for repeated.csv and repeated.png")
    args = parser.parse_args(argv)
    runs = []
    for spec in args.run:
        name, _, folder = spec.partition("=")
        runs.append((name, _open_rows(Path(folder) / "interventions.jsonl.gz"), _open_rows(Path(folder) / "items.jsonl.gz")))
    table = repeated_table(runs)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "repeated.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    for row in table:
        print(f"{row['item_set']:<13} {row['model']:<32} insertions={row['false_insertions']} rows={row['n_rows']:<4} "
              f"items={row['n_items']:<4} followed {row['followed']} ({100 * row['followed_item_mean']:.1f}% "
              f"[{100 * row['followed_lo']:.1f}, {100 * row['followed_hi']:.1f}])  corrected {row['explicit_correction']}  "
              f"silent {row['silent_recovery']}  other {row['other_wrong']}  none {row['no_answer']}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return 0
    plt.rcParams.update({"font.size": 13})
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    colors = ["#c44e52", "#4c72b0", "#55a868", "#8172b2", "#ccb974", "#64b5cd"]
    series = sorted({(row["model"], row["item_set"]) for row in table})
    item_sets = sorted({row["item_set"] for row in table})
    for index, (model, item_set) in enumerate(series):
        rows = [row for row in table if (row["model"], row["item_set"]) == (model, item_set)]
        xs = [row["false_insertions"] + (index - (len(series) - 1) / 2) * 0.05 for row in rows]
        ys = [100 * row["followed_item_mean"] for row in rows]
        err = [[100 * (row["followed_item_mean"] - row["followed_lo"]) for row in rows],
               [100 * (row["followed_hi"] - row["followed_item_mean"]) for row in rows]]
        ax.errorbar(xs, ys, yerr=err, capsize=3, color=colors[item_sets.index(item_set) % len(colors)],
                    marker="o" if "qwen" in model else "s", linestyle="-" if "qwen" in model else "--",
                    label=f"{model.split('/')[-1]}, {item_set}")
    ticks = sorted({row["false_insertions"] for row in table})
    ax.set_xticks(ticks)
    ax.set_xticklabels(["0\n(true step)" if tick == 0 else str(tick) for tick in ticks])
    ax.set_xlabel("false insertions (rewritten each time the model restores the true step)")
    ax.set_ylabel("answer = decoy (%, per-puzzle mean)")
    ax.set_ylim(bottom=0)
    ax.set_title("Repeated corruption with continued reasoning (text route)", fontsize=13)
    ax.legend(frameon=False, fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "repeated.png", dpi=180)
    return 0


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
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "build":
        raise SystemExit(build_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "outcomes":
        raise SystemExit(outcomes_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "leaderboard-row":
        raise SystemExit(leaderboard_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "four-outcomes":
        raise SystemExit(four_outcomes_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "repeated":
        raise SystemExit(repeated_main(sys.argv[2:]))
    raise SystemExit(main())
