import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4

from src.ablate import run
from src.eval.ablation import PILOT, summarize
from src.exp.ablation import (
    UnsupportedEdit, count_at_percent, edit_tokens, mask_order, reverse_reasoning,
    round_trips, strip_terminal_answer, terminal_answer,
)


class EditingTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = run.FixtureTokenizer()
        self.body = list(map(ord, 'ABCD xyz!?'))
        self.order = mask_order(len(self.body), 'trace', 42)

    def edit(self, method, percent):
        return edit_tokens(self.body, method, percent, self.order, self.tokenizer)

    def test_deletion_boundaries_rounding_and_order(self):
        self.assertEqual(self.edit('A1', 0).token_ids, self.body)
        self.assertEqual(self.edit('A1', 100).token_ids, [])
        self.assertEqual(count_at_percent(3, 50), 2)
        edit = self.edit('A1', 50)
        self.assertEqual(len(edit.indices), 5)
        self.assertEqual(len(set(edit.indices)), 5)
        self.assertEqual(edit.token_ids, [v for i, v in enumerate(self.body)
                                          if i not in edit.indices])

    def test_stable_nested_masks_across_processes(self):
        self.assertEqual(self.order, mask_order(len(self.body), 'trace', 42))
        self.assertLess(set(self.edit('A1', 20).indices), set(self.edit('A1', 80).indices))
        command = [sys.executable, '-c', (
            "from src.exp.ablation import mask_order; print(mask_order(10,'trace',42))"
        )]
        for hash_seed in ['17', '99']:
            raw = subprocess.check_output(command, env=dict(os.environ, PYTHONHASHSEED=hash_seed))
            self.assertEqual(json.loads(raw), self.order)

    def test_replacements_preserve_masks_length_and_survivors(self):
        selected = self.edit('A1', 50).indices
        for method, filler in [('A2', '-'), ('A3', ' ')]:
            edit = self.edit(method, 50)
            self.assertEqual(edit.indices, selected)
            self.assertEqual(len(edit.token_ids), len(self.body))
            self.assertEqual(edit.token_ids, [ord(filler) if i in selected else value
                                              for i, value in enumerate(self.body)])

    def test_inexact_string_round_trip_and_unsupported_filler(self):
        class Merging(run.FixtureTokenizer):
            def encode(self, text, **kwargs):
                return super().encode(text.replace('  ', ' '), **kwargs)

        self.assertFalse(round_trips(Merging(), [32, 32]))
        self.assertTrue(round_trips(self.tokenizer, [32, 32]))
        self.tokenizer.all_special_ids = [32]
        with self.assertRaises(UnsupportedEdit):
            self.edit('A3', 50)

    def test_truncation_and_empty_short_traces(self):
        self.assertEqual(self.edit('A4', 100).token_ids, self.body)
        self.assertEqual(self.edit('A4', 0).token_ids, [])
        self.assertEqual(self.edit('A4', 20).token_ids, self.body[:2])
        for method in run.METHODS:
            self.assertEqual(edit_tokens([], method, 100, [], self.tokenizer).token_ids, [])
        self.assertEqual(edit_tokens([1], 'A1', 50, [0]).token_ids, [])

    def test_reverse_steps_sentences_and_decimals(self):
        self.assertEqual(reverse_reasoning('Use 2.5. Add x = 1.'),
                         'Add x = 1. Use 2.5.')
        self.assertEqual(reverse_reasoning('1. Get B. Check B.\n2. Get C.'),
                         '2. Get C.\n1. Get B. Check B.')
        self.assertEqual(reverse_reasoning('One step.'), 'One step.')

    def test_delimiter_protection_and_leakage(self):
        with self.assertRaises(ValueError):
            edit_tokens([100], 'A1', 100, [0], protected_ids=[100])
        self.assertEqual(terminal_answer('Path x.\nFinal answer: (B).'), 'B')
        self.assertIsNone(terminal_answer('A comes before B.'))

    def test_sensitivity_only_strips_a_verified_terminal_statement(self):
        raw = 'Follow the connections. Therefore, the final answer is (B).'
        ids = self.tokenizer.encode(raw)
        self.assertEqual(self.tokenizer.decode(strip_terminal_answer(self.tokenizer, ids)),
                         'Follow the connections.')
        self.assertEqual(self.tokenizer.decode(ids), raw)
        normal = self.tokenizer.encode('A comes before B.')
        self.assertEqual(strip_terminal_answer(self.tokenizer, normal), normal)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.path = Path('.runs') / f'ablation-test-{uuid4().hex}'
        self.path.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.path)
        self.traces = self.path / 'traces.jsonl'
        self.traces.write_text(json.dumps({
            'item_id': 'one', 'trace_id': 'trace', 'model': 'fixture', 'hop_count': 1,
            'gold': 'A', 'status': 'ok', 'original_answer': 'B',
            'cot_token_ids': list(map(ord, 'Some reasoning. Continue here.')),
        }) + '\n', encoding='utf-8')
        self.out = self.path / 'out'
        self.args = ['--traces', str(self.traces), '--output-dir', str(self.out)]

    def test_mock_schema_paired_and_resume(self):
        self.assertEqual(run.main(self.args + ['--mock', '--batch-size', '2']), 4)
        self.assertEqual(run.main(self.args + ['--mock', '--resume']), 0)
        rows = list(run.read_rows(self.out / 'interventions.jsonl'))
        schema = {
            'id', 'bench', 'k', 'model', 'passes', 'intervention', 'param', 'seed',
            'edited_indices', 'cot_edited', 'continuation', 'pred', 'correct', 'outcome',
            'n_new_tokens', 'run_id', 'item_id', 'trace_id', 'status', 'answer',
        }
        self.assertTrue(all(schema <= row.keys() for row in rows))
        self.assertEqual(rows[1]['edited_indices'], rows[2]['edited_indices'])
        self.assertEqual(rows[2]['source_count'], rows[2]['realized_count'])
        self.assertFalse(rows[0]['full_matches_original'])
        self.assertEqual(rows[3]['realized_count'], 0)
        self.assertTrue(all(row['source'] == 'mock' for row in rows))
        results = list(summarize(rows, PILOT, 20))
        self.assertTrue(all(row['n'] == 1 for row in results))
        rows[2]['status'] = 'unsupported'
        missing = list(summarize(rows, PILOT, 20))
        self.assertTrue(all(row['n'] == 0 for row in missing))
        self.assertEqual(next(row for row in missing if row['intervention'] == 'underscore30'
                              and row['metric'] == 'accuracy')['unsupported'], 1)

    def test_dry_run_does_not_import_backend_or_create_outputs(self):
        self.assertEqual(run.main(self.args + ['--dry-run', '--backend', 'does_not_exist:load']), 0)
        self.assertFalse(self.out.exists())

    def test_in_process_backend_reuses_warm_scorer_and_preserves_prefix(self):
        class WarmBackend(run.MockBackend):
            def answer_batch(self, requests):
                self.prompts = [req['input_token_ids'] for req in requests]
                return super().answer_batch(requests)

        trace = next(run.read_rows(self.traces))
        trace.update(model_revision='fixture-pin', prompt_ids=[90, 99])
        self.traces.write_text(json.dumps(trace) + '\n', encoding='utf-8')
        manifest = self.path / 'manifest.json'
        manifest.write_text(json.dumps({
            'model_revision': 'fixture-pin', 'opener_ids': [99], 'closure_ids': [1000],
            'answer_slot_ids': [1001], 'label_token_ids': {c: ord(c) for c in 'ABCD'},
        }), encoding='utf-8')
        backend = WarmBackend()
        self.assertEqual(run.main(self.args + ['--backend', 'unimported:factory',
                                               '--manifest', str(manifest)], backend=backend), 4)
        self.assertEqual(backend.prompts[-1], [90, 99, 1000, 1001])
        self.assertTrue(all(ids[:2] == [90, 99] and ids[-2:] == [1000, 1001]
                            for ids in backend.prompts))

    def test_request_cap_resume(self):
        self.assertEqual(run.main(self.args + ['--mock', '--max-requests', '2']), 2)
        self.assertEqual(run.main(self.args + ['--mock', '--resume']), 2)

    def test_resume_recovers_only_an_incomplete_final_row(self):
        self.assertEqual(run.main(self.args + ['--mock', '--max-requests', '2']), 2)
        with (self.out / 'interventions.jsonl').open('ab') as stream:
            stream.write(b'{"incomplete":')
        self.assertEqual(run.main(self.args + ['--mock', '--resume']), 2)
        self.assertEqual(len(list(run.read_rows(self.out / 'interventions.jsonl'))), 4)

    def test_invalid_answer_exact_prefix_and_inference_errors(self):
        class Backend:
            def answer_batch(self, requests):
                return [
                    {'answer': 'A', 'input_token_ids': [99], 'n_new_tokens': 1},
                    {'answer': 'E', 'input_token_ids': [1], 'n_new_tokens': 1},
                    {'status': 'error', 'error': 'provider dropped request'},
                ]
        rows = []
        requests = [({}, {'input_token_ids': [1]}) for _ in range(3)]
        run.flush_batch(Backend(), requests, rows.append)
        self.assertEqual([row['status'] for row in rows],
                         ['unsupported', 'invalid_answer', 'inference_error'])

    def test_skips_native_no_cot_and_preserves_malformed_records(self):
        with self.traces.open('a', encoding='utf-8') as stream:
            stream.write('{"mode":"no_cot"}\ninvalid JSON\n')
        run.main(self.args + ['--mock'])
        rows = list(run.read_rows(self.out / 'interventions.jsonl'))
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(row['status'] == 'invalid_trace' for row in rows), 4)


if __name__ == '__main__':
    unittest.main()
