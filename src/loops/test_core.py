"""CPU tests for src/loops/core.py. Optional real-tokenizer check: INKLING_TOKENIZER=/path/tokenizer.json."""
import json, os, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from core import Ids, split_full, answer_segment, parse_letter, delete_kept, prompt_text, END


class Core(unittest.TestCase):
    def test_parse(self):
        for s, want in [("B", "B"), (" (C) Tamiche", "C"), ("**D**", "D"), ("The answer is A.", "A"),
                        ("Option: B", "B"), ("", None), ("I think", None)]:
            self.assertEqual(parse_letter(s), want, s)

    def test_answer_segment(self):
        self.assertEqual(answer_segment("<|message_model|><|content_text|>B<|end_message|><|content_model_end_sampling|>"), "B")
        self.assertEqual(answer_segment("C<|end_message|>"), "C")

    def test_split(self):
        self.assertEqual(split_full([5, 6, 9, 7], 9), ([5, 6], True, [7]))
        self.assertEqual(split_full([5, 6], 9), ([5, 6], False, []))

    def test_delete(self):
        kept = delete_kept(100, "hop5-heldout-000", 3)
        self.assertEqual(len(kept), 70)
        self.assertEqual(kept, delete_kept(100, "hop5-heldout-000", 3))
        self.assertNotEqual(kept, delete_kept(100, "hop5-heldout-001", 3))
        self.assertEqual(delete_kept(0, "x", 1), [])

    @unittest.skipUnless(os.environ.get("INKLING_TOKENIZER"), "set INKLING_TOKENIZER")
    def test_real_tokenizer(self):
        from tokenizers import Tokenizer
        t = Tokenizer.from_file(os.environ["INKLING_TOKENIZER"])
        ids = Ids(lambda s: t.encode(s, add_special_tokens=False).ids)
        for name in ("<|message_model|>", "<|content_thinking|>", "<|content_text|>", "<|end_message|>"):
            self.assertIsNotNone(t.token_to_id(name))
        self.assertEqual(ids.open_think, [t.token_to_id("<|message_model|>"), t.token_to_id("<|content_thinking|>")])
        self.assertEqual(ids.open_text, [t.token_to_id("<|message_model|>"), t.token_to_id("<|content_text|>")])
        item = next(json.loads(x) for x in open("data/items.jsonl") if '"heldout"' in x)
        p = ids.prompt(item["question"])
        self.assertEqual(t.decode(p, skip_special_tokens=False), prompt_text(item["question"]))
        think = t.encode(" Ymdrane lives in Neluvi.", add_special_tokens=False).ids
        r = ids.readout(p, think)
        self.assertEqual(r[:len(p)], p)
        self.assertEqual(r[len(p) + 2:len(p) + 2 + len(think)], think)
        self.assertEqual(r[len(p) + 2 + len(think)], ids.end_id)


if __name__ == "__main__":
    unittest.main()


class Perturb(unittest.TestCase):
    item = {"item_id": "hop5-heldout-000", "gold_path": ["Galnu", "Pakelost"], "foil_path": ["Galnu", "Sudrari"],
            "options": {"A": "Luzenmo", "B": "Velvilu"}, "chains": "{'A': ['Ymche', 'Draneka']}"}
    text = "Galnu was born in Pakelost.\nPakelost is in Sacorenia, so the answer is B) Velvilu!"

    def test_all_edits_run_and_differ(self):
        from perturb import EDITS, apply
        for name in EDITS:
            out = apply(name, self.text, self.item)
            self.assertIsInstance(out, str)
            if name != "identity":
                self.assertNotEqual(out, self.text, name)
        self.assertNotRegex(apply("no_punct", self.text, self.item), r"[.,!)]")
        self.assertNotIn("Galnu", apply("mask_entities", self.text, self.item))
        self.assertEqual(apply("entities_only", self.text, self.item), "Galnu Pakelost Pakelost Velvilu")
        self.assertEqual(apply("shuffle_words", self.text, self.item), apply("shuffle_words", self.text, self.item))


class PreAnswer(unittest.TestCase):
    def test_cut_skips_preamble_and_stops_before_answer(self):
        import re
        src = (Path(__file__).parent / "runner_forced.py").read_text()
        ns = {"re": re}
        exec(src[src.index("_CLAIM ="):src.index("traces = {}")], ns)
        item = {"options": {"A": "Luzenmo", "B": "Velvilu", "C": "Martorfi", "D": "Mifilo"}}
        text = "We need answer question from facts.\nGalnu born in Pakelost.\nInvented by Velvilu. Option B."
        pre, cut = ns["preanswer"](text, item)
        self.assertIn("Pakelost", pre)
        self.assertNotIn("Velvilu", pre)
        self.assertNotIn("Option", pre)
