import unittest

from src.ablate.actor_export import READOUT, normalize
from src.eval.ablation import PILOT, summarize


class ActorExportTests(unittest.TestCase):
    def test_validated_readouts_produce_paired_accuracy(self):
        manifest = {
            'run_id': 'pilot', 'model': 'model', 'model_revision': 'pin', 'closure_ids': [7],
            'answer_slot_ids': [8], 'label_token_ids': dict(zip('ABCD', range(9, 13))),
        }
        items = {'one': {'hop_count': 1, 'split': 'pilot', 'gold': 'A', 'seed': 2}}
        rows = [dict(run_id='pilot', item_id='one', trace_id='test', hop_count=1, split='pilot',
                     gold='A', readout=READOUT, status='ok', answer=answer, intervention=method,
                     selected_indices=[3, 4, 5], source_count=10, retained_count=length)
                for (method, _), length, answer in zip(PILOT, (10, 7, 10, 0), 'AAAD')]
        normalized = list(normalize(rows, manifest, items))
        summary = list(summarize(normalized, PILOT, draws=10))
        self.assertEqual([row['estimate'] for row in summary if row['metric'] == 'accuracy'],
                         [1, 1, 1, 0])
        rows[2]['retained_count'] = 9
        with self.assertRaisesRegex(ValueError, 'edited token length mismatch'):
            list(normalize(rows, manifest, items))


if __name__ == '__main__':
    unittest.main()
