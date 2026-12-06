import unittest

from src.ablate.text_audit import statistics, verify_edit


class TextAuditTests(unittest.TestCase):
    def test_reconstructs_half_truncation_and_rejects_changed_text(self):
        edit = dict(run_id='run', item_id='item', trace_id='trace', op='truncate', param=.5,
                    edited_text='a\nb', edit_meta={'n_words': 4, 'kept': 2})
        self.assertIsNone(verify_edit('a\nb c d', edit, 'truncate50'))
        edit['edited_text'] = 'a b'
        with self.assertRaises(ValueError):
            verify_edit('a\nb c d', edit, 'truncate50')

    def test_parse_failures_stay_in_attempted_accuracy_and_dont_filter_other_arms(self):
        valid = ('A', True, True)
        wrong = ('B', False, True)
        malformed = (None, False, True)
        items = [
            {'full': valid, 'truncate50': wrong, 'empty': valid,
             'delete50': valid, 'dash50': malformed, 'space50': valid},
            {'full': valid, 'truncate50': valid,
             'delete50': valid, 'dash50': valid, 'space50': valid},
        ]
        rows = {(r['experiment'], r['estimand'], r['metric']): r
                for r in statistics(items, draws=10, seed=42)}
        self.assertEqual(rows['truncation_pair', 'parsed_pairs', 'truncate_answer_change']['n'], 2)
        self.assertEqual(rows['truncation', 'parsed_pairs', 'accuracy_empty']['n'], 1)
        self.assertEqual(rows['placeholder', 'parsed_pairs', 'accuracy_dash50']['n'], 1)
        self.assertEqual(rows['placeholder', 'parse_fail_as_incorrect', 'accuracy_dash50']['estimate'], .5)
        self.assertEqual(rows['placeholder', 'parsed_pairs', 'parse_failure_dash50']['estimate'], .5)


if __name__ == '__main__':
    unittest.main()
