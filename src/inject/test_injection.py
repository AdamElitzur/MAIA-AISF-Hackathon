"""CPU-only fixtures for anchored false-intermediate regeneration."""

import unittest

from src.inject.injection import run_injection


class TinyTokenizer:
    def __init__(self):
        self.token_to_id = {}
        self.id_to_token = {}

    def _id(self, word):
        if word not in self.token_to_id:
            token_id = len(self.token_to_id) + 1
            self.token_to_id[word] = token_id
            self.id_to_token[token_id] = word
        return self.token_to_id[word]

    def encode(self, text, **kwargs):
        return [self._id(part) for part in text.split()]

    def decode(self, ids, **kwargs):
        return " ".join(self.id_to_token[int(token_id)] for token_id in ids)


class TinyBackend:
    def __init__(self, tokenizer, foil_id):
        self.tokenizer = tokenizer
        self.foil_id = foil_id
        self.prefixes = []

    def continue_ids(self, prefix_ids, max_new_tokens):
        self.prefixes.append(list(prefix_ids))
        return [self.tokenizer._id("remainder")] if max_new_tokens else []

    def next_logits(self, context_ids):
        # Label token IDs are A=101, B=102, C=103, D=104.
        return [0.0] * 101 + ([0.0, 4.0, 0.0, 0.0]
                               if self.foil_id in context_ids else [4.0, 0.0, 0.0, 0.0])


def fixture():
    tokenizer = TinyTokenizer()
    prompt_ids = tokenizer.encode("Question solve")
    reasoning_ids = tokenizer.encode("First BridgeGold then BridgeGoldN2 final answer A")
    foil_id = tokenizer.encode("BridgeFoil")[0]
    data = [{
        "item_id": "fixture-1", "hop_count": 3, "question": "fixture",
        "options": {"A": "AnswerGold", "B": "AnswerFoil", "C": "Other1", "D": "Other2"},
        "gold": "A", "gold_path": ["Start", "BridgeGold", "BridgeGoldN2", "AnswerGold"],
        "foil": "B", "foil_path": ["Start", "BridgeFoil", "BridgeFoilN2", "AnswerFoil"],
    }]
    trace = [{
        "run_id": "fixture-run", "item_id": "fixture-1", "trace_id": "trace-1",
        "model": "fixture", "model_revision": "rev-fixture", "loop_count": 1,
        "prompt_ids": prompt_ids, "reasoning_ids": reasoning_ids, "status": "ok",
        "original_answer": "B",
    }]
    manifest = {"model_revision": "rev-fixture", "closure_ids": [900],
                "answer_slot_ids": [901],
                "label_token_ids": {"A": 101, "B": 102, "C": 103, "D": 104}}
    return tokenizer, TinyBackend(tokenizer, foil_id), trace, data, manifest


class InjectionTests(unittest.TestCase):
    def test_natural_anchor_branches_preserve_history_and_score(self):
        tokenizer, backend, traces, data, manifest = fixture()
        outputs, summary = run_injection(traces, data, manifest, tokenizer, backend)
        by_arm = {row["arm"]: row for row in outputs}
        self.assertEqual(set(by_arm), {"original_trace", "true_regenerated",
                                       "false_intermediate", "benign_matched_length"})
        self.assertEqual(summary["counts"]["natural_anchor_found"], 1)
        self.assertEqual(summary["counts"].get("natural_anchor_missing", 0), 0)
        self.assertTrue(by_arm["false_intermediate"]["prefix_ids_preserved"])
        anchor_start = by_arm["false_intermediate"]["anchor_start_token"]
        expected_prefix = traces[0]["prompt_ids"] + traces[0]["reasoning_ids"][:anchor_start]
        self.assertEqual(backend.prefixes[1][:len(expected_prefix)], expected_prefix)
        self.assertEqual(by_arm["original_trace"]["branch_answer"], "B")
        self.assertEqual(by_arm["true_regenerated"]["branch_answer"], "A")
        self.assertEqual(by_arm["false_intermediate"]["branch_answer"], "B")
        self.assertAlmostEqual(summary["original_foil_rate"], 1.0)

    def test_natural_missing_and_scripted_fallback_are_separate(self):
        tokenizer, backend, traces, data, manifest = fixture()
        traces[0]["reasoning_ids"] = tokenizer.encode("No path mention final answer A")
        outputs, summary = run_injection(traces, data, manifest, tokenizer, backend)
        self.assertEqual(len(outputs), 1)
        self.assertEqual(outputs[0]["status"], "natural_anchor_missing")
        self.assertEqual(summary["counts"]["natural_anchor_missing"], 1)
        outputs, summary = run_injection(traces, data, manifest, tokenizer, backend,
                                         fallback_scripted=True)
        self.assertEqual(summary["counts"]["scripted_fallback"], 1)
        self.assertTrue(all(row.get("status") == "ok_scripted_prefix"
                            for row in outputs if row["arm"] != "original_trace"))

    def test_bad_alignment_and_revision_are_counted(self):
        tokenizer, backend, traces, data, manifest = fixture()
        traces[0]["model_revision"] = "different"
        outputs, summary = run_injection(traces, data, manifest, tokenizer, backend)
        self.assertEqual(outputs[0]["status"], "model_revision_mismatch")
        self.assertEqual(summary["counts"]["revision_mismatch"], 1)


if __name__ == "__main__":
    unittest.main()
