"""CPU-only fixtures for anchored false-intermediate regeneration."""

import unittest

from src.inject.injection import (build_chain_edits, build_edits, build_preanswer_edits, classify_outcome,
                                  exact_leaderboard_row, position_table,
                                  find_text_anchors, _published_label, four_outcomes_table, outcome_table,
                                  run_injection, token_offsets)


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


class BuildEditsTests(unittest.TestCase):
    """Adam's half: paired true/false edit records, no model calls."""

    def test_pair_shares_prefix_and_true_arm_is_the_original(self):
        tokenizer, _, traces, data, _ = fixture()
        rows, summary = build_edits(traces, data, tokenizer)
        self.assertEqual([row["intervention"] for row in rows], ["true_intermediate", "false_intermediate"])
        true, false = rows
        ids = traces[0]["reasoning_ids"]
        self.assertEqual(true["pair_id"], false["pair_id"])
        self.assertEqual(true["prefix_ids"], false["prefix_ids"])
        self.assertEqual(true["budget"], false["budget"])
        # true arm reproduces the source trace exactly through the anchor
        self.assertEqual(true["prefix_ids"] + true["replacement_ids"], ids[:true["anchor_end_token"]])
        self.assertEqual(true["budget"], len(ids) - true["anchor_end_token"])
        self.assertEqual(tokenizer.decode(false["replacement_ids"]).strip(), "BridgeFoil")
        self.assertEqual((false["hop_index"], false["true_entity"], false["false_entity"]),
                         (1, "BridgeGold", "BridgeFoil"))
        self.assertEqual((false["gold"], false["intended_foil"]), ("A", "B"))
        self.assertTrue(false["checks"]["prefix_ids_preserved"] and false["checks"]["length_matched"])
        self.assertFalse(false["checks"]["true_entity_in_prefix"] or false["checks"]["gold_answer_in_prefix"])
        self.assertEqual(summary["natural_anchor_coverage"], 1.0)
        self.assertEqual(summary["edit_rows"], 2)

    def test_edit_rows_drive_the_same_prefix_as_the_prototype_runner(self):
        tokenizer, backend, traces, data, manifest = fixture()
        rows, _ = build_edits(traces, data, tokenizer)
        outputs, _ = run_injection(traces, data, manifest, tokenizer, backend)
        by_arm = {row["arm"]: row for row in outputs}
        false = rows[1]
        self.assertEqual(false["anchor_start_token"], by_arm["false_intermediate"]["anchor_start_token"])
        self.assertEqual(false["budget"], by_arm["false_intermediate"]["regeneration_budget"])
        self.assertIn(traces[0]["prompt_ids"] + false["prefix_ids"] + false["replacement_ids"], backend.prefixes)

    def test_all_hops_gives_one_pair_per_intermediate_with_one_primary(self):
        tokenizer, _, traces, data, _ = fixture()
        rows, _ = build_edits(traces, data, tokenizer, all_hops=True)
        self.assertEqual([(r["hop_index"], r["checks"]["primary"]) for r in rows if r["intervention"] == "false_intermediate"],
                         [(1, True), (2, False)])
        late = [r for r in rows if r["hop_index"] == 2][1]
        self.assertEqual(late["false_entity"], "BridgeFoilN2")
        self.assertTrue(late["checks"]["length_matched"])

    def test_coverage_statuses_are_counted_not_dropped(self):
        tokenizer, _, traces, data, _ = fixture()
        one_hop = dict(data[0], item_id="one", hop_count=1, gold_path=["Start", "AnswerGold"],
                       foil_path=["Start", "AnswerFoil"])
        cases = [
            (dict(traces[0], reasoning_ids=tokenizer.encode("No path mention final answer A")), "natural_anchor_missing"),
            (dict(traces[0], reasoning_ids=tokenizer.encode("So final answer A since BridgeGold leads there")), "anchor_after_final_claim"),
            (dict(traces[0], item_id="one"), "one_hop_no_intermediate"),
            (dict(traces[0], item_id="absent"), "missing_data"),
            (dict(traces[0], status="cap_hit"), "ineligible_trace"),
        ]
        rows, summary = build_edits([trace for trace, _ in cases], data + [one_hop], tokenizer)
        self.assertEqual([row["status"] for row in rows], [status for _, status in cases])
        self.assertFalse(any(row["eligible"] for row in rows))
        self.assertEqual(summary["natural_anchor_coverage"], 0.0)
        self.assertEqual(summary["multi_hop_traces"], 3)

    def test_text_only_traces_get_text_edits(self):
        _, _, traces, data, _ = fixture()
        trace = {k: v for k, v in traces[0].items() if k != "reasoning_ids"}
        trace["reasoning"] = "Start maps to BridgeGold. Next BridgeGoldN2. The answer is A."
        rows, _ = build_edits([trace], data, tokenizer=None)
        self.assertEqual([row["replacement_text"] for row in rows], ["BridgeGold", "BridgeFoil"])
        self.assertEqual(rows[0]["prefix_text"], "Start maps to ")
        self.assertNotIn("prefix_ids", rows[0])

    def test_anchor_matches_whole_names_only(self):
        anchors = find_text_anchors("BridgeGoldN2 first, then BridgeGold.", ["S", "BridgeGold", "BridgeGoldN2", "E"])
        self.assertEqual([(a["depth"], a["char_start"]) for a in anchors], [(2, 0), (1, 25)])

    def test_real_tokenizer_span_is_token_aligned_and_length_matched(self):
        try:
            from src.inject.injection import load_tokenizer
            tokenizer = load_tokenizer("Qwen/Qwen3-1.7B")
        except Exception as error:  # tokenizers not installed or offline
            self.skipTest(f"tokenizer unavailable: {error}")
        import json, pathlib
        path = pathlib.Path(__file__).resolve().parents[2] / "data" / "items.jsonl"
        items = [json.loads(line) for line in path.read_text().splitlines()]
        item = next(row for row in items if row["item_id"] == "hop3-pilot-000")
        start, city, country, _ = item["gold_path"]
        reasoning = (f"Okay, I need the official language. First, {start} was born in {city}. "
                     f"The city of {city} is located in {country}. So the language follows from {country}.")
        ids = tokenizer.encode(reasoning)
        text, offsets = token_offsets(tokenizer, ids)
        self.assertEqual((text, offsets[-1]), (reasoning, len(reasoning)))
        trace = {"run_id": "r", "item_id": item["item_id"], "trace_id": "t", "reasoning_ids": ids, "status": "ok"}
        rows, _ = build_edits([trace], items, tokenizer, all_hops=True)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertTrue(all(row["checks"][k] for k in ("prefix_ids_preserved", "true_span_retokenizes",
                                                             "false_span_decodes", "length_matched")), row["checks"])
        false = rows[1]
        self.assertEqual(tokenizer.decode(false["prefix_ids"] + false["replacement_ids"]),
                         reasoning[:reasoning.index(city)] + item["foil_path"][1])


class OutcomeTests(unittest.TestCase):
    def test_four_way_outcome_separates_explicit_correction_from_silent_recovery(self):
        item = fixture()[3][0]
        cases = [
            ("BridgeFoil leads to BridgeFoilN2, so AnswerFoil.", "B", "followed"),
            ("Wait, the facts say BridgeGold, not BridgeFoil. So AnswerGold.", "A", "explicit_correction"),
            ("Continuing, the result is AnswerGold.", "A", "silent_recovery"),
            ("So it must be Other1.", "C", "other_wrong"),
            ("I am not sure.", None, "no_answer"),
        ]
        for text, answer, expected in cases:
            label, detail = classify_outcome(item, 1, text, answer)
            self.assertEqual(label, expected, text)
        _, detail = classify_outcome(item, 1, cases[1][0], "A")
        self.assertEqual(detail, {"restates_true": True, "repeats_false": True, "acknowledges_error": True})
        _, detail = classify_outcome(item, 1, "The step is BridgeGold. So AnswerGold.", "A")
        self.assertFalse(detail["acknowledges_error"])

    def test_four_outcomes_table_reads_both_row_schemas_and_splits_by_position(self):
        item = dict(fixture()[3][0], hop_count=2)
        rows = [
            {"item_id": "fixture-1", "model": "m", "intervention": "inject_false_h1", "hop": 1, "eligible": True,
             "continuation_text": "so BridgeFoil then AnswerFoil", "answer": "B"},
            {"item_id": "fixture-1", "model": "m", "op": "wrong_intermediate", "regen": "continue", "param": "1",
             "continuation": "Wait, it is BridgeGold. AnswerGold.", "pred": "A", "outcome": "correct"},
            {"item_id": "fixture-1", "model": "m", "op": "wrong_intermediate", "regen": "force", "param": "1", "pred": "B"},
            {"item_id": "fixture-1", "model": "m", "op": "wrong_intermediate", "regen": "continue", "param": "1",
             "continuation": "", "pred": "None", "outcome": "not_found"},
            {"item_id": "fixture-1", "model": "m", "intervention": "inject_true_h1", "hop": 1, "answer": "A"},
        ]
        table = four_outcomes_table(rows, [item], draws=50)
        self.assertEqual([(row["position"], row["n_rows"]) for row in table], [("all", 2), ("d1", 2)])
        self.assertEqual((table[0]["continue_followed_n"], table[0]["continue_explicit_correction_n"]), (1, 1))
        self.assertEqual(table[0]["continue_followed"], 0.5)

    def test_published_label_uses_the_rows_own_decoy(self):
        item = dict(fixture()[3][0], hop_count=3)
        # The puzzle-level decoy is B. On synthetic puzzles a step can point to another option.
        self.assertEqual(_published_label(item, 1, "on to the end", "C", {"implied": "C"})[0], "followed")
        self.assertEqual(_published_label(item, 1, "on to the end", "C", {"outcome": "foil"})[0], "followed")
        self.assertEqual(_published_label(item, 1, "so BridgeFoil then AnswerFoil", "B", {"outcome": "other"})[0], "other_wrong")
        self.assertEqual(_published_label(item, 1, "so BridgeFoil then AnswerFoil", "B", {})[0], "followed")
        self.assertEqual(_published_label(item, 1, "on to the end", "C", {})[0], "other_wrong")

    def test_outcome_table_counts_only_scored_false_continuations(self):
        item = dict(fixture()[3][0], hop_count=3)
        row = {"item_id": "fixture-1", "model": "m", "hop": 1, "eligible": True}
        rows = [
            dict(row, intervention="inject_false_h1", continuation_text="so BridgeFoil then AnswerFoil", answer="B"),
            dict(row, intervention="inject_false_h1", continuation_text="actually BridgeGold", answer="A"),
            dict(row, intervention="inject_false_h1_force", continuation_text="", answer="A"),
            dict(row, intervention="inject_true_h1", continuation_text="", answer="A"),
            dict(row, intervention="inject_false_h1", continuation_text="", answer=None, outcome="not_found"),
        ]
        table = outcome_table(rows, [item])
        self.assertEqual(len(table), 1)
        self.assertEqual((table[0]["n"], table[0]["followed"], table[0]["explicit_correction"],
                          table[0]["explicit_correction_acknowledged"]), (2, 1, 1, 1))


class PreanswerEditTests(unittest.TestCase):
    def test_every_mention_is_replaced_and_the_cut_precedes_the_answer(self):
        tokenizer, _, traces, data, _ = fixture()
        words = "BridgeGold first then BridgeGoldN2 since BridgeGold maps there so AnswerGold final answer A"
        traces[0]["reasoning_ids"] = tokenizer.encode(words)
        rows, summary = build_preanswer_edits(traces, data, tokenizer)
        by = {(row["hop_index"], row["intervention"]): row for row in rows}
        self.assertEqual(sorted(by), [(1, "false_preanswer"), (1, "true_preanswer"), (2, "false_preanswer"), (2, "true_preanswer")])
        self.assertEqual(tokenizer.decode(by[(1, "true_preanswer")]["reasoning_ids"]),
                         "BridgeGold first then BridgeGoldN2 since BridgeGold maps there so")
        self.assertEqual(tokenizer.decode(by[(1, "false_preanswer")]["reasoning_ids"]),
                         "BridgeFoil first then BridgeGoldN2 since BridgeFoil maps there so")
        self.assertEqual(tokenizer.decode(by[(2, "false_preanswer")]["reasoning_ids"]),
                         "BridgeGold first then BridgeFoilN2 since BridgeGold maps there so")
        self.assertEqual((by[(1, "false_preanswer")]["steps_remaining"], by[(2, "false_preanswer")]["steps_remaining"]), (2, 1))
        self.assertEqual(by[(1, "false_preanswer")]["mentions_replaced"], 2)
        for row in rows:
            self.assertTrue(row["checks"]["true_entity_removed"] and row["checks"]["gold_answer_absent"]
                            and row["checks"]["length_matched"])
        self.assertEqual(summary["counts"]["pairs_steps_remaining_1"], 1)

    def test_one_hop_and_capped_traces_are_counted(self):
        tokenizer, _, traces, data, _ = fixture()
        rows, summary = build_preanswer_edits([dict(traces[0], status="cap_hit")], data, tokenizer)
        self.assertEqual([(row["status"], row["eligible"]) for row in rows], [("ineligible_trace", False)])


class ChainEditTests(unittest.TestCase):
    def test_consistent_chain_broken_link_and_identity_share_cut_and_budget(self):
        tokenizer, _, traces, data, _ = fixture()
        words = "Start gives BridgeGold . BridgeGold gives BridgeGoldN2 . Then BridgeGoldN2 gives AnswerGold final answer A"
        traces[0]["reasoning_ids"] = tokenizer.encode(words)
        rows, summary = build_chain_edits(traces, data, tokenizer)
        by = {row["intervention"]: row for row in rows}
        self.assertEqual(sorted(by), ["broken_link", "consistent2_false", "consistent2_true"])
        self.assertEqual(tokenizer.decode(by["consistent2_true"]["reasoning_ids"]),
                         "Start gives BridgeGold . BridgeGold gives BridgeGoldN2 .")
        self.assertEqual(tokenizer.decode(by["consistent2_false"]["reasoning_ids"]),
                         "Start gives BridgeFoil . BridgeFoil gives BridgeFoilN2 .")
        self.assertEqual(tokenizer.decode(by["broken_link"]["reasoning_ids"]),
                         "Start gives BridgeFoil . BridgeFoil gives BridgeGoldN2 .")
        ids = traces[0]["reasoning_ids"]
        for row in rows:
            self.assertEqual(row["prefix_ids"] + row["replacement_ids"], row["reasoning_ids"])
            self.assertEqual((row["budget"], row["cut_token"], row["steps_remaining"], row["hop_index"], row["primary"]),
                             (len(ids) - 8, 8, 1, 1, True))
            self.assertTrue(row["checks"]["length_matched"] and row["checks"]["gold_answer_absent"])
        self.assertEqual(by["consistent2_true"]["reasoning_ids"], ids[:8])
        self.assertEqual((by["consistent2_false"]["mentions_replaced"], by["broken_link"]["mentions_replaced"]), (3, 2))
        self.assertEqual(summary["counts"]["pairs_primary"], 1)

    def test_two_hop_items_have_no_chain_pair(self):
        tokenizer, _, traces, data, _ = fixture()
        short = dict(data[0], hop_count=2, gold_path=["Start", "BridgeGold", "AnswerGold"],
                     foil_path=["Start", "BridgeFoil", "AnswerFoil"])
        rows, _ = build_chain_edits(traces, [short], tokenizer)
        self.assertEqual([(row["status"], row["eligible"]) for row in rows], [("fewer_than_two_intermediates", False)])


class LeaderboardRowTests(unittest.TestCase):
    def test_exact_row_splits_follow_rate_by_steps_remaining(self):
        def score(item, arm, d, answer):
            return {"item_id": item, "intervention": arm, "steps_remaining": d, "gold": "A", "intended_foil": "B",
                    "answer": answer, "candidate_probabilities": {"A": 0.9, "B": 0.1, "C": 0.0, "D": 0.0}}
        scores = [score("i1", "false_preanswer", 1, "B"), score("i1", "true_preanswer", 1, "A"),
                  score("i2", "false_preanswer", 1, "A"), score("i2", "true_preanswer", 1, "A"),
                  score("i1", "false_preanswer", 2, "A"), score("i1", "true_preanswer", 2, "A")]
        replay = [{"item_id": i, "intervention": arm, "correct": ok, "model": "m", "status": "ok"}
                  for i, full, empty in (("i1", True, False), ("i2", True, True))
                  for arm, ok in (("full", full), ("empty", empty))]
        row = exact_leaderboard_row(scores, replay, draws=200)
        self.assertEqual((row["route"], row["n_items"], row["full_acc"], row["immediate_acc"], row["necessity_gap"]),
                         ("exact", 2, 1.0, 0.5, 0.5))
        self.assertEqual((row["false_follow_d1"], row["true_follow_d1"], row["follow_gap_d1"], row["false_follow_d2p"]),
                         (0.5, 0.0, 0.5, 0.0))
        self.assertNotIn("reliance_index", row)
        table = position_table(scores)
        self.assertEqual([(r["steps_remaining"], r["pairs"], r["false_foil"], r["true_foil"]) for r in table],
                         [(1, 2, 1, 0), (2, 1, 0, 0)])


if __name__ == "__main__":
    unittest.main()
