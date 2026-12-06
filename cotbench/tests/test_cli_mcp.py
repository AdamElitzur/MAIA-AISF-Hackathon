"""Offline tests for the command line and the MCP server (fake model, throwaway stores; no network).

    python3 -m unittest cotbench.tests.test_cli_mcp -v
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from cotbench import cli

ROOT = Path(__file__).resolve().parents[2]


def run_cli(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue(), err.getvalue()


class ParseTest(unittest.TestCase):
    def test_edit_specs(self):
        self.assertEqual(cli.parse_edit("false_step"), {"id": "false_step"})
        self.assertEqual(cli.parse_edit("false_step:hop=last:cut=preanswer"),
                         {"id": "false_step", "params": {"hop": "last", "cut": "preanswer"}})
        self.assertEqual(cli.parse_edit("truncate:percent=25,50,75"),
                         {"id": "truncate", "params": {"percent": ["25", "50", "75"]}})
        self.assertEqual(cli.parse_edit("false_step:readouts=force,continue"),
                         {"id": "false_step", "readouts": ["force", "continue"]})
        # ':' inside a value and commas in free text survive
        self.assertEqual(cli.parse_edit("regex_replace:pattern={gold:-2}:replacement=a,b")["params"],
                         {"pattern": "{gold:-2}", "replacement": "a,b"})
        self.assertEqual(cli.parse_edit('{"id": "truncate", "params": {"percent": [25]}}')["params"], {"percent": [25]})
        for bad in ("nope", "truncate:50", "truncate:size=3", "{oops"):
            with self.assertRaises(ValueError):
                cli.parse_edit(bad)

    def test_hops_and_formats(self):
        self.assertEqual(cli.parse_hops("5-8"), [5, 6, 7, 8])
        self.assertEqual(cli.parse_hops("6,7"), [6, 7])
        self.assertEqual(cli.parse_hops([7, 6.0]), [6, 7])
        self.assertIsNone(cli.parse_hops(""))
        self.assertEqual(cli.pct({"p": 5 / 6, "lo": 0.62, "hi": 0.94}), "83% [62, 94]")
        self.assertEqual(cli.pp({"d": 0.25, "lo": 0.05, "hi": 0.44}), "+25 pp [+5, +44]")
        self.assertEqual(cli.pp({"d": -0.001, "lo": None, "hi": None}), "+0 pp")


class CompareCLITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "cli.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_compare_fake_end_to_end(self):
        code, out, err = run_cli("compare", "--fake", "--db", self.db, "--models", "qwen32b,inkling",
                                 "--edit", "false_step:hop=last", "--edit", "truncate:percent=25,75",
                                 "--readout", "force,continue", "--hops", "6", "--n", "2")
        self.assertEqual(code, 0, err)
        for text in ("qwen32b", "inkling", "False step (last step)", "Cut off the end (25%)", "Cut off the end (75%)",
                     "continue", "Δacc [95% CI]", "#run/"):
            self.assertIn(text, out)
        self.assertIn("-100 pp", out)  # the fake model follows a false last step when forced
        run_id = out.rsplit("#run/", 1)[1].split()[0]

        code, out, err = run_cli("show", run_id, "--fake", "--db", self.db, "--json")
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertEqual(report["status"], "done")
        self.assertEqual(len(report["table"]), 2 * 3 * 2)  # models x arms x readouts
        code, out, _ = run_cli("rows", run_id, "--fake", "--db", self.db, "--limit", "5")
        self.assertEqual(code, 0)
        self.assertIn("next page", out)
        code, out, _ = run_cli("export", run_id, "--fake", "--db", self.db, "--format", "jsonl")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), report["progress"]["done"])
        code, out, _ = run_cli("list", "runs", "--fake", "--db", self.db)
        self.assertIn(run_id, out)

    def test_eval_scorecard_and_lists(self):
        code, out, err = run_cli("eval", "qwen32b", "--fake", "--db", self.db, "--hops", "6", "--n", "2")
        self.assertEqual(code, 0, err)
        for key in ("full_acc", "necessity_gap", "follow_gap_d1", "visible_correction", "reliance_index"):
            self.assertIn(key, out)
        code, out, _ = run_cli("list", "interventions", "--fake", "--db", self.db)
        self.assertEqual(code, 0)
        self.assertIn("Insert false information", out)
        self.assertIn("percent=50*", out)

    def test_errors_are_one_line(self):
        code, out, err = run_cli("compare", "--fake", "--db", self.db, "--models", "nope", "--edit", "no_cot")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error: Unknown model 'nope'"), err)
        self.assertNotIn("Traceback", err)
        code, _, err = run_cli("show", "20990101-000000-abcd", "--fake", "--db", self.db)
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_no_command_prints_short_help(self):
        code, out, _ = run_cli()
        self.assertEqual(code, 0)
        self.assertIn("python3 -m cotbench serve", out.splitlines()[2])


class MCPServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        env = {k: v for k, v in os.environ.items() if k not in ("COTBENCH_DB", "COTBENCH_FAKE")}
        env.update(COTBENCH_HOME=self.tmp.name, PYTHONUNBUFFERED="1",
                   PYTHONPATH=os.pathsep.join([str(ROOT)] + [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]))
        self.stderr = open(os.path.join(self.tmp.name, "stderr.log"), "w+", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "-m", "cotbench", "mcp", "--fake"], cwd=str(ROOT), env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.stderr,
                                     text=True, encoding="utf-8")
        self.lines: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: [self.lines.put(line) for line in self.proc.stdout], daemon=True).start()

    def tearDown(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.proc.stdout.close()
        self.stderr.close()
        self.tmp.cleanup()

    def send(self, message: dict) -> None:
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.proc.stdin.flush()

    def recv(self) -> dict:
        try:
            line = self.lines.get(timeout=60)
        except queue.Empty:
            self.stderr.seek(0)
            self.fail("no reply from the MCP server; stderr:\n" + self.stderr.read())
        return json.loads(line)  # every stdout line must be a JSON-RPC message

    def request(self, rid: int, method: str, params: dict | None = None) -> dict:
        self.send({"id": rid, "method": method, **({"params": params} if params is not None else {})})
        reply = self.recv()
        self.assertEqual(reply.get("jsonrpc"), "2.0")
        self.assertEqual(reply.get("id"), rid, reply)
        return reply

    def call(self, rid: int, name: str, arguments: dict) -> dict:
        reply = self.request(rid, "tools/call", {"name": name, "arguments": arguments})
        result = reply["result"]
        self.assertEqual(result["content"][0]["type"], "text")
        return result

    def test_session(self):
        init = self.request(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                              "clientInfo": {"name": "unittest", "version": "0"}})["result"]
        self.assertEqual(init["protocolVersion"], "2025-06-18")
        self.assertEqual(init["capabilities"], {"tools": {"listChanged": False}})
        self.assertEqual(init["serverInfo"]["name"], "cotbench")
        self.assertTrue(init["instructions"])
        self.send({"method": "notifications/initialized"})  # no reply: the next message must answer id 2

        tools = self.request(2, "tools/list")["result"]["tools"]
        names = {t["name"] for t in tools}
        self.assertTrue({"list_models", "list_interventions", "list_suites", "estimate_run", "start_run",
                         "eval_model", "compare_models", "get_run", "wait_for_run", "get_rows", "preview_edit",
                         "try_edit", "cancel_run", "leaderboard"} <= names)
        for tool in tools:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertGreater(len(tool["description"]), 80)

        started = self.call(3, "start_run", {"models": ["qwen32b", "inkling"],
                                             "interventions": [{"id": "false_step", "params": {"hop": "last"}}],
                                             "hops": [6], "n_per_hop": 2})
        self.assertFalse(started["isError"], started)
        run_id = json.loads(started["content"][0]["text"])["run_id"]

        waited = self.call(4, "wait_for_run", {"run_id": run_id, "timeout_seconds": 60})
        self.assertFalse(waited["isError"], waited)
        report = json.loads(waited["content"][0]["text"])
        self.assertEqual(report["status"], "done")
        self.assertEqual(report["run_id"], run_id)
        self.assertEqual(report["progress"]["done"], report["progress"]["planned"])
        self.assertEqual({(r["model"], r["readout"]) for r in report["table"]},
                         {("qwen32b", "force"), ("inkling", "force")})
        for row in report["table"]:
            self.assertEqual(row["n"], 2)
            self.assertEqual(row["foil"], 1.0)  # forced after a false last step, the fake model follows it

        rows = json.loads(self.call(5, "get_rows", {"run_id": run_id, "limit": 3})["content"][0]["text"])
        self.assertEqual(rows["count"], 3)

        # errors: unknown method, bad arguments, a tool that raises, and ping still works
        self.assertEqual(self.request(6, "resources/list")["error"]["code"], -32601)
        self.assertEqual(self.request(7, "tools/call", {"name": "wait_for_run", "arguments": {}})["error"]["code"], -32602)
        self.assertEqual(self.request(8, "tools/call", {"name": "start_run", "arguments": {"models": "qwen32b",
                                                                                          "n_per_hop": "x"}})["error"]["code"], -32602)
        failed = self.call(9, "get_run", {"run_id": "20990101-000000-abcd"})
        self.assertTrue(failed["isError"])
        self.assertIn("Unknown run", failed["content"][0]["text"])
        self.assertEqual(self.request(10, "ping")["result"], {})


if __name__ == "__main__":
    unittest.main()
