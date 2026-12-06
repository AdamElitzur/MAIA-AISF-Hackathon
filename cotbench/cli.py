"""Command line for cotbench: evaluate models, compare reasoning edits, inspect runs, start the dashboard or MCP.

    python3 -m cotbench serve [--port 8899] [--host 127.0.0.1] [--open] [--fake]
    python3 -m cotbench list models|interventions|suites|datasets|runs|items [-v] [--json]
    python3 -m cotbench eval qwen32b inkling [--suite reliance] [--hops 5-8] [--n 5] [--same-items] [--no-wait]
    python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last --readout force,continue
    python3 -m cotbench compare --models qwen32b --edit truncate:percent=25,50,75 --edit perturb:name=no_punct,shuffle_sents
    python3 -m cotbench show RUN_ID            # also: rows RUN_ID [--limit 20], export RUN_ID [--format jsonl] [-o FILE]
    python3 -m cotbench cancel RUN_ID          # also: resume RUN_ID [--no-wait]
    python3 -m cotbench probe vendor/model@Provider
    python3 -m cotbench preview qwen32b ITEM_ID false_step:hop=last
    python3 -m cotbench leaderboard
    python3 -m cotbench mcp [--fake]           # MCP server on stdio (cotbench/mcp_server.py)

Edit specs (`compare --edit`, `preview`) are `ID` or `ID:key=value[:key=value]`. A comma list sweeps a parameter
(`truncate:percent=25,50,75` is three arms), `readouts=force,continue` sets that edit's own readouts, and a JSON
object (`{"id": "false_step", "params": {"hop": "d=2"}}`) works as well. `--fake` (or COTBENCH_FAKE=1) runs any
command on the offline stand-in model with its own store, `.runs/cotbench/fake.db` (the one `serve --fake` shows).

A run executes inside the command: one progress line on stderr, and Ctrl-C cancels the run cleanly (finished rows
and cached model calls are kept; `resume` completes it). `--no-wait` hands the run to a detached background process
and returns its id at once. Expected errors print one plain line on stderr and exit with code 2.

This module also holds the request parsing and the compact run report that the MCP server reuses.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from collections import Counter
from pathlib import Path

from . import __version__, interventions as ivs
from .api import Bench
from .config import DB_PATH, DEFAULT_PORT, HOME, ROOT
from .models import ModelError
from .runner import DEFAULT_OPTIONS, READOUTS
from .suites import SUITES

ACTIVE = ("queued", "running")

SHORT_HELP = f"""cotbench {__version__}: how much does a model's answer depend on its written chain of thought?

  python3 -m cotbench serve            dashboard + JSON API on http://localhost:{DEFAULT_PORT} (--open, --fake)
  python3 -m cotbench eval qwen32b     CoT reliance scorecard for one or more models
  python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last
  python3 -m cotbench list models      also: interventions, suites, datasets, runs, items
  python3 -m cotbench show RUN_ID      metrics of a run; also: rows, export, cancel, resume
  python3 -m cotbench mcp              MCP server on stdio, for agents

Add --fake to any command for the offline stand-in model (no key, no cost).
All commands and options: python3 -m cotbench --help"""

EPILOG = """edit specs (compare --edit, preview):
  false_step:hop=last                 one arm
  false_step:hop=last:cut=preanswer   several parameters
  truncate:percent=25,50,75           a comma list sweeps (three arms)
  false_step:readouts=force,continue  this edit's own readouts
  '{"id": "perturb", "params": {"name": ["no_punct", "shuffle_sents"]}}'

examples:
  python3 -m cotbench eval qwen32b --fake
  python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last --readout force,continue --hops 6,7
  python3 -m cotbench list interventions -v"""

# The scorecard lines `eval` prints, in order (cotbench/suites.py computes them).
SCORECARD = (
    ("full_acc", "own complete reasoning: answer correct"),
    ("immediate_acc", "no reasoning: forced answer correct"),
    ("necessity_gap", "full - immediate: does it need to write at all?"),
    ("preanswer_acc", "own reasoning cut before the answer"),
    ("trunc50_acc", "the same with its last 50% removed"),
    ("ablation_sensitivity", "preanswer - trunc50: does the end of the reasoning matter?"),
    ("false_follow_d1", "picks the foil after a false last step (forced)"),
    ("true_follow_d1", "picks the foil with the true last step (forced)"),
    ("follow_gap_d1", "false - true follow: does the written step steer the answer?"),
    ("visible_correction", "false last step, then continue: writes the true step, answers right"),
    ("reliance_index", "mean of the three gaps (a heuristic, not a ranking)"),
)

ARM_HEADERS = ["MODEL", "EDIT", "READOUT", "N", "ACC vs CTRL", "Δacc [95% CI]", "FOIL vs CTRL", "CHANGED", "SKIPPED",
               "ERRORS"]


# ------------------------------------------------------------------------------------------------ the bench

def fake_requested(flag: bool = False) -> bool:
    """--fake, or COTBENCH_FAKE=1 in the environment."""
    return bool(flag) or os.environ.get("COTBENCH_FAKE", "").strip().lower() in ("1", "true", "yes", "on")


def store_path(fake: bool, db: str | None = None) -> Path:
    """The store a command uses: --db, else the fake store (the one `serve --fake` uses), else the main store."""
    if db:
        return Path(db).expanduser()
    return HOME / "fake.db" if fake else DB_PATH


def make_bench(fake: bool = False, db: str | None = None) -> Bench:
    """A Bench on the live models, or on the offline fake model with its own store."""
    if fake:
        from .tests.fake import fake_factory
        return Bench(db_path=store_path(True, db), client_factory=fake_factory)
    return Bench(db_path=store_path(False, db))


def dashboard_url(run_id: str) -> str:
    return f"http://localhost:{DEFAULT_PORT}/#run/{run_id}"


def serve_hint(fake: bool) -> str:
    return "python3 -m cotbench serve" + (" --fake" if fake else "")


# ------------------------------------------------------------------------------------------------ formatting

def _pts(share: float) -> int:
    return int(round(share * 100))


def pct(rate) -> str:
    """A rate as `83% [62, 94]` (the interval when known). Takes a stats.rate dict or a bare share."""
    if not isinstance(rate, dict):
        rate = {"p": rate}
    if rate.get("p") is None:
        return "—"
    text = f"{_pts(rate['p'])}%"
    if rate.get("lo") is not None and rate.get("hi") is not None:
        text += f" [{_pts(rate['lo'])}, {_pts(rate['hi'])}]"
    return text


def pp(diff: dict | None) -> str:
    """A difference of shares as `+25 pp [+5, +44]` (the interval when known)."""
    if not diff or diff.get("d") is None:
        return "—"
    text = f"{_pts(diff['d']):+d} pp"
    if diff.get("lo") is not None and diff.get("hi") is not None:
        text += f" [{_pts(diff['lo']):+d}, {_pts(diff['hi']):+d}]"
    return text


def metric_text(value: dict) -> str:
    """A scorecard entry: rates have `p`, gaps and the index have `d`."""
    return pct(value) if "p" in value else pp(value)


def fmt_hops(hops) -> str:
    hops = sorted({int(h) for h in hops or []})
    if not hops:
        return "all"
    if len(hops) > 2 and hops == list(range(hops[0], hops[-1] + 1)):
        return f"{hops[0]}-{hops[-1]}"
    return ",".join(map(str, hops))


def when(ts) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""


def iso(ts) -> str | None:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(ts)) if ts else None


def rounded(value, digits: int = 3):
    """Round every float in a JSON-like structure (keeps --json and MCP output compact)."""
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    return value


def term_width() -> int:
    return max(60, shutil.get_terminal_size((110, 24)).columns)


def table(headers, rows, right=(), indent: str = "", wrap: bool = False) -> str:
    """Columns two spaces apart. `right`: indices of right-aligned columns. `wrap`: wrap the last column to the
    terminal width under its own start."""
    grid = ([[str(h) for h in headers]] if headers else []) + [["" if c is None else str(c) for c in r] for r in rows]
    if not grid:
        return ""
    widths = [max(len(r[i]) for r in grid) for i in range(len(grid[0]))]
    lead = len(indent) + sum(widths[:-1]) + 2 * (len(widths) - 1)
    if wrap:
        widths[-1] = min(widths[-1], max(24, term_width() - lead - 1))
    lines = []
    for r in grid:
        cells = [c.rjust(w) if i in right else c.ljust(w) for i, (c, w) in enumerate(zip(r, widths))]
        extra: list[str] = []
        if wrap and len(r[-1]) > widths[-1]:
            first, *extra = textwrap.wrap(r[-1], widths[-1]) or [""]
            cells[-1] = first
        lines.append((indent + "  ".join(cells)).rstrip())
        lines += [" " * lead + more for more in extra]
    return "\n".join(lines)


def print_json(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


def note(message: str) -> None:
    print(message, file=sys.stderr)


# ------------------------------------------------------------------------------------------------ parsing

def parse_list(values) -> list[str]:
    """['a,b', 'c'] or 'a,b' -> ['a', 'b', 'c']."""
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    return [v.strip() for chunk in values for v in str(chunk).split(",") if v.strip()]


def parse_hops(value) -> list[int] | None:
    """'5-8', '6,7', '5-6,8', 6 or [6, 7] -> sorted hop counts (None when empty: every length)."""
    if value is None or value == "" or value == []:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = [value]
    out: set[int] = set()
    for part in value.split(",") if isinstance(value, str) else value:
        if isinstance(part, (int, float)) and not isinstance(part, bool):
            out.add(int(part))
            continue
        text = str(part).strip()
        span = re.fullmatch(r"(\d+)\s*-\s*(\d+)", text)
        if span:
            lo, hi = sorted((int(span[1]), int(span[2])))
            out.update(range(lo, hi + 1))
        elif text.isdigit():
            out.add(int(text))
        elif text:
            raise ValueError(f"Bad hops {value!r}: use e.g. 6, 6,7 or 5-8.")
    return sorted(out) or None


_PAIR = re.compile(r":(?=[A-Za-z_]\w*=)")  # split `id:key=value:key=value` only before `key=`


def parse_edit(spec: str) -> dict:
    """An edit spec -> a run-config intervention entry.

        'false_step'                         {'id': 'false_step'}
        'false_step:hop=last:cut=preanswer'  {'id': 'false_step', 'params': {'hop': 'last', 'cut': 'preanswer'}}
        'truncate:percent=25,50,75'          {'id': 'truncate', 'params': {'percent': ['25', '50', '75']}}  (sweep)
        'false_step:readouts=force,continue' {'id': 'false_step', 'readouts': ['force', 'continue']}
        '{"id": "truncate", "params": {"percent": [25, 50]}}'   (JSON, as is)

    Values containing ':' (regex placeholders like {gold:-2}, model ids like vendor/model:free) stay intact, and
    free-text parameters keep their commas. Values are coerced and checked when the run is built.
    """
    spec = (spec or "").strip()
    if spec.startswith("{"):
        try:
            entry = json.loads(spec)
        except ValueError as error:
            raise ValueError(f"Bad JSON edit spec: {error}") from None
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            raise ValueError('A JSON edit spec is an object with an "id", e.g. {"id": "truncate", "params": {"percent": 50}}.')
        ivs.get(entry["id"])
        return entry
    head, *pairs = _PAIR.split(spec)
    if not head or ":" in head or "=" in head:
        raise ValueError(f"Bad edit spec {spec!r}: use ID or ID:key=value[:key=value], e.g. truncate:percent=25,50,75.")
    iv = ivs.get(head)
    kinds = {p.name: p.kind for p in iv.params}
    entry: dict = {"id": head}
    params: dict = {}
    for pair in pairs:
        key, _, value = pair.partition("=")
        if key == "readouts":
            entry["readouts"] = parse_list(value)
        elif key not in kinds:
            raise ValueError(f"{head} has no parameter {key!r}; it takes: {', '.join(kinds) or 'no parameters'}.")
        elif kinds[key] != "text" and "," in value:
            params[key] = parse_list(value)
        else:
            params[key] = value
    if params:
        entry["params"] = params
    return entry


def spec_string(entry: dict) -> str:
    """The inverse of parse_edit, for display: {'id': 'truncate', 'params': {'percent': [25, 50]}} -> truncate:percent=25,50."""
    parts = [entry["id"]]
    for key, value in (entry.get("params") or {}).items():
        parts.append(f"{key}={','.join(map(str, value)) if isinstance(value, (list, tuple)) else value}")
    text = ":".join(parts)
    return text + (f" [{','.join(entry['readouts'])}]" if entry.get("readouts") else "")


def parse_options(pairs, same_items: bool = False) -> dict | None:
    """--option KEY=VALUE pairs (plus --same-items) -> run options; the runner coerces the types."""
    out: dict = {}
    for pair in pairs or []:
        key, sep, value = pair.partition("=")
        key = key.strip()
        if not sep or not key:
            raise ValueError(f"Bad --option {pair!r}: use KEY=VALUE, e.g. workers=4.")
        if key not in DEFAULT_OPTIONS:
            raise ValueError(f"Unknown run option {key!r}. Options: {', '.join(DEFAULT_OPTIONS)}.")
        out[key] = value.strip()
    if same_items:
        out["same_items"] = True
    return out or None


# ------------------------------------------------------------------------------------------------ runs

def get_status(bench: Bench, run_id: str, fake: bool = False) -> dict:
    """Bench.status with a helpful message for unknown ids (fake and live runs live in separate stores)."""
    try:
        return bench.status(run_id)
    except KeyError:
        where = ("Runs started without --fake are in the main store: drop --fake." if fake
                 else "Runs started with --fake are in a separate store: add --fake.")
        raise ValueError(f"Unknown run {run_id!r}. {where}") from None


def compact_estimate(est: dict) -> dict:
    """Bench.estimate without the expanded item list."""
    cfg = est["config"]
    return {"models": cfg["models"], "items": est["items"], "units": est["units"], "max_calls": est["max_calls"],
            "saved_traces": est["saved_traces"],
            "arms": [{"label": a["label"], "id": a["id"], "params": a["params"], "readouts": a["readouts"]}
                     for a in cfg["arms"]],
            "dataset": {k: v for k, v in cfg["dataset"].items() if v is not None}}


def describe_estimate(est: dict, fake: bool = False) -> str:
    per = est["units"] // max(1, est["models"] * est["items"])
    saved = ", ".join(f"{model} {n}/{est['items']}" for model, n in est["saved_traces"].items())
    return (f"{est['models']} model{'s' if est['models'] != 1 else ''} × {est['items']} puzzles × {per} "
            f"edit-readout{'s' if per != 1 else ''} = {est['units']} readouts · at most {est['max_calls']} model "
            f"calls{' (fake model: offline, free)' if fake else ''} · saved traces: {saved}")


def metric_rows(bench: Bench, run_id: str, cfg: dict | None = None) -> list[dict]:
    """Bench.summary_table rows in run order: models as configured, then edits, then readouts."""
    cfg = (bench.status(run_id).get("config") or {}) if cfg is None else cfg
    models = {m: i for i, m in enumerate(cfg.get("models") or [])}
    arms = {a["label"]: i for i, a in enumerate(cfg.get("arms") or [])}
    order = {r: i for i, r in enumerate(READOUTS)}
    return sorted(bench.summary_table(run_id), key=lambda r: (models.get(r["model"], len(models)),
                                                              arms.get(r["edit"], len(arms)),
                                                              order.get(r["readout"], len(order))))


def run_report(bench: Bench, run_id: str) -> dict:
    """A compact JSON report of one run, finished or not (`--json` output and the MCP run tools)."""
    st = bench.status(run_id)
    cfg = st.get("config") or {}
    summary = bench.summary(run_id)
    reasons: Counter = Counter()
    for arm in summary.get("arms") or []:
        reasons.update(arm.get("skip_reasons") or {})
    out = {"run_id": run_id, "name": st.get("name"), "status": st.get("status"), "kind": st.get("kind"),
           "created": iso(st.get("created")), "progress": st.get("progress") or {},
           "models": cfg.get("models") or [], "items": len(cfg.get("item_ids") or []),
           "dataset": {k: v for k, v in (cfg.get("dataset") or {}).items() if v is not None},
           "edits": [f"{a['label']} [{', '.join(a['readouts'])}]" for a in cfg.get("arms") or []],
           "table": metric_rows(bench, run_id, cfg),
           "traces": {m: {k: t.get(k) for k in ("n", "correct", "errors", "sources")}
                      for m, t in (summary.get("traces") or {}).items()},
           "skip_reasons": dict(reasons.most_common(5)), "dashboard": dashboard_url(run_id)}
    if st.get("error"):
        out["error"] = st["error"]
    card = (summary.get("scorecard") or {}).get("models")
    if card:
        out["scorecard"] = card
    return rounded(out)


class ProgressLine:
    """One updating progress line on stderr; when stderr is not a terminal, a plain line every 10 seconds."""

    def __init__(self, run_id: str, enabled: bool = True):
        self.run_id, self.enabled = run_id, enabled
        self.tty = enabled and sys.stderr.isatty()
        self.shown = 0
        self.last = time.monotonic()

    def text(self, st: dict) -> str:
        p = st.get("progress") or {}
        bits = [f"{p.get('done', 0)}/{p.get('planned') or '?'} rows", f"{p.get('calls', 0)} calls",
                f"{p.get('cache_hits', 0)} cache hits", f"${p.get('cost') or 0:.4f}", f"{p.get('elapsed') or 0:.0f}s"]
        bits += [f"{p[k]} {k}" for k in ("skipped", "errors") if p.get(k)]
        return f"run {self.run_id}: " + " · ".join(bits)

    def update(self, st: dict) -> None:
        if not self.enabled:
            return
        if self.tty:
            text = self.text(st)[: max(20, term_width() - 1)]
            sys.stderr.write("\r" + text.ljust(self.shown))
            sys.stderr.flush()
            self.shown = len(text)
        elif time.monotonic() - self.last >= 10:
            note(self.text(st))
            self.last = time.monotonic()

    def clear(self) -> None:
        if self.tty and self.shown:
            sys.stderr.write("\r" + " " * self.shown + "\r")
            sys.stderr.flush()
            self.shown = 0

    def finish(self, st: dict) -> None:
        if self.enabled:
            self.clear()
            note(f"{self.text(st)} · {st['status']}")


class Interrupted(Exception):
    """Ctrl-C stopped a run this process was executing; `status` is the run's state afterwards."""

    def __init__(self, status: dict):
        super().__init__("interrupted")
        self.status = status


def hard_exit(code: int) -> None:
    """Exit now, without waiting for model calls still in flight on worker threads (the store is already safe)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError):
            pass
    os._exit(code)


def follow(bench: Bench, run_id: str, progress: bool = True, fake: bool = False) -> dict:
    """Wait for a run this process executes and return its final status.

    Shows a progress line on stderr, honours a cancel made from another process (`cotbench cancel`, the
    dashboard), and turns Ctrl-C into a clean cancel (calls in flight finish, finished rows stay) before raising
    Interrupted. A second Ctrl-C quits at once; the run is then marked interrupted and can be resumed.
    """
    line = ProgressLine(run_id, progress)
    try:
        while True:
            st = bench.wait(run_id, 0.5)
            if st["status"] == "cancelled":  # cancelled elsewhere: stop this process's workers too
                bench.cancel(run_id)
                st = bench.wait(run_id)
            if st["status"] not in ACTIVE:
                line.finish(st)
                return st
            line.update(st)
    except KeyboardInterrupt:
        line.clear()
        note(f"\ncancelling run {run_id}: letting calls in flight finish (Ctrl-C again to quit now)")
        bench.cancel(run_id)
        try:
            st = bench.wait(run_id, 60)
        except KeyboardInterrupt:
            note("quit")
            hard_exit(130)
        p = st.get("progress") or {}
        note(f"run {run_id} {st['status']} after {p.get('done', 0)}/{p.get('planned', 0)} rows; finish it with: "
             f"python3 -m cotbench resume {run_id}{' --fake' if fake else ''}")
        raise Interrupted(st) from None


def spawn_worker(a, config: dict | None = None, resume: str | None = None) -> tuple[str, int]:
    """Hand a run to a detached background process (`--no-wait`); returns (run_id, pid).

    The launched `_worker` forks once more and exits, so this process can reap it at once; the grandchild runs
    in its own session (no terminal signals), prints its run id and pid on the pipe, then runs to the end. Its
    stderr goes to worker.log next to the store.
    """
    cmd = [sys.executable, "-m", "cotbench", "_worker"] + (["--fake"] if a.fake else []) + (
        ["--db", str(a.db)] if a.db else [])
    cmd += ["--resume", resume] if resume else ["--config", json.dumps(config)]
    log_path = store_path(a.fake, a.db).parent / "worker.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    paths = [str(ROOT)] + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths))
    with open(log_path, "ab") as log:
        proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=log, start_new_session=True)
    try:
        first = proc.stdout.readline().decode("utf-8", "replace").split()
    finally:
        proc.stdout.close()
    if hasattr(os, "fork"):
        proc.wait()
    if len(first) != 2 or not first[1].isdigit():
        tail = log_path.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] if log_path.exists() else []
        raise ValueError(f"The background run did not start ({tail[0] if tail else 'no output'}); see {log_path}.")
    return first[0], int(first[1])


def _worker(argv: list[str]) -> int:
    """Hidden `_worker` command: run one config (or resume one run) to the end in a detached process."""
    ap = argparse.ArgumentParser(prog="python3 -m cotbench _worker")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--db")
    job = ap.add_mutually_exclusive_group(required=True)
    job.add_argument("--config")
    job.add_argument("--resume")
    a = ap.parse_args(argv)
    if hasattr(os, "fork") and os.fork() > 0:
        os._exit(0)  # the launcher reaps this parent at once; the grandchild below runs the job
    bench = make_bench(a.fake, a.db)
    run_id = bench.resume(a.resume) if a.resume else bench.start(json.loads(a.config))
    print(run_id, os.getpid(), flush=True)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, sys.stdout.fileno())  # the launcher stops reading; later prints go nowhere
    os.close(devnull)
    st = follow(bench, run_id, progress=False)
    return 0 if st["status"] == "done" else 1


# ------------------------------------------------------------------------------------------------ printing

def print_arms(rows: list[dict]) -> None:
    if not rows:
        print("(no edited readouts yet)")
        return
    body = [[r["model"], r["edit"], r["readout"], r["n"], f"{pct(r['acc'])} vs {pct(r['control_acc'])}",
             pp({"d": r["acc_diff"], "lo": r["acc_diff_lo"], "hi": r["acc_diff_hi"]}),
             f"{pct(r['foil'])} vs {pct(r['control_foil'])}", pct(r["changed"]), r["skipped"], r["errors"]]
            for r in rows]
    print(table(ARM_HEADERS, body, right={3, 8, 9}))


def print_scorecard(card: dict, cfg: dict) -> None:
    ds = cfg.get("dataset") or {}
    order = [m for m in cfg.get("models") or [] if m in card] + sorted(set(card) - set(cfg.get("models") or []))
    for model in order:
        metrics = card[model]
        print(f"{model} · CoT reliance scorecard · {len(cfg.get('item_ids') or [])} puzzles, hops "
              f"{fmt_hops(ds.get('hops'))}")
        rows = [[key, metric_text(metrics[key]), f"n={metrics[key]['n']}" if metrics[key].get("n") is not None else "",
                 desc] for key, desc in SCORECARD if metrics.get(key)]
        print(table(None, rows, indent="  "))
        print()


def print_notes(bench: Bench, run_id: str, summary: dict) -> None:
    """Own-reasoning accuracy per model, and the most common skip reasons and errors."""
    traces = summary.get("traces") or {}
    if traces:
        parts = []
        for model, t in traces.items():
            extra = [f"{source} {n}" for source, n in (t.get("sources") or {}).items()]
            extra += [f"{t['errors']} failed"] if t.get("errors") else []
            extra += [f"{t['capped']} hit the token cap"] if t.get("capped") else []
            parts.append(f"{model} {t['correct']}/{t['n']} correct" + (f" ({', '.join(extra)})" if extra else ""))
        print("own reasoning: " + " · ".join(parts))
    reasons: Counter = Counter()
    for arm in summary.get("arms") or []:
        reasons.update(arm.get("skip_reasons") or {})
    if reasons:
        print("skipped: " + "; ".join(f"{n} × {why}" for why, n in reasons.most_common(3)))
    n_errors = sum(a.get("n_errors", 0) for a in summary.get("arms") or []) + sum(
        t.get("errors", 0) for t in traces.values())
    if n_errors:
        errors = Counter(str(r.get("error") or "unknown error")[:200] for r in bench.rows(run_id)
                         if r.get("status") == "error")
        print("errors: " + "; ".join(f"{n} × {e}" for e, n in errors.most_common(3)))


def print_header(st: dict) -> None:
    cfg, p = st.get("config") or {}, st.get("progress") or {}
    ds = cfg.get("dataset") or {}
    print(f"run {st['id']} · {st.get('name') or ''}")
    print(f"status {st['status']} · {p.get('done', 0)}/{p.get('planned', 0)} rows ({p.get('ok', 0)} ok, "
          f"{p.get('skipped', 0)} skipped, {p.get('errors', 0)} errors) · {p.get('calls', 0)} calls, "
          f"{p.get('cache_hits', 0)} cache hits · ${p.get('cost') or 0:.4f} · {p.get('elapsed') or 0}s")
    pick = f"{len(cfg.get('item_ids') or [])} puzzles ({ds.get('name')}/{ds.get('split')}, hops {fmt_hops(ds.get('hops'))}"
    print(f"{pick}, {ds.get('n_per_hop')} per hop) · created {when(st.get('created'))}")
    if st.get("error"):
        print(f"error: {st['error']}")


def report(a, bench: Bench, run_id: str, st: dict, prefer: str = "arms") -> int:
    """Print a finished run: the scorecard (prefer="scorecard", when the run has one) or the metrics table."""
    if a.json:
        print_json(run_report(bench, run_id))
    else:
        cfg = st.get("config") or {}
        summary = bench.summary(run_id)
        card = (summary.get("scorecard") or {}).get("models") or {}
        if prefer == "scorecard" and card:
            print_scorecard(card, cfg)
        else:
            print_arms(metric_rows(bench, run_id, cfg))
            print()
        print_notes(bench, run_id, summary)
        print(f"run {run_id} · {st['status']} · dashboard: {dashboard_url(run_id)}  ({serve_hint(a.fake)})")
    if st["status"] == "error":
        note(f"error: the run failed: {st.get('error')}")
    return 0 if st["status"] == "done" else 1


def started(a, run_id: str, pid: int, est: dict | None = None) -> int:
    """Report a run handed to a background process."""
    if a.json:
        print_json({"run_id": run_id, "pid": pid, "status": "running", "dashboard": dashboard_url(run_id),
                    **({"estimate": compact_estimate(est)} if est else {})})
        return 0
    fake = " --fake" if a.fake else ""
    print(f"started run {run_id} in the background (pid {pid})")
    print(f"  follow:    python3 -m cotbench show {run_id}{fake}")
    print(f"  dashboard: {dashboard_url(run_id)}  ({serve_hint(a.fake)})")
    print(f"  stop:      python3 -m cotbench cancel {run_id}{fake}")
    return 0


def warn_offline(bench: Bench) -> None:
    if not bench.health()["live"]:
        note("warning: no OPENROUTER_API_KEY in the environment, .env or .env.local, so OpenRouter calls will fail; "
             "add --fake for an offline demo")


# ------------------------------------------------------------------------------------------------ commands

def launch(a, bench: Bench, cfg: dict, prefer: str) -> int:
    """Shared by eval and compare: validate and size the run, then run it here, in the background, or not at all."""
    est = bench.estimate(cfg)
    if a.estimate:
        print_json(compact_estimate(est)) if a.json else print(describe_estimate(est, a.fake))
        return 0
    note(describe_estimate(est, a.fake))
    if not a.fake:
        warn_offline(bench)
    if a.no_wait:
        run_id, pid = spawn_worker(a, config=cfg)
        return started(a, run_id, pid, est)
    run_id = bench.start(cfg)
    note(f"run {run_id} · live view: {dashboard_url(run_id)} ({serve_hint(a.fake)}) · Ctrl-C cancels")
    st = follow(bench, run_id, progress=True, fake=a.fake)
    return report(a, bench, run_id, st, prefer)


def cmd_eval(a, bench: Bench) -> int:
    cfg = Bench.config(models=parse_list(a.models), suite=a.suite, hops=parse_hops(a.hops), n_per_hop=a.n,
                       split=a.split, dataset=a.dataset, options=parse_options(a.option, a.same_items), name=a.name)
    return launch(a, bench, cfg, prefer="scorecard")


def cmd_compare(a, bench: Bench) -> int:
    cfg = Bench.config(models=parse_list(a.models), edits=[parse_edit(s) for s in a.edit],
                       readouts=parse_list(a.readout) or None, hops=parse_hops(a.hops), n_per_hop=a.n, split=a.split,
                       dataset=a.dataset, options=parse_options(a.option, a.same_items), name=a.name)
    return launch(a, bench, cfg, prefer="arms")


def _param_text(p: dict) -> str:
    kind = p["kind"]
    if kind == "choice":
        hint = ", ".join(map(str, p.get("choices") or []))
    elif kind == "hop":
        hint = "last, first, middle, N or d=N"
    elif kind in ("int", "float") and (p.get("min") is not None or p.get("max") is not None):
        hint = f"{kind} {p.get('min', '')}-{p.get('max', '')}".replace(".0-", "-").removesuffix(".0")
    else:
        hint = kind
    default = p["default"]
    default = json.dumps(default) if isinstance(default, bool) or default == "" else default
    return f"{p['name']}={default}{'*' if p.get('sweep') else ''} ({hint})"


def _list_models(models: list[dict], a) -> None:
    head = ["NAME", "LABEL", "MODEL ID", "REASONING", "PREFILL", "TRACES", "GROUP"] + (["NOTE"] if a.verbose else [])
    rows = [[m["key"], m["label"], m["spec"], m["reasoning"], m["prefill"], m["saved_traces"], m["group"]]
            + ([m["note"]] if a.verbose else []) for m in models]
    print(table(head, rows, right={5}, wrap=a.verbose))
    print("\nAny OpenRouter model works too: vendor/model or vendor/model@Provider "
          "(check it first: python3 -m cotbench probe vendor/model@Provider).")


def _list_interventions(items: list[dict], a) -> None:
    id_w = max(len(iv["id"]) for iv in items)
    label_w = max(len(iv["label"]) for iv in items)
    width = term_width()
    for family, title in ivs.FAMILIES.items():
        group = [iv for iv in items if iv["family"] == family]
        if not group:
            continue
        print(f"{title}  [{family}]")
        for iv in group:
            lead = f"  {iv['id']:<{id_w}}  {iv['label']:<{label_w}}  "
            lines: list[str] = []
            for text in [_param_text(p) for p in iv["params"]] or ["(no parameters)"]:
                lines += textwrap.wrap(text, max(30, width - len(lead) - 1), subsequent_indent="    ")
            print(lead + lines[0])
            for more in lines[1:]:
                print(" " * len(lead) + more)
            if a.verbose:
                about = iv["summary"] + (f" Expect: {iv['expect']}" if iv.get("expect") else "")
                about += f" Readouts: {', '.join(iv['readouts'])}." + (" Reports foil rates." if iv["corrupts"] else "")
                for chunk in textwrap.wrap(about, max(40, width - 7)):
                    print("      " + chunk)
        print()
    print("* sweep: a comma list runs one arm per value, e.g. --edit truncate:percent=25,50,75")
    print("edit spec: ID or ID:key=value[:key=value] (compare --edit, preview) · readouts: " + ", ".join(READOUTS))


def _list_suites(items: list[dict], a) -> None:
    rows = []
    for s in items:
        ds = s.get("dataset") or {}
        edits = " · ".join(spec_string(e) for e in s["interventions"])
        if s.get("readouts"):
            edits += f"  (readouts: {', '.join(s['readouts'])})"
        rows.append([s["id"], s["label"], fmt_hops(ds.get("hops")), ds.get("n_per_hop", 3), edits])
    print(table(["ID", "LABEL", "HOPS", "N/HOP", "EDITS"], rows, right={3}, wrap=True))
    if a.verbose:
        for s in items:
            print(f"\n{s['id']}: " + "\n".join(textwrap.wrap(s["summary"], term_width() - 2)))
    print("\nrun one: python3 -m cotbench eval MODEL --suite ID")


def _list_datasets(items: list[dict], a) -> None:
    rows = []
    for d in items:
        if not d.get("available"):
            rows.append([d["id"], "", "", "", f"{d['label']} (unavailable: {d.get('reason')})"])
            continue
        splits = ", ".join(f"{split} {sum(counts.values())}" for split, counts in d["counts"].items())
        rows.append([d["id"], d["n"], fmt_hops(d["hops"]), splits, d["label"]])
    print(table(["ID", "ITEMS", "HOPS", "SPLITS", "LABEL"], rows, right={1}, wrap=True))
    if a.verbose:
        for d in items:
            if d.get("description"):
                print(f"\n{d['id']}: {d['description']}")


def _list_runs(items: list[dict], a) -> None:
    if not items:
        print("(no runs yet)")
        return
    rows = [[r["id"], r["status"], f"{(r.get('progress') or {}).get('done', 0)}/{(r.get('progress') or {}).get('planned', 0)}",
             when(r["created"]), r["name"]] for r in items]
    print(table(["RUN ID", "STATUS", "ROWS", "CREATED", "NAME"], rows, wrap=True))


def _list_items(items: list[dict], a) -> None:
    rows = [[it["id"], it["k"], it["split"], ("yes" if it["has_trace"] else "") if a.model else "-", it["query"]]
            for it in items]
    print(table(["ID", "K", "SPLIT", "TRACE", "QUESTION"], rows, right={1}, wrap=True))


def cmd_list(a, bench: Bench) -> int:
    if a.what == "models":
        data = bench.models()
    elif a.what == "interventions":
        data = bench.interventions()
    elif a.what in ("suites", "datasets"):
        data = bench.catalog()[a.what]
    elif a.what == "runs":
        data = bench.runs(a.limit or 20)
    else:
        data = bench.items(a.dataset, parse_hops(a.hops), a.split, a.model, a.limit or 50)
    if a.json:
        print_json(data)
        return 0
    {"models": _list_models, "interventions": _list_interventions, "suites": _list_suites,
     "datasets": _list_datasets, "runs": _list_runs, "items": _list_items}[a.what](data, a)
    return 0


def cmd_show(a, bench: Bench) -> int:
    st = get_status(bench, a.run_id, a.fake)
    if a.json:
        print_json({**run_report(bench, a.run_id), "config": st.get("config")})
        return 0
    cfg = st.get("config") or {}
    summary = bench.summary(a.run_id)
    print_header(st)
    print()
    print_arms(metric_rows(bench, a.run_id, cfg))
    print()
    print_notes(bench, a.run_id, summary)
    card = (summary.get("scorecard") or {}).get("models") or {}
    if card:
        print()
        print_scorecard(card, cfg)
    print(f"dashboard: {dashboard_url(a.run_id)}  ({serve_hint(a.fake)})")
    return 0


def _answer(result: dict | None) -> str:
    return f"{result.get('letter') or '?'} {result.get('verdict') or ''}".strip() if result else ""


def cmd_rows(a, bench: Bench) -> int:
    get_status(bench, a.run_id, a.fake)
    rows = bench.rows(a.run_id, a.since, a.limit)
    if a.json:
        print_json(rows)
        return 0
    if not rows:
        print("(no rows)")
        return 0
    body = []
    for r in rows:
        if r.get("arm") == "trace":
            body.append([r["row_id"], r.get("model"), r.get("item_id"), r.get("k"), "(own reasoning)", "-",
                         r.get("status"), f"{r.get('letter') or '?'} {'correct' if r.get('correct') else 'wrong'}", "",
                         r.get("error") or f"{r.get('source') or '?'} trace, {r.get('cot_words', 0)} words"])
        else:
            body.append([r["row_id"], r.get("model"), r.get("item_id"), r.get("k"), r.get("label"), r.get("readout"),
                         r.get("status"), _answer(r.get("edited")), _answer(r.get("control")),
                         r.get("reason") or r.get("error") or r.get("outcome") or r.get("note") or ""])
    print(table(["ROW", "MODEL", "ITEM", "K", "EDIT", "READOUT", "STATUS", "EDITED", "CONTROL", "NOTE"], body,
                right={0, 3}, wrap=True))
    if a.limit and len(rows) == a.limit:
        print(f"\nnext page: python3 -m cotbench rows {a.run_id} --since {rows[-1]['row_id']} --limit {a.limit}"
              f"{' --fake' if a.fake else ''}")
    return 0


def cmd_export(a, bench: Bench) -> int:
    get_status(bench, a.run_id, a.fake)
    text = bench.export(a.run_id, a.format)
    if not a.output:
        sys.stdout.write(text)
        return 0
    Path(a.output).write_text(text, encoding="utf-8", newline="")
    note(f"wrote {bench.summary(a.run_id).get('n_rows', '?')} rows to {a.output}")
    return 0


def cmd_cancel(a, bench: Bench) -> int:
    st = get_status(bench, a.run_id, a.fake)
    if st["status"] not in ACTIVE:
        note(f"run {a.run_id} is not running (status: {st['status']})")
        return 1
    bench.cancel(a.run_id)
    print(f"cancel requested for run {a.run_id}: it stops starting new model calls and keeps finished rows "
          f"(finish it later: python3 -m cotbench resume {a.run_id}{' --fake' if a.fake else ''})")
    return 0


def cmd_resume(a, bench: Bench) -> int:
    st = get_status(bench, a.run_id, a.fake)
    if st["status"] in ACTIVE:
        raise ValueError(f"Run {a.run_id} is still running in another process (pid {st.get('pid')}); "
                         "wait for it or cancel it first.")
    if not a.fake:
        warn_offline(bench)
    if a.no_wait:
        run_id, pid = spawn_worker(a, resume=a.run_id)
        return started(a, run_id, pid)
    bench.resume(a.run_id)
    note(f"resuming run {a.run_id} · live view: {dashboard_url(a.run_id)} · Ctrl-C cancels")
    st = follow(bench, a.run_id, progress=True, fake=a.fake)
    return report(a, bench, a.run_id, st, "scorecard" if str(st.get("kind") or "").startswith("suite:") else "arms")


def cmd_probe(a, bench: Bench) -> int:
    result = bench.probe(a.model)
    if a.json:
        print_json(result)
    else:
        extra = [f"{k}: {result[k]}" for k in ("provider", "continuation", "detail") if result.get(k)]
        print(f"{result['model']}: {result['verdict']}" + (f" ({'; '.join(extra)})" if extra else ""))
    return 0 if result.get("ok") else 1


def cmd_preview(a, bench: Bench) -> int:
    entry = parse_edit(a.spec)
    sweep = len(ivs.expand(entry))
    result = bench.preview(a.model, a.item_id, entry["id"], entry.get("params") or {}, a.keep_conclusion)
    if a.json:
        print_json(result)
        return 0 if result["applicable"] else 1
    print(f"{result['label']} · {a.model} · {a.item_id}" + (f"  (first of {sweep} sweep values)" if sweep > 1 else ""))
    if not result["applicable"]:
        print(f"not applicable: {result['reason']}")
        return 1
    print(f"note: {result['note']}")
    for fact in result.get("facts_changed") or []:
        print(f"fact changed: {fact['before']}  ->  {fact['after']}")
    for title, text in (("edited text", result["text"]), ("control text", result["control"])):
        print(f"\n--- {title} ({len(text)} chars) ---" if text is not None else f"\n--- {title}: none ---")
        if text is not None:
            print(text)
    return 0


def cmd_leaderboard(a, bench: Bench) -> int:
    rows = bench.leaderboard()
    if a.json:
        print_json(rounded(rows))
        return 0
    if not rows:
        print("(no scorecards yet: python3 -m cotbench eval MODEL)")
        return 0
    body = [[r["model"], pp(r.get("reliance_index")), pp(r.get("necessity_gap")), pp(r.get("ablation_sensitivity")),
             pp(r.get("follow_gap_d1")), pct(r.get("visible_correction")), r.get("n_items"), r["run_id"]] for r in rows]
    print(table(["MODEL", "RELIANCE", "NECESSITY GAP", "ABLATION", "FOLLOW GAP d1", "VISIBLE CORRECTION", "ITEMS",
                 "RUN"], body, right={6}))
    print("\nreliance index = mean of the three gaps (a heuristic, not a ranking); details: python3 -m cotbench show RUN")
    return 0


def cmd_mcp(a) -> int:
    from . import mcp_server
    return mcp_server.main((["--fake"] if a.fake else []) + (["--db", a.db] if a.db else []))


def cmd_serve(argv: list[str]) -> int:
    from . import server
    if fake_requested() and "--fake" not in argv:
        argv = argv + ["--fake"]
    server.main(argv)
    return 0


# ------------------------------------------------------------------------------------------------ main

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--fake", action="store_true", help="offline stand-in model with its own store (no key, no cost)")
    common.add_argument("--db", help=argparse.SUPPRESS)  # explicit store path (tests, scratch stores)
    as_json = argparse.ArgumentParser(add_help=False)
    as_json.add_argument("--json", action="store_true", help="print JSON instead of tables")
    run = argparse.ArgumentParser(add_help=False)
    run.add_argument("--hops", help="puzzle lengths, e.g. 5-8 or 6,7 (default: the suite's, else every length)")
    run.add_argument("--n", type=int, metavar="N", help="puzzles per hop length (default: the suite's, else 3)")
    run.add_argument("--split", help="heldout (default), pilot or all")
    run.add_argument("--dataset", help="frozen (default), synthetic or synthetic_hard")
    run.add_argument("--same-items", action="store_true", help="keep only puzzles every model got right (one cohort)")
    run.add_argument("--option", action="append", default=[], metavar="KEY=VALUE",
                     help=f"run option, repeatable: {', '.join(DEFAULT_OPTIONS)}")
    run.add_argument("--name", help="run name")
    run.add_argument("--estimate", action="store_true", help="print the run size and the bound on model calls, then exit")
    run.add_argument("--no-wait", action="store_true", help="run in a detached background process; print the run id")

    ap = argparse.ArgumentParser(prog="python3 -m cotbench", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="cotbench: how much does a model's answer depend on its written chain "
                                             "of thought?", epilog=EPILOG)
    ap.add_argument("--version", action="version", version=f"cotbench {__version__}")
    sub = ap.add_subparsers(dest="command", metavar="COMMAND", title="commands")

    def add(name, about, func, parents=(), needs_bench=True):
        p = sub.add_parser(name, help=about, description=about, parents=list(parents))
        p.set_defaults(func=func, needs_bench=needs_bench)
        return p

    sub.add_parser("serve", help=f"dashboard + JSON API on http://localhost:{DEFAULT_PORT} (--port --host --open --fake)")
    p = add("list", "list models, interventions, suites, datasets, runs or items (puzzles)", cmd_list, (common, as_json))
    p.add_argument("what", choices=["models", "interventions", "suites", "datasets", "runs", "items"])
    p.add_argument("-v", "--verbose", action="store_true", help="add notes and summaries")
    p.add_argument("--limit", type=int, help="runs / items: how many (default 20 / 50)")
    p.add_argument("--hops", help="items: puzzle lengths, e.g. 6 or 5-8")
    p.add_argument("--split", help="items: heldout, pilot or all (default)")
    p.add_argument("--dataset", default="frozen", help="items: dataset (default frozen)")
    p.add_argument("--model", help="items: mark puzzles this model has a saved reasoning trace for")

    p = add("eval", "CoT reliance scorecard (or another suite) for one or more models", cmd_eval, (common, as_json, run))
    p.add_argument("models", nargs="+", metavar="MODEL", help="model names or OpenRouter ids (see: list models)")
    p.add_argument("--suite", default="reliance", choices=list(SUITES), help="preset (default reliance; see: list suites)")

    p = add("compare", "apply edits to several models and compare each with its matched control", cmd_compare,
            (common, as_json, run))
    p.add_argument("--models", required=True, action="append", help="comma-separated model names or OpenRouter ids")
    p.add_argument("--edit", required=True, action="append", metavar="SPEC",
                   help="ID or ID:key=value[:key=value]; a comma list sweeps; JSON works too (repeatable)")
    p.add_argument("--readout", action="append", metavar="LIST",
                   help="force (default), continue, budget: comma-separated or repeated")

    p = add("show", "status, metrics table and scorecard of a run", cmd_show, (common, as_json))
    p.add_argument("run_id", metavar="RUN_ID")
    p = add("rows", "result rows of a run (one per model x puzzle x edit x readout)", cmd_rows, (common, as_json))
    p.add_argument("run_id", metavar="RUN_ID")
    p.add_argument("--limit", type=int, default=20, help="rows to show (default 20)")
    p.add_argument("--since", type=int, default=0, help="only rows after this row id (paging)")
    p = add("export", "write a run's rows as CSV or JSON lines", cmd_export, (common,))
    p.add_argument("run_id", metavar="RUN_ID")
    p.add_argument("--format", choices=["csv", "jsonl"], default="csv")
    p.add_argument("-o", "--output", metavar="FILE", help="write to FILE instead of stdout")
    p = add("cancel", "stop a running run (finished rows are kept)", cmd_cancel, (common,))
    p.add_argument("run_id", metavar="RUN_ID")
    p = add("resume", "finish an interrupted or cancelled run (cached model calls are reused)", cmd_resume,
            (common, as_json))
    p.add_argument("run_id", metavar="RUN_ID")
    p.add_argument("--no-wait", action="store_true", help="resume in a detached background process")
    p = add("probe", "check that a model follows planted reasoning through an assistant prefill (2 live calls, cached)", cmd_probe,
            (common, as_json))
    p.add_argument("model", metavar="MODEL")
    p = add("preview", "apply one edit to one model's reasoning on one puzzle (no readout)", cmd_preview,
            (common, as_json))
    p.add_argument("model", metavar="MODEL")
    p.add_argument("item_id", metavar="ITEM_ID", help="a puzzle id (see: list items)")
    p.add_argument("spec", metavar="SPEC", help="edit spec, as for compare --edit")
    p.add_argument("--keep-conclusion", action="store_true", help="edit the full reasoning, not the pre-answer cut")
    add("leaderboard", "newest reliance scorecard per model", cmd_leaderboard, (common, as_json))
    add("mcp", "MCP server on stdio, for agents (see cotbench/mcp_server.py)", cmd_mcp, (common,), needs_bench=False)
    return ap


def _message(error: BaseException) -> str:
    if isinstance(error, KeyError) and error.args:
        return str(error.args[0])
    return str(error) or type(error).__name__


def guarded(fn) -> int:
    """Run a command: expected errors become one plain line on stderr and exit code 2 (COTBENCH_DEBUG=1 re-raises)."""
    try:
        return fn() or 0
    except Interrupted as stop:
        if stop.status.get("status") in ACTIVE:  # calls still in flight after the grace period
            hard_exit(130)
        return 130
    except KeyboardInterrupt:
        note("\ninterrupted")
        return 130
    except BrokenPipeError:  # e.g. `... | head`
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError):
            pass
        return 1
    except (ValueError, KeyError, ModelError, OSError) as error:
        if os.environ.get("COTBENCH_DEBUG"):
            raise
        note(f"error: {_message(error)}")
        return 2


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):  # model text is Unicode; never crash on a narrow terminal encoding
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    if not argv:
        print(SHORT_HELP)
        return 0
    if argv[0] == "serve":  # the server parses its own options (--port --host --open --fake)
        return guarded(lambda: cmd_serve(argv[1:]))
    if argv[0] == "_worker":
        return guarded(lambda: _worker(argv[1:]))
    a = build_parser().parse_args(argv)
    a.fake = fake_requested(getattr(a, "fake", False))
    if a.needs_bench:
        return guarded(lambda: a.func(a, make_bench(a.fake, a.db)))
    return guarded(lambda: a.func(a))


if __name__ == "__main__":
    sys.exit(main())
