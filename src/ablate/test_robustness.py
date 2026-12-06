import unittest

from src.ablate.robustness import compare


class RobustnessTests(unittest.TestCase):
    def test_paired_metrics_distinguish_missing_and_malformed(self):
        rows = [
            {'full': ('A', True), 'edited': ('A', True)},
            {'full': ('A', True), 'edited': ('B', False)},
            {'full': ('A', True), 'edited': (None, False)},
            {'full': ('A', True)},
        ]
        metrics = {row['metric']: row for row in compare(
            rows, 'edited', 'full', invalid_as_wrong=True, draws=30, seed=0
        )}
        self.assertEqual(metrics['accuracy']['attempted'], 4)
        self.assertEqual(metrics['accuracy']['response_pairs'], 3)
        self.assertEqual(metrics['accuracy']['estimate'], 1 / 3)
        self.assertEqual(metrics['accuracy_delta']['estimate'], -2 / 3)
        self.assertEqual(metrics['changed_label']['n'], 2)
        self.assertEqual(metrics['changed_label']['estimate'], 1 / 2)


if __name__ == '__main__':
    unittest.main()
