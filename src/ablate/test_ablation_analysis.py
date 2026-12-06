"""Regression tests for item-level pairing, replay gates and coverage."""

import unittest

from src.eval.ablation import PILOT, summarize


def pilot_rows(item, seed, delete_correct=False):
    for method, percent in PILOT:
        yield {
            'run_id': 'pilot', 'item_id': item, 'trace_id': f'trace-{item}', 'seed': seed,
            'evaluation_id': f'{item}-{seed}-{method}', 'model': 'Qwen-fixture',
            'hop_count': 2, 'intervention': method, 'param': percent, 'status': 'ok',
            'token_preservation': 'exact', 'correct': delete_correct or method != 'delete30',
            'selected_indices': [1, 3] if percent == 30 else [],
            'full_matches_original': item == 'second' if method == 'full' else None,
        }


class PairedAnalysisTests(unittest.TestCase):
    def test_item_weighting_and_direct_paired_contrast(self):
        rows = [*pilot_rows('first', 0), *pilot_rows('first', 1),
                *pilot_rows('second', 0, delete_correct=True)]
        metrics = {(row['intervention'], row['metric']): row
                   for row in summarize(rows, PILOT, draws=100)}
        delta = metrics['underscore30', 'delta_vs_delete30']
        self.assertEqual((delta['n'], delta['matched_pairs']), (2, 3))
        self.assertEqual(delta['estimate'], 0.5)
        self.assertEqual((delta['ci_lo'], delta['ci_hi']), (0, 1))
        full = metrics['full', 'accuracy']
        self.assertEqual((full['full_original_matches'], full['full_original_mismatches']), (1, 2))

    def test_counts_all_missing_and_rejects_mismatched_masks(self):
        mismatched = list(pilot_rows('mismatched', 0))
        mismatched[2]['selected_indices'] = [1, 2]
        unsupported = list(pilot_rows('unsupported', 0))
        unsupported[2]['status'] = 'unsupported'
        expected = list(pilot_rows('missing', 0))
        metrics = {(row['intervention'], row['metric']): row for row in summarize(
            [*mismatched, *unsupported], PILOT, expected=expected,
        )}
        substitution = metrics['underscore30', 'accuracy']
        self.assertEqual((substitution['n'], substitution['attempted_items']), (0, 3))
        self.assertEqual((substitution['missing'], substitution['unsupported']), (1, 1))
        self.assertEqual(substitution['mask_mismatches'], 1)
        self.assertIsNone(substitution['estimate'])
