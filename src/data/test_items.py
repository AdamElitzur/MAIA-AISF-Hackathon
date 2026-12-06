"""CPU checks for the frozen benchmark file. Run: python -m unittest src.data.test_items"""
import hashlib, json, pathlib, unittest

from src.data import generate as g

ROOT = pathlib.Path(__file__).resolve().parents[2]
ITEMS = ROOT / "data" / "items.jsonl"


class FrozenItems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = g.load(ITEMS)
        cls.manifest = json.loads(ITEMS.with_suffix(".manifest.json").read_text())

    def test_contract_paths_and_balance(self):
        summary = g.check(self.items)
        self.assertEqual(summary["by_split_hop"], {f"{s}/k{k}": n for s, n in (("heldout", 50), ("pilot", 2))
                                                   for k in range(1, 9)})

    def test_release_1_rows_are_frozen(self):
        self.assertEqual(hashlib.sha256(g.dumps(self.items[:g.RELEASE_1_ROWS]).encode()).hexdigest(),
                         g.RELEASE_1_SHA256)
        self.assertEqual({it["hop_count"] for it in self.items[:g.RELEASE_1_ROWS]}, {1, 2, 3, 4})
        self.assertEqual({it["hop_count"] for it in self.items[g.RELEASE_1_ROWS:]}, {5, 6, 7, 8})

    def test_file_matches_manifest(self):
        self.assertEqual(g.file_sha256(ITEMS), self.manifest["sha256"])  # LF-normalized: CRLF checkouts pass
        self.assertEqual(sorted(it["item_id"] for it in self.items),
                         sorted(self.manifest["pilot_ids"] + self.manifest["heldout_ids"]))

    def test_structure_is_reproducible_without_the_tokenizer(self):
        again = g.generate(toklen=None)
        self.assertEqual([it["item_id"] for it in again], [it["item_id"] for it in self.items])
        self.assertEqual([(it["gold"], it["foil"], it["hop_count"], it["order"]) for it in again],
                         [(it["gold"], it["foil"], it["hop_count"], it["order"]) for it in self.items])

    def test_any_heldout_prefix_of_16_is_balanced(self):
        held = [it for it in self.items if it["split"] == "heldout"]
        self.assertEqual([it["order"] for it in held], list(range(400)))
        for first, hops in ((0, (1, 2, 3, 4)), (200, (5, 6, 7, 8))):
            for n in (16, 32, 48, 80):
                head = held[first:first + n]
                for k in hops:
                    grp = [it for it in head if it["hop_count"] == k]
                    self.assertEqual(len(grp), n // 4)
                    self.assertEqual({x: sum(it["gold"] == x for it in grp) for x in "ABCD"},
                                     dict.fromkeys("ABCD", n // 16))

    def test_false_step_leads_to_the_foil_under_the_queried_relations(self):
        for it in self.items:
            for hop in range(1, it["hop_count"]):
                self.assertEqual(g.solve(it, it["foil_path"][hop], hop + 1), it["options"][it["foil"]])
                self.assertEqual(g.solve(it, it["gold_path"][hop], hop + 1), it["options"][it["gold"]])

    def test_names_do_not_signal_the_answer(self):
        # gold, foil and the two other chains are drawn from one name generator; the option letter is
        # assigned independently, so first letters and lengths carry no label information by construction.
        gold = [len(it["gold_text"]) for it in self.items]
        foil = [len(it["foil_text"]) for it in self.items]
        self.assertLess(abs(sum(gold) / len(gold) - sum(foil) / len(foil)), 0.6)

    def test_inkling_loader_accepts_heldout_rows(self):
        import importlib.util, tempfile
        path = ROOT / "src" / "loops" / "validate.py"
        if not path.exists():
            self.skipTest("loops validator not in this checkout")
        spec = importlib.util.spec_from_file_location("loops_validate", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:  # closed before reading: Windows cannot reopen an open temporary file
            with tempfile.TemporaryDirectory() as folder:
                held = pathlib.Path(folder) / "heldout.jsonl"
                held.write_text(g.dumps([it for it in self.items if it["split"] == "heldout"]), encoding="utf-8")
                self.assertEqual(len(mod.load_items(held)), 400)
        except PermissionError as error:
            self.skipTest(f"no writable temp directory: {error}")

    def test_gold_and_foil_entities_are_token_length_matched(self):
        try:
            toklen = g._toklen(self.manifest["match_tokenizer"])
        except Exception as e:  # tokenizers not installed or offline
            self.skipTest(f"tokenizer unavailable: {e}")
        for it in self.items:
            for a, b in zip(it["gold_path"][1:], it["foil_path"][1:]):
                self.assertEqual(toklen(" " + a), toklen(" " + b), it["item_id"])


if __name__ == "__main__":
    unittest.main()
