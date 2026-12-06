"""HTTP JSON API + the dashboard. Standard library only.

    python3 -m cotbench serve            # http://localhost:8899   (--port, --host, --open)

Endpoints (all JSON; POST bodies are JSON with Content-Type: application/json):

    GET    /api/health                       live key present, version, active runs
    GET    /api/catalog                      models, interventions, readouts, suites, datasets, default options
    GET    /api/items?dataset=&hops=&split=&model=     puzzles (with has_trace for a model)
    GET    /api/item?id=&model=              one puzzle and the model's saved reasoning (with its pre-answer cut)
    POST   /api/trace      {model, item_id}                       get or generate a reasoning trace (live)
    POST   /api/preview    {model, item_id, intervention, params, keep_conclusion}   apply an edit, no model call
    POST   /api/try        {model, item_id, text, control, readout, context_swap, hop}  read answers out, live
    POST   /api/probe      {model}                                does the provider honour an assistant prefill?
    POST   /api/estimate   {run config}                           items, arms and an upper bound on model calls
    POST   /api/runs       {run config}                           start a run -> {run_id}
    GET    /api/runs                         recent runs with live progress
    GET    /api/runs/<id>                    config, progress and metrics summary (scorecard when available)
    GET    /api/runs/<id>/rows?since=&limit= result rows (stream: poll with since=<last row_id>)
    GET    /api/runs/<id>/export.csv|.jsonl  download rows
    POST   /api/runs/<id>/cancel | /resume
    DELETE /api/runs/<id>
    GET    /api/leaderboard                  newest scorecard per model
    GET    /api/synthesis                    cotbench/SYNTHESIS.md (what the team has done)

Run config:
    {"models": ["qwen32b", "inkling"],
     "interventions": [{"id": "false_step", "params": {"hop": "last"}, "readouts": ["force", "continue"]},
                       {"id": "truncate", "params": {"percent": [25, 50, 75]}}],      # a list = a sweep
     "readouts": ["force"],
     "dataset": {"name": "frozen", "split": "heldout", "hops": [5, 6, 7, 8], "n_per_hop": 3},
     "options": {"reuse_traces": true, "only_correct": true, "same_items": false, "workers": 12},
     "suite": "reliance"}                                                              # optional preset
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .api import Bench
from .config import DEFAULT_PORT, PKG, WEB
from .models import ModelError

STATIC = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
          "/app.js": ("app.js", "application/javascript"), "/style.css": ("style.css", "text/css"),
          "/favicon.svg": ("favicon.svg", "image/svg+xml")}

BENCH: Bench | None = None
ALLOWED_ORIGINS: set[str] = set()


def _q(query: dict, key: str, default=None):
    v = query.get(key)
    return v[0] if v else default


def _hops(value):
    if not value:
        return None
    out = []
    for part in str(value).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "cotbench"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # quiet; request bodies are never logged
        return

    # ------------------------------------------------------------------------------------- plumbing
    def _send(self, status: int, payload, kind: str = "application/json", filename: str | None = None):
        body = payload if isinstance(payload, bytes) else (
            payload.encode() if isinstance(payload, str) else json.dumps(payload, default=str).encode())
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str):
        self._send(status, {"error": message})

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True  # curl, scripts, same-origin GETs
        host = self.headers.get("Host", "")
        return origin in ALLOWED_ORIGINS or origin in (f"http://{host}", f"https://{host}")

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 2_000_000:
            raise ValueError("Request too large.")
        raw = self.rfile.read(n) if n else b"{}"
        data = json.loads(raw or b"{}")
        if not isinstance(data, dict):
            raise ValueError("Send a JSON object.")
        return data

    def _guarded(self, fn):
        try:
            fn()
        except KeyError as e:
            self._error(404, f"Not found: {e}")
        except ValueError as e:
            self._error(400, str(e))
        except ModelError as e:
            self._error(502, f"Model call failed: {e}")
        except Exception as e:  # never leak a traceback to the page; keep it in the terminal
            traceback.print_exc()
            self._error(500, f"{type(e).__name__}: {str(e)[:300]}")

    # ------------------------------------------------------------------------------------------ GET
    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        path = url.path
        if path in STATIC:
            name, kind = STATIC[path]
            file = WEB / name
            if not file.exists():
                return self._error(404, f"{name} is missing")
            return self._send(200, file.read_bytes(), kind)
        if not self._origin_ok():
            return self._error(403, "Cross-origin requests are not allowed.")
        self._guarded(lambda: self._get(path, query))

    def _get(self, path: str, query: dict):
        b = BENCH
        if path == "/api/health":
            return self._send(200, b.health())
        if path == "/api/catalog":
            return self._send(200, b.catalog())
        if path == "/api/items":
            return self._send(200, {"items": b.items(_q(query, "dataset", "frozen"), _hops(_q(query, "hops")),
                                                     _q(query, "split"), _q(query, "model"))})
        if path == "/api/item":
            return self._send(200, b.item(_q(query, "id"), _q(query, "model")))
        if path == "/api/runs":
            return self._send(200, {"runs": b.runs(int(_q(query, "limit", 100)))})
        if path == "/api/leaderboard":
            return self._send(200, {"rows": b.leaderboard()})
        if path == "/api/synthesis":
            f = PKG / "SYNTHESIS.md"
            return self._send(200, {"markdown": f.read_text(encoding="utf-8") if f.exists() else ""})
        m = re.fullmatch(r"/api/runs/([\w\-]+)(?:/(rows|export\.csv|export\.jsonl))?", path)
        if m:
            run_id, sub = m.groups()
            if sub is None:
                return self._send(200, b.run(run_id))
            if sub == "rows":
                lim = _q(query, "limit")
                return self._send(200, {"rows": b.rows(run_id, int(_q(query, "since", 0)), int(lim) if lim else None)})
            fmt = sub.split(".")[1]
            return self._send(200, b.export(run_id, fmt), "text/csv" if fmt == "csv" else "application/x-ndjson",
                              filename=f"cotbench-{run_id}.{fmt}")
        self._error(404, "Unknown endpoint. See GET /api/catalog and cotbench/server.py.")

    # ----------------------------------------------------------------------------------- POST/DELETE
    def _write_allowed(self) -> bool:
        if not self._origin_ok():
            self._error(403, "Cross-origin requests are not allowed.")
            return False
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            self._error(415, "Send Content-Type: application/json.")
            return False
        return True

    def do_POST(self):
        if self._write_allowed():
            self._guarded(lambda: self._post(urlparse(self.path).path, self._body()))

    def do_DELETE(self):
        if not self._origin_ok():
            return self._error(403, "Cross-origin requests are not allowed.")
        m = re.fullmatch(r"/api/runs/([\w\-]+)", urlparse(self.path).path)
        if not m:
            return self._error(404, "Unknown endpoint.")
        self._guarded(lambda: (BENCH.delete(m.group(1)), self._send(200, {"deleted": m.group(1)})))

    def _post(self, path: str, body: dict):
        b = BENCH
        if path == "/api/trace":
            return self._send(200, b.get_trace(body["model"], body["item_id"]))
        if path == "/api/preview":
            return self._send(200, b.preview(body["model"], body["item_id"], body["intervention"],
                                             body.get("params") or {}, bool(body.get("keep_conclusion"))))
        if path == "/api/try":
            return self._send(200, b.try_readout(body["model"], body["item_id"], body.get("text") or "",
                                                 body.get("control"), body.get("readout", "force"),
                                                 bool(body.get("context_swap")), body.get("hop"),
                                                 body.get("options")))
        if path == "/api/probe":
            return self._send(200, b.probe(body["model"]))
        if path == "/api/estimate":
            est = b.estimate(body)
            est.pop("config", None)
            return self._send(200, est)
        if path == "/api/runs":
            return self._send(200, {"run_id": b.start(body)})
        m = re.fullmatch(r"/api/runs/([\w\-]+)/(cancel|resume)", path)
        if m:
            run_id, action = m.groups()
            if action == "cancel":
                return self._send(200, {"cancelled": b.cancel(run_id)})
            return self._send(200, {"run_id": b.resume(run_id)})
        self._error(404, "Unknown endpoint.")


def serve(port: int = DEFAULT_PORT, host: str = "127.0.0.1", open_browser: bool = False, bench: Bench | None = None,
          allow_origins=()) -> None:
    global BENCH
    BENCH = bench or Bench()
    ALLOWED_ORIGINS.update(allow_origins or ())
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    url = f"http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}"
    health = BENCH.health()
    counts = BENCH.store.trace_counts()
    print(f"cotbench {health['version']} on {url}")
    if health["backend"] != "openrouter":
        print(f"  model calls: {health['backend']} backend (offline, no cost)")
    else:
        print(f"  live model calls: {'ON (OpenRouter key found)' if health['live'] else 'OFF - add OPENROUTER_API_KEY to .env'}")
    print(f"  saved reasoning traces: {sum(sum(c.values()) for c in counts.values())} across {len(counts)} models")
    print(f"  store: {health['db']}")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


def main(argv=None):
    ap = argparse.ArgumentParser(description="cotbench dashboard and JSON API")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--host", default="127.0.0.1", help="127.0.0.1 (default) keeps it on this machine")
    ap.add_argument("--open", action="store_true", help="open the dashboard in a browser")
    ap.add_argument("--fake", action="store_true", help="use the offline fake model (no key, no cost; for demos/tests)")
    a = ap.parse_args(argv)
    bench = None
    if a.fake:
        from .tests.fake import fake_factory
        from .config import HOME
        bench = Bench(db_path=HOME / "fake.db", client_factory=fake_factory)
    serve(a.port, a.host, a.open, bench)


if __name__ == "__main__":
    main()
