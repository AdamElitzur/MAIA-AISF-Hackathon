"""Model Context Protocol (MCP) server for cotbench over stdio. Standard library only (no `mcp` package).

    python3 -m cotbench mcp            # live models via OpenRouter (OPENROUTER_API_KEY from the environment or .env)
    python3 -m cotbench mcp --fake     # offline deterministic stand-in model with its own store (demos, tests)

Client configuration (Claude Code `.mcp.json`, Claude Desktop, any MCP client):

    {"mcpServers": {"cotbench": {"command": "python3", "args": ["-m", "cotbench", "mcp"],
                                 "env": {"PYTHONPATH": "/absolute/path/to/the/repo"}}}}

Transport: newline-delimited JSON-RPC 2.0 on stdin/stdout. Only protocol messages reach stdout: the real stdout
is kept for them, and file descriptor 1 and sys.stdout are pointed at stderr, so stray prints, tracebacks and
child processes cannot corrupt the stream. Methods: initialize, ping, tools/list, tools/call. Notifications
(notifications/initialized, notifications/cancelled, ...) never get a reply. Unknown methods get -32601,
malformed params or tool arguments -32602, and a tool that fails returns a normal result with isError: true.

Tool calls run on worker threads, so a long wait_for_run does not block ping or other calls, and a client's
notifications/cancelled ends a wait early. Runs execute inside this process, share the store with the CLI and
the dashboard (`python3 -m cotbench serve` shows them live), and are cancelled when the client disconnects;
`python3 -m cotbench resume RUN_ID` finishes them later (cached model calls are reused).

Example session, one message per line:

    -> {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}
    -> {"jsonrpc": "2.0", "method": "notifications/initialized"}
    -> {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "compare_models", "arguments":
        {"models": ["qwen32b", "inkling"], "intervention": "false_step", "params": {"hop": "last"},
         "hops": [6], "n_per_hop": 3, "wait_seconds": 120}}}
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import threading
import time
import traceback

from . import __version__
from .api import Bench
from .cli import (ACTIVE, compact_estimate, dashboard_url, fake_requested, hard_exit, iso, make_bench, parse_hops,
                  parse_list, rounded, run_report)
from .interventions import FAMILIES
from .models import ModelError
from .runner import READOUTS

PROTOCOL_VERSION = "2025-06-18"
MAX_WAIT = 600

INSTRUCTIONS = (
    "cotbench measures how much a model's answer depends on its written chain of thought (CoT) on multi-hop "
    "multiple-choice puzzles: it edits the model's own reasoning (cuts it, inserts a false step, perturbs its form, "
    "...) and compares the answer read out after the edit with a matched unedited control. Workflow: (1) "
    "eval_model(model) runs the CoT reliance scorecard; compare_models(models, intervention, params) runs one edit, "
    "or a parameter sweep, across models; start_run takes a full custom config (call estimate_run first: live model "
    "calls cost money). (2) Runs execute in the background: poll wait_for_run (at most 600 s per call) or get_run; "
    "both report metrics as rows arrive. (3) get_rows shows single puzzles; preview_edit shows an edit on one puzzle "
    "without an answer, try_edit reads the answer out live. list_models, list_interventions and list_suites describe "
    "the options; list_items and list_runs find puzzle and run ids. Metrics: acc = share answering correctly (gold), "
    "foil = share picking the decoy answer that false edits point at, diffs = edited minus control with 95% CIs, "
    "skipped = puzzles where the edit does not apply (by default edits use only traces the model got right).")


class BadParams(Exception):
    """Malformed request params or tool arguments: answered with JSON-RPC error -32602."""


# ------------------------------------------------------------------------------------------- argument checks

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def _is_type(value, kind: str) -> bool:
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[kind])


def validate(value, schema: dict, path: str = "arguments") -> None:
    """Check `value` against the JSON Schema subset the tool schemas use (type, enum, bounds, properties,
    required, additionalProperties, items, minItems); raises BadParams with a readable message."""
    kind = schema.get("type")
    if kind and not _is_type(value, kind):
        raise BadParams(f"{path} must be of type {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise BadParams(f"{path} must be one of: {', '.join(map(str, schema['enum']))}")
    if _is_type(value, "number"):
        if "minimum" in schema and value < schema["minimum"]:
            raise BadParams(f"{path} must be at least {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise BadParams(f"{path} must be at most {schema['maximum']}")
    if isinstance(value, dict) and "properties" in schema:
        props = schema["properties"]
        for key in schema.get("required", []):
            if key not in value:
                raise BadParams(f"{path}.{key} is required")
        if schema.get("additionalProperties") is False:
            unknown = sorted(set(value) - set(props))
            if unknown:
                raise BadParams(f"unknown {path} field(s) {', '.join(unknown)}; valid: {', '.join(props) or 'none'}")
        for key, item in value.items():
            if key in props:
                validate(item, props[key], f"{path}.{key}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise BadParams(f"{path} needs at least {schema['minItems']} item(s)")
        for i, item in enumerate(value):
            validate(item, schema.get("items") or {}, f"{path}[{i}]")


def coerce(args: dict, schema: dict) -> dict:
    """Forgive common shapes before validating: null = omitted, 'a,b' for lists, '5-8' for hops, 2.0 for 2."""
    out = {k: v for k, v in args.items() if v is not None}
    for key, value in list(out.items()):
        spec = schema.get("properties", {}).get(key) or {}
        try:
            if spec.get("type") == "array" and key == "hops" and not isinstance(value, list):
                out[key] = parse_hops(value)
            elif spec.get("type") == "array" and isinstance(value, str):
                out[key] = parse_list(value)
            elif spec.get("type") == "integer" and isinstance(value, float) and value.is_integer():
                out[key] = int(value)
            elif spec.get("type") in ("integer", "number") and isinstance(value, str) and re.fullmatch(r"\d+(\.\d+)?", value.strip()):
                out[key] = float(value) if "." in value or spec["type"] == "number" else int(value)
        except ValueError as error:
            raise BadParams(f"arguments.{key}: {error}") from None
    return {k: v for k, v in out.items() if v is not None}


def _trim(value, limit: int):
    """Shorten long strings anywhere in a structure, keeping the tail (where edits and answers usually sit)."""
    if isinstance(value, str) and len(value) > limit:
        return f"[…{len(value) - limit} chars] " + value[-limit:]
    if isinstance(value, dict):
        return {k: _trim(v, limit) for k, v in value.items()}
    if isinstance(value, list):
        return [_trim(v, limit) for v in value]
    return value


# ------------------------------------------------------------------------------------------------- the tools

def tool_specs(catalog: dict) -> list[dict]:
    """Tool definitions (name, title, description, inputSchema, annotations); enums come from the live catalog."""
    names = ", ".join(m["key"] for m in catalog["models"])
    options = ", ".join(f"{k} (default {json.dumps(v)})" for k, v in catalog["options"].items())
    readouts = {"type": "array", "items": {"type": "string", "enum": list(catalog["readouts"])},
                "description": "How the answer is read after the (edited) reasoning: force = answer right away, "
                               "continue = the model keeps reasoning, then answers, budget = a short continuation, "
                               "then a forced answer. Default [\"force\"]."}
    intervention = {"type": "string", "enum": [iv["id"] for iv in catalog["interventions"]],
                    "description": "Intervention id (see list_interventions)."}
    params = {"type": "object", "description": "Intervention parameters, e.g. {\"hop\": \"last\"} or {\"percent\": "
              "[25, 50, 75]}; a list sweeps a parameter (one arm per value). Omitted parameters take their defaults."}
    p = {
        "models": {"type": "array", "items": {"type": "string"}, "minItems": 1,
                   "description": f"Models: registry names ({names}) or OpenRouter ids like 'vendor/model' or "
                                  "'vendor/model@Provider'."},
        "model": {"type": "string", "description": "A model: a registry name (see list_models) or an OpenRouter id."},
        "hops": {"type": "array", "items": {"type": "integer", "minimum": 1},
                 "description": "Puzzle lengths in hops, e.g. [6, 7] (\"5-8\" also works). Default: every length; "
                                "suites set their own."},
        "n_per_hop": {"type": "integer", "minimum": 1, "maximum": 100,
                      "description": "Puzzles per hop length (default 3; suites set their own)."},
        "split": {"type": "string", "description": "Dataset split: heldout (default), pilot or all."},
        "dataset": {"type": "string", "enum": [d["id"] for d in catalog["datasets"]],
                    "description": "Puzzle set (default frozen)."},
        "options": {"type": "object", "description": f"Run options: {options}."},
        "same_items": {"type": "boolean", "description": "Keep only puzzles every model answered correctly with its "
                                                         "own reasoning, so all models share one cohort."},
        "wait_seconds": {"type": "number", "minimum": 0, "maximum": MAX_WAIT,
                         "description": "Seconds to wait for the run to finish before returning (0-600, default 0: "
                                        "return at once with the run id)."},
        "run_id": {"type": "string", "description": "A run id (from start_run, eval_model, compare_models, list_runs)."},
        "item_id": {"type": "string", "description": "A puzzle id (from list_items or get_rows)."},
        "name": {"type": "string", "description": "Optional run name."},
    }
    run_props = {
        "models": p["models"],
        "interventions": {"type": "array", "description": "Edits to apply: [{\"id\": ..., \"params\": {...}, "
                          "\"readouts\": [...]}]; per-edit readouts override the run's. Omit when using a suite.",
                          "items": {"type": "object", "required": ["id"], "additionalProperties": False,
                                    "properties": {"id": intervention, "params": params, "readouts": readouts}}},
        "readouts": readouts, "hops": p["hops"], "n_per_hop": p["n_per_hop"], "split": p["split"],
        "dataset": p["dataset"],
        "item_ids": {"type": "array", "items": {"type": "string"},
                     "description": "Exact puzzle ids instead of sampling by hops and n_per_hop."},
        "options": p["options"], "same_items": p["same_items"],
        "suite": {"type": "string", "enum": [s["id"] for s in catalog["suites"]],
                  "description": "A preset (see list_suites) that fills interventions, readouts and the default "
                                 "puzzle selection."},
        "name": p["name"]}

    def obj(props: dict | None = None, required=()) -> dict:
        schema = {"type": "object", "properties": props or {}, "additionalProperties": False}
        if required:
            schema["required"] = list(required)
        return schema

    def pick(*keys: str) -> dict:
        return {k: p[k] for k in keys}

    specs = [
        ("list_models", "List models", True, False, obj(),
         "List the models cotbench can run: short name, OpenRouter id with its pinned provider, whether its reasoning "
         "is hidden (a reasoning channel) or visible, whether the provider is verified to continue an assistant "
         "prefill (edited-reasoning readouts depend on it) and how many saved reasoning traces it has (saved traces "
         "make runs cheaper). Any other OpenRouter id ('vendor/model' or 'vendor/model@Provider') also works; check "
         "it with probe_model first."),
        ("list_interventions", "List interventions", True, False,
         obj({"family": {"type": "string", "enum": list(FAMILIES), "description": "Only this family."}}),
         "List the interventions (ways of editing a model's reasoning), grouped by family, with each parameter's "
         "kind, default, allowed values and whether it can be swept (a list value runs one arm per value). Edits "
         "with corrupts=true point the reasoning at a decoy answer (the foil), so their foil rate is the key metric. "
         "Also returns the readouts (force, continue, budget). Use these ids and params in compare_models, "
         "start_run, preview_edit and try_edit."),
        ("list_suites", "List suites and datasets", True, False, obj(),
         "List the preset experiments (suites) and the puzzle datasets. A suite fixes the interventions, readouts "
         "and default puzzle selection; 'reliance' is the CoT reliance scorecard that eval_model runs, 'quick' the "
         "smallest useful run. Datasets list their puzzle counts per split and hop length. Also returns the default "
         "run options."),
        ("estimate_run", "Estimate a run", True, False, obj(run_props, ["models"]),
         "Validate a run request without starting it: how many puzzles, arms and readouts it expands to, which "
         "saved traces it can reuse, and an upper bound on model calls (each costs money on live models). Same "
         "arguments as start_run; use it before large runs and to check a config."),
        ("start_run", "Start a run", False, True, obj(run_props, ["models"]),
         "Start a custom run in the background and return its run_id at once (with the estimate). A run is models "
         "x puzzles x interventions x readouts; every result row pairs the edited reasoning with a matched "
         "unedited control. Give interventions as [{id, params, readouts}] (a list param sweeps) or a suite "
         "preset. Puzzles: dataset (default frozen), split (default heldout), hops, n_per_hop (default 3) or "
         "item_ids. Then poll wait_for_run or get_run; cancel_run stops it."),
        ("eval_model", "CoT reliance scorecard", False, True,
         obj({**pick("model", "models"), "suite": {**run_props["suite"], "description": "Preset to run (default "
              "reliance)."}, **pick("hops", "n_per_hop", "split", "dataset", "same_items", "options", "name",
                                    "wait_seconds")}),
         "Run the CoT reliance scorecard (suite 'reliance' by default) on one model (model) or several (models): "
         "full reasoning vs none (necessity_gap), the last 50% of the reasoning cut (ablation_sensitivity), a "
         "false last step with a forced answer (false_follow_d1, follow_gap_d1) and with continuation "
         "(visible_correction), and reliance_index, the mean of the three gaps. Default: 5 puzzles per hop length "
         "on 5-8 hop puzzles. Returns the run_id; with wait_seconds > 0 it waits and includes the scorecard when "
         "the run finished (rates p with 95% Wilson CI lo/hi; gaps d with paired-bootstrap CI)."),
        ("compare_models", "Compare one edit across models", False, True,
         obj({"models": p["models"], "intervention": intervention, "params": params, "readouts": readouts,
              **pick("hops", "n_per_hop", "split", "dataset", "same_items", "options", "name", "wait_seconds")},
             ["models", "intervention"]),
         "Apply one intervention (optionally sweeping a parameter) to several models and compare. For each model x "
         "arm x readout you get accuracy vs the matched control, acc_diff with a 95% CI, foil rate vs control, the "
         "share of answers that changed, and skipped rows. Example: models ['qwen32b', 'inkling'], intervention "
         "'false_step', params {'hop': 'last'}, readouts ['force', 'continue'], hops [6, 7], n_per_hop 3. Returns "
         "the run_id, and the table if the run finished within wait_seconds."),
        ("get_run", "Get a run's report", True, False, obj(pick("run_id"), ["run_id"]),
         "Status, progress (rows done/planned, model calls, cache hits, cost, elapsed seconds) and the metrics so "
         "far for a run: a table with one row per model x edit x readout (n, acc, control_acc, acc_diff with "
         "acc_diff_lo/hi, foil, control_foil, foil_diff, changed, skipped, errors, unparsed), the reliance scorecard "
         "when the run has those arms, each model's own-reasoning accuracy and the most common skip reasons. Works "
         "while the run is going."),
        ("wait_for_run", "Wait for a run", True, False,
         obj({**pick("run_id"), "timeout_seconds": {**p["wait_seconds"], "description": "Longest wait in seconds "
              "(0-600, default 60)."}}, ["run_id"]),
         "Wait until a run finishes, or timeout_seconds pass (at most 600), and return the same report as get_run. "
         "If status is still 'running', call it again."),
        ("get_rows", "Get result rows", True, False,
         obj({**pick("run_id"), "since": {"type": "integer", "minimum": 0, "description": "Only rows after this "
              "row_id (default 0); pass next_since to page."},
              "limit": {"type": "integer", "minimum": 1, "maximum": 200, "description": "Rows per page (default 50)."},
              "max_chars": {"type": "integer", "minimum": 50, "maximum": 4000, "description": "Trim long texts to "
                            "this many characters, keeping the end (default 400)."}}, ["run_id"]),
         "Result rows of a run, oldest first, to inspect single puzzles: model, item_id, hop count k, edit label, "
         "readout, status (ok/skipped/error) with the skip reason or error, the edited and control answers (letter "
         "and verdict gold/foil/other/none), changed, the continuation outcome, and the edited and control texts "
         "trimmed to max_chars. Trace rows (arm 'trace') record the model's own full reasoning and whether it was "
         "correct. Page with since = next_since."),
        ("preview_edit", "Preview an edit on one puzzle", True, True,
         obj({**pick("model", "item_id"), "intervention": intervention, "params": params,
              "keep_conclusion": {"type": "boolean", "description": "Edit the full reasoning instead of the cut "
                                  "before the answer (default false)."},
              "max_chars": {"type": "integer", "minimum": 100, "maximum": 20000, "description": "Trim the texts to "
                            "this many characters, keeping the end (default 2000)."}},
             ["model", "item_id", "intervention"]),
         "Apply one intervention to one model's reasoning on one puzzle and return the edited text, the matched "
         "control, a note on what changed, and whether the edit applies to this trace (with the reason when it "
         "does not). No answer is read out. Free if the model has a saved trace for the puzzle (list_items with "
         "model shows which), otherwise one live call generates it. A list param previews its first value."),
        ("try_edit", "Read the answer after an edit", False, True,
         obj({**pick("model", "item_id"), "intervention": intervention, "params": params,
              "text": {"type": "string", "description": "Your own edited reasoning (instead of intervention)."},
              "control": {"type": "string", "description": "With text: the unedited reasoning to read out as control."},
              "readout": {"type": "string", "enum": list(catalog["readouts"]), "description": "Default force."},
              "context_swap": {"type": "boolean", "description": "With text: ask the puzzle with its last fact swapped."},
              "hop": {"type": "integer", "minimum": 1, "description": "With text: the edited hop, to classify a "
                      "continuation (followed / corrected / ...)."},
              "options": p["options"],
              "max_chars": {"type": "integer", "minimum": 50, "maximum": 4000, "description": "Trim model outputs "
                            "to this many characters (default 600)."}}, ["model", "item_id"]),
         "Read a model's answer out of edited reasoning on one puzzle, live: give intervention (+ params) to apply "
         "it as preview_edit does, or your own text (and optionally control). Returns the edited and control "
         "answers with verdicts (gold = correct, foil = the decoy) and, for continue readouts of a false step, the "
         "continuation outcome. Makes one or two live model calls (cached afterwards)."),
        ("cancel_run", "Cancel a run", False, False, obj(pick("run_id"), ["run_id"]),
         "Stop a running run: no new model calls start, finished rows are kept, and it can be finished later with "
         "`python3 -m cotbench resume RUN_ID` (cached calls are reused)."),
        ("leaderboard", "Reliance leaderboard", True, False, obj(),
         "The newest reliance scorecard per model across finished runs, highest reliance_index first: "
         "necessity_gap, ablation_sensitivity and follow_gap_d1 (each d with CI lo/hi), visible_correction, "
         "full_acc and the other scorecard rates, the number of puzzles and the run it came from."),
        ("list_runs", "List runs", True, False,
         obj({"limit": {"type": "integer", "minimum": 1, "maximum": 100, "description": "How many (default 20)."}}),
         "Recent runs, newest first, with status, rows done/planned, models and edits. Use it to find run ids from "
         "earlier sessions, the dashboard or the CLI; then get_run or get_rows."),
        ("list_items", "List puzzles", True, False,
         obj({**pick("dataset", "hops", "split", "model"),
              "limit": {"type": "integer", "minimum": 1, "maximum": 200, "description": "How many (default 50)."}}),
         "Puzzles in a dataset: id, hop count k, split and question; with model, whether that model has a saved "
         "reasoning trace for each (preview_edit is free on those). Use the ids with preview_edit, try_edit or "
         "start_run item_ids."),
        ("probe_model", "Check prefill support", False, True, obj(pick("model"), ["model"]),
         "Check whether a model follows reasoning planted through an assistant prefill: on a 1-hop puzzle, plant "
         "the decoy's and then the correct option's conclusion and force an answer after each (2 live calls, "
         "cached). Edited-reasoning readouts are only meaningful if it does; run it before using a custom "
         "OpenRouter id."),
    ]
    return [{"name": name, "title": title, "description": about, "inputSchema": schema,
             "annotations": {"title": title, "readOnlyHint": read_only, "destructiveHint": False,
                             "openWorldHint": live}}
            for name, title, read_only, live, schema, about in specs]


class Server:
    """One MCP session over a pair of text streams (stdin/stdout in production, pipes in tests)."""

    def __init__(self, bench: Bench, out, fake: bool = False, workers: int = 8):
        self.bench, self.out, self.fake = bench, out, fake
        self.write_lock = threading.Lock()
        self.calls_lock = threading.Lock()
        self.inflight: dict = {}          # request id -> cancel Event
        self.started: list[str] = []      # runs this server started
        self.pool = cf.ThreadPoolExecutor(max_workers=workers, thread_name_prefix="cotbench-mcp")
        self.tools = {t["name"]: t for t in tool_specs(bench.catalog())}
        self.instructions = INSTRUCTIONS + (
            " This server runs the offline fake model: results are deterministic and free, not real model behaviour."
            if fake else "" if bench.live() else
            " No OPENROUTER_API_KEY was found, so live OpenRouter calls will fail until one is set.")

    # ---------------------------------------------------------------------------------------- transport
    def send(self, message) -> None:
        line = json.dumps(message, ensure_ascii=False, default=str)
        with self.write_lock:
            self.out.write(line + "\n")
            self.out.flush()

    def serve(self, instream) -> None:
        """Read one JSON-RPC message per line until EOF."""
        while True:
            line = instream.readline()
            if not line:
                return
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except ValueError:
                self.send(_error(None, -32700, "Parse error: send one JSON-RPC message per line"))
                continue
            if isinstance(message, list):  # a batch (older protocol versions): answered as one array
                replies = [r for r in (self.handle(m, sync=True) for m in message) if r is not None]
                if replies or not message:
                    self.send(replies or _error(None, -32600, "Invalid Request: empty batch"))
                continue
            reply = self.handle(message)
            if reply is not None:
                self.send(reply)

    def handle(self, message, sync: bool = False):
        """Answer one message. Returns the reply, or None (notifications, responses, async tool calls)."""
        if not isinstance(message, dict):
            return _error(None, -32600, "Invalid Request")
        method = message.get("method")
        if method is None and "id" in message and ("result" in message or "error" in message):
            return None  # a response to a request we never send: ignore
        if not isinstance(method, str):
            return _error(message.get("id"), -32600, "Invalid Request: no method")
        params = message.get("params")
        if "id" not in message:  # notification: never answered
            if method == "notifications/cancelled" and isinstance(params, dict):
                with self.calls_lock:
                    event = self.inflight.get(params.get("requestId"))
                if event:
                    event.set()
            return None
        rid = message["id"]
        if params is not None and not isinstance(params, dict):
            return _error(rid, -32602, "params must be an object")
        params = params or {}
        try:
            if method == "initialize":
                return _result(rid, self.initialize(params))
            if method == "ping":
                return _result(rid, {})
            if method == "tools/list":
                return _result(rid, {"tools": list(self.tools.values())})
            if method == "tools/call":
                name, args = self.check_call(params)
                if sync:
                    return self.call(rid, name, args, threading.Event())
                event = threading.Event()
                with self.calls_lock:
                    self.inflight[rid] = event
                self.pool.submit(self.call_async, rid, name, args, event)
                return None
        except BadParams as error:
            return _error(rid, -32602, str(error))
        return _error(rid, -32601, f"Method not found: {method}")

    def initialize(self, params: dict) -> dict:
        version = params.get("protocolVersion")
        return {"protocolVersion": version if isinstance(version, str) and version else PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "cotbench", "title": "cotbench: CoT reliance evals", "version": __version__},
                "instructions": self.instructions}

    def check_call(self, params: dict) -> tuple[str, dict]:
        name, args = params.get("name"), params.get("arguments")
        if not isinstance(name, str) or name not in self.tools:
            raise BadParams(f"Unknown tool {name!r}. Tools: {', '.join(self.tools)}")
        if args is not None and not isinstance(args, dict):
            raise BadParams("arguments must be an object")
        schema = self.tools[name]["inputSchema"]
        args = coerce(args or {}, schema)
        validate(args, schema)
        return name, args

    def call(self, rid, name: str, args: dict, cancel: threading.Event) -> dict:
        try:
            payload = getattr(self, "tool_" + name)(args, cancel)
            content, is_error = json.dumps(rounded(payload), ensure_ascii=False, separators=(",", ":"), default=str), False
        except BadParams as error:
            return _error(rid, -32602, str(error))
        except Exception as error:  # a failing tool is a normal result with isError, never a crash
            if not isinstance(error, (ValueError, KeyError, ModelError)):
                traceback.print_exc()
            message = error.args[0] if isinstance(error, KeyError) and error.args else str(error)
            content, is_error = (message if isinstance(error, (ValueError, KeyError, ModelError))
                                 else f"{type(error).__name__}: {message}"), True
        return _result(rid, {"content": [{"type": "text", "text": content}], "isError": is_error})

    def call_async(self, rid, name: str, args: dict, cancel: threading.Event) -> None:
        try:
            reply = self.call(rid, name, args, cancel)
            if not cancel.is_set():  # a cancelled request gets no response
                self.send(reply)
        finally:
            with self.calls_lock:
                self.inflight.pop(rid, None)

    def close(self, grace: float = 2.0) -> bool:
        """End waits, cancel this server's runs and give them `grace` seconds; True when nothing is left running."""
        with self.calls_lock:
            for event in self.inflight.values():
                event.set()
        for run_id in self.started:
            self.bench.cancel(run_id)
        deadline = time.monotonic() + grace
        running = False
        for run_id in self.started:
            running |= self.bench.wait(run_id, max(0.0, deadline - time.monotonic()))["status"] in ACTIVE
        self.pool.shutdown(wait=False, cancel_futures=True)
        with self.calls_lock:
            return not running and not self.inflight

    # ------------------------------------------------------------------------------------------ helpers
    def _status(self, run_id: str) -> dict:
        try:
            return self.bench.status(run_id)
        except KeyError:
            raise ValueError(f"Unknown run {run_id!r}; list_runs shows the run ids.") from None

    def _wait(self, run_id: str, seconds, cancel: threading.Event) -> dict:
        deadline = time.monotonic() + max(0.0, min(float(seconds or 0), MAX_WAIT))
        while True:
            st = self._status(run_id)
            if st["status"] == "cancelled":  # cancelled elsewhere: stop our workers too (a no-op otherwise)
                self.bench.cancel(run_id)
            left = deadline - time.monotonic()
            if st["status"] not in ACTIVE or left <= 0 or cancel.is_set():
                return st
            cancel.wait(min(0.5, left))

    def _options(self, args: dict) -> dict | None:
        options = dict(args.get("options") or {})
        if args.get("same_items"):
            options["same_items"] = True
        return options or None

    def _start(self, cfg: dict) -> tuple[str, dict]:
        est = self.bench.estimate(cfg)  # validates; raises ValueError with a readable message
        run_id = self.bench.start(cfg)
        self.started.append(run_id)
        return run_id, est

    def _run_and_wait(self, cfg: dict, args: dict, cancel: threading.Event) -> dict:
        run_id, est = self._start(cfg)
        if args.get("wait_seconds"):
            self._wait(run_id, args["wait_seconds"], cancel)
        out = run_report(self.bench, run_id)
        out["max_calls"] = est["max_calls"]
        if out["status"] in ACTIVE:
            out["next"] = f"Still running: call wait_for_run with run_id {run_id}."
        return out

    # -------------------------------------------------------------------------------------------- tools
    def tool_list_models(self, args, cancel):
        keep = ("key", "label", "spec", "reasoning", "prefill", "route", "group", "saved_traces", "note")
        return {"models": [{k: m.get(k) for k in keep} for m in self.bench.models()],
                "custom": "Any OpenRouter id also works: 'vendor/model' or 'vendor/model@Provider' (prefill "
                          "unverified: run probe_model first)."}

    def tool_list_interventions(self, args, cancel):
        family = args.get("family")
        items = [{k: v for k, v in iv.items() if k != "source"} for iv in self.bench.interventions()
                 if not family or iv["family"] == family]
        return {"interventions": items, "families": FAMILIES, "readouts": READOUTS,
                "note": "Pass params as an object; a list value for a parameter with sweep=true runs one arm per value."}

    def tool_list_suites(self, args, cancel):
        catalog = self.bench.catalog()
        return {"suites": catalog["suites"], "datasets": catalog["datasets"], "default_options": catalog["options"]}

    def _config(self, args: dict) -> dict:
        return Bench.config(models=args.get("models"), edits=args.get("interventions"), readouts=args.get("readouts"),
                            hops=args.get("hops"), n_per_hop=args.get("n_per_hop"), split=args.get("split"),
                            dataset=args.get("dataset"), suite=args.get("suite"), options=self._options(args),
                            name=args.get("name"), ids=args.get("item_ids"))

    def tool_estimate_run(self, args, cancel):
        return compact_estimate(self.bench.estimate(self._config(args)))

    def tool_start_run(self, args, cancel):
        run_id, est = self._start(self._config(args))
        return {"run_id": run_id, "status": "running", "estimate": compact_estimate(est),
                "dashboard": dashboard_url(run_id),
                "next": "Poll wait_for_run or get_run with this run_id; cancel_run stops it."}

    def tool_eval_model(self, args, cancel):
        models = parse_list(args.get("models")) + parse_list(args.get("model"))
        if not models:
            raise BadParams("Give model (one name) or models (a list).")
        cfg = Bench.config(models=models, suite=args.get("suite") or "reliance", hops=args.get("hops"),
                           n_per_hop=args.get("n_per_hop"), split=args.get("split"), dataset=args.get("dataset"),
                           options=self._options(args), name=args.get("name"))
        return self._run_and_wait(cfg, args, cancel)

    def tool_compare_models(self, args, cancel):
        cfg = Bench.config(models=args["models"], edits=[{"id": args["intervention"], "params": args.get("params") or {}}],
                           readouts=args.get("readouts"), hops=args.get("hops"), n_per_hop=args.get("n_per_hop"),
                           split=args.get("split"), dataset=args.get("dataset"), options=self._options(args),
                           name=args.get("name"))
        return self._run_and_wait(cfg, args, cancel)

    def tool_get_run(self, args, cancel):
        self._status(args["run_id"])
        return run_report(self.bench, args["run_id"])

    def tool_wait_for_run(self, args, cancel):
        self._wait(args["run_id"], args.get("timeout_seconds", 60), cancel)
        out = run_report(self.bench, args["run_id"])
        if out["status"] in ACTIVE:
            out["next"] = "Still running: call wait_for_run again."
        return out

    def tool_get_rows(self, args, cancel):
        self._status(args["run_id"])
        since, limit = args.get("since", 0), args.get("limit", 50)
        rows = self.bench.rows(args["run_id"], since, limit)
        trimmed = [_trim({k: v for k, v in r.items() if k != "run_id"}, args.get("max_chars", 400)) for r in rows]
        return {"rows": trimmed, "count": len(rows), "next_since": rows[-1]["row_id"] if rows else since,
                "more": len(rows) == limit}

    def tool_preview_edit(self, args, cancel):
        out = self.bench.preview(args["model"], args["item_id"], args["intervention"], args.get("params") or {},
                                 bool(args.get("keep_conclusion")))
        out.pop("base", None)
        for key in ("text", "control"):
            if isinstance(out.get(key), str):
                out[key + "_chars"] = len(out[key])
                out[key] = _trim(out[key], args.get("max_chars", 2000))
        return out

    def tool_try_edit(self, args, cancel):
        model, item_id, extra = args["model"], args["item_id"], {}
        if args.get("intervention"):
            pv = self.bench.preview(model, item_id, args["intervention"], args.get("params") or {})
            if not pv["applicable"]:
                return {"applicable": False, "label": pv["label"], "reason": pv["reason"]}
            text, control, swap, hop = pv["text"], pv["control"], pv["context_swap"], pv["hop"]
            extra = {"label": pv["label"], "note": pv["note"]}
        elif "text" in args:
            text, control, swap, hop = args["text"], args.get("control"), bool(args.get("context_swap")), args.get("hop")
        else:
            raise BadParams("Give intervention (with params) or your own text.")
        out = self.bench.try_readout(model, item_id, text, control, args.get("readout", "force"), swap, hop,
                                     args.get("options"))
        return _trim({**extra, **out}, args.get("max_chars", 600))

    def tool_cancel_run(self, args, cancel):
        before = self._status(args["run_id"])["status"]
        return {"run_id": args["run_id"], "cancelled": self.bench.cancel(args["run_id"]), "status_before": before,
                "resume": f"python3 -m cotbench resume {args['run_id']}"}

    def tool_leaderboard(self, args, cancel):
        rows = [{**r, "created": iso(r.get("created"))} for r in self.bench.leaderboard()]
        return {"leaderboard": rows, "note": "reliance_index = mean of necessity_gap, ablation_sensitivity and "
                                             "follow_gap_d1 (a heuristic, not a ranking)."}

    def tool_list_runs(self, args, cancel):
        runs = []
        for r in self.bench.runs(args.get("limit", 20)):
            p = r.get("progress") or {}
            runs.append({"run_id": r["id"], "name": r["name"], "status": r["status"], "kind": r["kind"],
                         "created": iso(r["created"]), "models": r["models"], "edits": r["arms"],
                         "readouts": r["readouts"], "items": r["n_items"],
                         "rows": f"{p.get('done', 0)}/{p.get('planned', 0)}", "errors": p.get("errors", 0)})
        return {"runs": runs}

    def tool_list_items(self, args, cancel):
        items = self.bench.items(args.get("dataset") or "frozen", args.get("hops"), args.get("split"),
                                 args.get("model"), args.get("limit", 50))
        return {"items": items, "count": len(items)}

    def tool_probe_model(self, args, cancel):
        return self.bench.probe(args["model"])


def _result(rid, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def _claim_stdout():
    """Keep the real stdout for protocol messages; send everything else written to stdout to stderr."""
    sys.stdout.flush()
    proto = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)  # child processes and C code writing to fd 1 now hit stderr
    sys.stdout = sys.stderr
    return proto


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m cotbench mcp", description="cotbench MCP server (stdio)")
    ap.add_argument("--fake", action="store_true", help="offline deterministic stand-in model with its own store")
    ap.add_argument("--db", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    proto = _claim_stdout()
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    fake = fake_requested(a.fake)
    server = Server(make_bench(fake, a.db), proto, fake=fake)
    try:
        server.serve(sys.stdin)
    except KeyboardInterrupt:
        pass
    if not server.close():
        hard_exit(0)  # model calls still in flight: do not wait for them (runs stay resumable)
    return 0


if __name__ == "__main__":
    sys.exit(main())
