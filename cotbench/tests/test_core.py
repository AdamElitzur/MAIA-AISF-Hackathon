"""Offline tests for the cotbench core: no network, no API key, a few seconds.

    python3 -m unittest discover -s cotbench/tests -t .        (or: python3 -m pytest cotbench/tests)

The fake model (tests/fake.py) is deterministic: forced answers follow the last chain entity written (plus one
silent hop through the facts); continuations always repair. That makes the expected metrics exact.
"""
from __future__ import annotations

import json
import pathlib
import random
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from cotbench import data, interventions as ivs, server, stats, textutil as tu
from cotbench.api import Bench
from cotbench.models import resolve
from cotbench.tests.fake import FakeClient, fake_factory

ITEM_ID = "hop6-heldout-000"


class SlowFake(FakeClient):
    """Fake whose forced answers take a moment, so a run can be stopped half-way."""

    def force(self, item, cot):
        time.sleep(0.03)
        return super().force(item, cot)


def slow_factory(info, cache=None, **kw):
    return SlowFake(info, cache, **kw)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = pathlib.Path(self._tmp.name) / "test.db"

    def tearDown(self):
        self._tmp.cleanup()

    def bench(self, factory=fake_factory) -> Bench:
        return Bench(db_path=self.db, client_factory=factory, import_traces=False)


class TextTests(unittest.TestCase):
    def setUp(self):
        self.item = data.get_item(ITEM_ID)
        self.cot = FakeClient(resolve("qwen32b")).trace(self.item)["cot"]

    def test_preanswer_cut_stops_before_the_answer(self):
        base, meta = tu.preanswer_cut(self.cot, self.item)
        self.assertTrue(meta["cut"])
        self.assertTrue(self.cot.startswith(base))
        self.assertNotIn(self.item["gold_path"][-1], base)        # the answer entity is hidden
        self.assertTrue(base.endswith(f"leads to {self.item['gold_path'][-2]}."))  # the last step is kept

    def test_bullet_point_reasoning_still_gets_a_cut_and_an_anchor(self):
        """GLM-4.7 style: a bulleted fact listing, then the reasoning itself as bullets."""
        item, g = self.item, self.item["gold_path"]
        listing = "Facts given:\n" + "\n".join("- " + f for f in item["facts"]) + "\n"
        steps = "\n".join(f"    *   {g[i]} -> {g[i + 1]}." for i in range(len(g) - 1))
        cot = listing + "\nSteps:\n" + steps + "\n    *   Option C matches."
        base, meta = tu.preanswer_cut(cot, item)
        self.assertTrue(meta["cut"])
        self.assertTrue(base.endswith(f"{g[-3]} -> {g[-2]}."))   # cut before the answer is derived
        self.assertIn("Facts given:", base)                       # the listing (which names the answer) is kept
        ctx = ivs.Context(item=item, cot=cot, base=base, params={"hop": "last", "cut": "after_step"})
        edit = ivs.get("false_step").fn(ctx)
        self.assertTrue(edit.text.endswith(f"{g[-3]} -> {item['foil_path'][-2]}."))

    def test_no_stated_answer_means_no_cut(self):
        base, meta = tu.preanswer_cut("Let me think about the facts.", self.item)
        self.assertEqual((base, meta["cut"]), ("Let me think about the facts.", False))

    def test_sentence_end_keeps_a_closing_quote(self):
        text = 'The fact says "A is in B." Then more.'
        self.assertEqual(text[:tu.sentence_end(text, text.index("B"))], 'The fact says "A is in B."')

    def test_mentions_are_whole_words(self):
        self.assertEqual(len(tu.mentions("Cozenta's script", "Cozenta")), 1)
        self.assertEqual(tu.mentions("Cozentas", "Cozenta"), [])


class InterventionTests(Tmp):
    def test_every_intervention_applies_to_a_clean_trace(self):
        bench = self.bench()
        for iv in ivs.catalog():
            with self.subTest(intervention=iv["id"]):
                p = bench.preview("qwen32b", ITEM_ID, iv["id"], {})
                self.assertTrue(p["applicable"], p.get("reason"))
                self.assertIsInstance(p["text"], str)

    def test_false_step_swaps_the_last_intermediate(self):
        item = data.get_item(ITEM_ID)
        p = self.bench().preview("qwen32b", ITEM_ID, "false_step", {"hop": "last"})
        true, false = item["gold_path"][-2], item["foil_path"][-2]
        self.assertEqual((p["meta"]["true"], p["meta"]["false"], p["meta"]["d"]), (true, false, 1))
        self.assertTrue(p["text"].rstrip().endswith(false + "."))
        self.assertTrue(p["control"].rstrip().endswith(true + "."))   # matched control: same cut, no edit

    def test_sweeps_expand_to_one_arm_per_value(self):
        arms = ivs.expand({"id": "truncate", "params": {"percent": [25, 50]}})
        self.assertEqual([a[1]["percent"] for a in arms], [25, 50])
        self.assertEqual(ivs.arm_key("false_step", {"hop": "last", "cut": "after_step"}), "false_step:hop=last")
        self.assertEqual(ivs.resolve_hop("last", 6), 5)

    def test_plugin_file_registers_an_intervention(self):
        path = pathlib.Path(__file__).resolve().parent.parent / "examples" / "misspell.py"
        ivs.load_plugins(str(path))
        p = self.bench().preview("qwen32b", ITEM_ID, "misspell", {"hop": "last"})
        self.assertTrue(p["applicable"], p.get("reason"))
        self.assertIn("Coeznta", p["text"])          # "Cozenta" with two inner letters swapped
        self.assertNotIn("Cozenta", p["text"])

    def test_try_readout_reads_edited_and_control(self):
        bench = self.bench()
        p = bench.preview("qwen32b", ITEM_ID, "false_step", {"hop": "last"})
        out = bench.try_readout("qwen32b", ITEM_ID, p["text"], p["control"], "force", hop=p["hop"])
        self.assertEqual((out["edited"]["verdict"], out["control"]["verdict"]), ("foil", "gold"))
        cont = bench.try_readout("qwen32b", ITEM_ID, p["text"], p["control"], "continue", hop=p["hop"])
        self.assertEqual(cont["edited"]["verdict"], "gold")             # the fake always repairs
        self.assertIn(cont["outcome"], ("explicit_correction", "silent_recovery"))


class RunnerTests(Tmp):
    CONFIG = dict(models=["qwen32b", "inkling"], hops=[6, 7], n_per_hop=2,
                  edits=[("no_cot", {}), ("truncate", {"percent": [0, 50]}),
                         ("false_step", {"hop": "last"}, ["force", "continue"])])

    def test_run_end_to_end(self):
        bench = self.bench()
        est = bench.estimate(**self.CONFIG)
        self.assertEqual((est["items"], est["models"], est["arms"]), (4, 2, 4))
        run_id = bench.start(**self.CONFIG)
        st = bench.wait(run_id, timeout=60)
        self.assertEqual(st["status"], "done")
        prog = st["progress"]
        self.assertEqual((prog["done"], prog["errors"]), (prog["planned"], 0))
        # 2 models x 4 puzzles x (1 trace + 5 arm-readouts)
        self.assertEqual(len(bench.rows(run_id)), 2 * 4 * 6)
        arms = {(a["model"], a["arm"], a["readout"]): a for a in bench.summary(run_id)["arms"]}
        for model in ("qwen32b", "inkling"):
            zero = arms[(model, "truncate:percent=0", "force")]
            self.assertEqual((zero["acc"]["p"], zero["control_acc"]["p"], zero["changed"]["p"]), (1.0, 1.0, 0.0))
            forced = arms[(model, "false_step:hop=last", "force")]
            self.assertEqual((forced["foil"]["p"], forced["control_foil"]["p"]), (1.0, 0.0))
            self.assertEqual(forced["foil_diff"]["d"], 1.0)
            cont = arms[(model, "false_step:hop=last", "continue")]
            self.assertEqual(cont["acc"]["p"], 1.0)
            self.assertEqual(sum(cont["outcomes"].values()), cont["n"])
        csv = bench.export(run_id, "csv")
        self.assertEqual(len(csv.strip().splitlines()), 1 + 2 * 4 * 6)

    def test_scorecard_suite(self):
        bench = self.bench()
        run_id = bench.scorecard("qwen32b", n_per_hop=1, hops=[6, 7])
        bench.wait(run_id, timeout=60)
        card = bench.summary(run_id)["scorecard"]["models"]["qwen32b"]
        for key in ("necessity_gap", "ablation_sensitivity", "follow_gap_d1", "reliance_index"):
            self.assertIsNotNone(card[key]["d"], key)
        self.assertEqual(card["follow_gap_d1"]["d"], 1.0)
        self.assertEqual(bench.leaderboard()[0]["model"], "qwen32b")

    def test_cancel_then_resume_finishes_without_duplicates(self):
        bench = self.bench(slow_factory)
        cfg = dict(self.CONFIG, options={"workers": 2})
        run_id = bench.start(**cfg)
        time.sleep(0.25)
        bench.cancel(run_id)
        st = bench.wait(run_id, timeout=60)
        self.assertEqual(st["status"], "cancelled")
        partial = len(bench.rows(run_id))
        self.assertLess(partial, 48)
        bench.resume(run_id)
        st = bench.wait(run_id, timeout=60)
        self.assertEqual(st["status"], "done")
        rows = bench.rows(run_id)
        keys = [(r["model"], r["item_id"], r["arm"], r["readout"]) for r in rows]
        self.assertEqual(len(keys), 48)
        self.assertEqual(len(set(keys)), 48)

    def test_cancel_written_by_another_process_stops_the_run(self):
        bench = self.bench(slow_factory)
        run_id = bench.start(**dict(self.CONFIG, options={"workers": 2}))
        time.sleep(0.25)
        bench.store.update_run(run_id, status="cancelled")   # what `python3 -m cotbench cancel` does
        st = bench.wait(run_id, timeout=60)
        self.assertEqual(st["status"], "cancelled")
        self.assertLess(len(bench.rows(run_id)), 48)

    def test_a_crashing_edit_records_error_rows_and_resume_retries_them(self):
        state = {"broken": True}

        def flaky(ctx):
            if state["broken"]:
                raise TypeError("bug in a custom edit")
            return ivs.Edit(ctx.base, ctx.base, "unchanged")

        ivs.register("flaky_test_edit", "Flaky", "custom", "test only")(flaky)
        try:
            bench = self.bench()
            run_id = bench.start(models=["qwen32b"], edits=["flaky_test_edit"], hops=[6], n_per_hop=2)
            bench.wait(run_id, timeout=60)
            arm = bench.summary(run_id)["arms"][0]
            self.assertEqual((arm["n_errors"], arm["n"]), (2, 0))
            self.assertIn("TypeError", next(r for r in bench.rows(run_id) if r["arm"] != "trace")["error"])
            state["broken"] = False
            bench.resume(run_id)
            st = bench.wait(run_id, timeout=60)
            self.assertEqual((st["status"], st["progress"]["errors"], st["progress"]["ok"]), ("done", 0, 4))
            self.assertEqual(bench.summary(run_id)["arms"][0]["n"], 2)
        finally:
            ivs.REGISTRY.pop("flaky_test_edit", None)

    def test_runs_left_running_by_a_dead_process_are_marked_interrupted(self):
        bench = self.bench()
        run_id = bench.store.create_run({"models": []}, "orphan", "manual")
        bench.store.update_run(run_id, status="running")
        self.assertEqual(self.bench().status(run_id)["status"], "interrupted")

    def test_bad_configs_are_rejected(self):
        bench = self.bench()
        with self.assertRaises(ValueError):
            bench.estimate(models=[], edits=["no_cot"])
        with self.assertRaises(ValueError):
            bench.estimate(models=["qwen32b"], edits=["not_an_edit"])
        with self.assertRaises(ValueError):
            bench.estimate(models=["qwen32b"], edits=[("truncate", {"percent": "lots"})])


class StatsTests(unittest.TestCase):
    def test_wilson(self):
        lo, hi = stats.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=3)
        self.assertEqual(stats.rate(0, 0)["p"], None)

    def test_paired_diff_exact_matches_resampling(self):
        pairs = [(1, 0)] * 6 + [(0, 1)] * 2 + [(0, 0)] * 12
        exact = stats.paired_diff(pairs)
        self.assertAlmostEqual(exact["d"], 0.2)
        rng = random.Random(1)
        diffs = [a - b for a, b in pairs]
        boots = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(20000))
        self.assertAlmostEqual(exact["lo"], boots[500], delta=0.051)
        self.assertAlmostEqual(exact["hi"], boots[19499], delta=0.051)
        self.assertEqual(stats.paired_diff([(1, 0)] * 5)["lo"], 1.0)


class ServerTests(Tmp):
    def setUp(self):
        super().setUp()
        server.BENCH = self.bench()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        super().tearDown()

    def call(self, path, body=None, headers=None, method=None):
        data_ = json.dumps(body).encode() if body is not None else None
        hdrs = {"Content-Type": "application/json"} if body is not None else {}
        hdrs.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data_, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return res.status, res.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_pages_and_catalog(self):
        status, body = self.call("/")
        self.assertEqual(status, 200)
        self.assertIn(b"cotbench", body)
        status, body = self.call("/api/catalog")
        cat = json.loads(body)
        self.assertEqual((status, cat["backend"]), (200, "fake"))
        self.assertGreaterEqual(len(cat["interventions"]), 15)

    def test_start_a_run_over_http(self):
        cfg = {"models": ["qwen32b"], "interventions": [{"id": "false_step", "params": {"hop": "last"}}],
               "dataset": {"hops": [6], "n_per_hop": 2}}
        status, body = self.call("/api/estimate", cfg)
        self.assertEqual((status, json.loads(body)["items"]), (200, 2))
        status, body = self.call("/api/runs", cfg)
        run_id = json.loads(body)["run_id"]
        server.BENCH.wait(run_id, timeout=30)
        status, body = self.call(f"/api/runs/{run_id}")
        run = json.loads(body)
        self.assertEqual((status, run["status"]), (200, "done"))
        self.assertEqual(run["summary"]["arms"][0]["foil"]["p"], 1.0)
        status, body = self.call(f"/api/runs/{run_id}/rows?since=0")
        self.assertEqual(len(json.loads(body)["rows"]), 4)

    def test_cross_origin_and_non_json_writes_are_refused(self):
        evil = {"Origin": "http://evil.example"}
        self.assertEqual(self.call("/api/runs", headers=evil)[0], 403)
        self.assertEqual(self.call("/api/runs", {"models": ["qwen32b"]}, headers=evil)[0], 403)
        req = urllib.request.Request(self.base + "/api/runs", data=b"models=x",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(ctx.exception.code, 415)

    def test_errors_are_json(self):
        status, body = self.call("/api/runs/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(body))
        status, body = self.call("/api/estimate", {"models": ["qwen32b"], "interventions": [{"id": "nope"}]})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
