#!/usr/bin/env python3
"""One address for every UI in this repo. Each existing page is a tab, served by its own code, unchanged.

    .venv/bin/python ui/server.py            # then open http://localhost:8800
    .venv/bin/python ui/server.py --port 8801

    Section   Tab           Page code                    Used to be
    Results   Findings      src/loops/dashboard.py       http://localhost:8791
    Demo      Playground    playground/server.py         http://localhost:8770
    Team      Leaderboard   dashboard/build.py           http://localhost:8765
    Team      Status        src/loops/team_status.py     http://localhost:8790

A link can open a tab, and anything after a slash goes to the page inside it:
/#playground, /#findings/r3, /#playground/model=qwen/qwen3.5-9b&puzzle=hop6-heldout-000&edit=false_step&step=5&run=force

Nothing is copied: this file imports the four page modules and routes requests to them, so a change to
any page shows up here on the next load, and the old one-page-per-port commands still work. A tab whose
code fails to start shows the reason and leaves the other tabs working. Standard library only; localhost.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import subprocess
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TABS = [  # section, tab id (also its URL prefix), label, page code, one-line description, command to run it alone
    ("Results", "findings", "Findings", "src/loops/dashboard.py",
     "The presentation page: the question, the method, each result and what it does and does not show",
     "python3 src/loops/dashboard.py"),
    ("Demo", "playground", "Playground", "playground/server.py",
     "Read a model's reasoning, edit it, and ask the model again",
     ".venv/bin/python playground/server.py"),
    ("Team", "leaderboard", "Leaderboard", "dashboard/build.py",
     "Live team leaderboard, rebuilt from every branch every 30 seconds",
     "python3 dashboard/build.py --serve 8765"),
    ("Team", "status", "Status", "src/loops/team_status.py",
     "Team status: latest activity per person, missing deliverables, open tasks and the board feed",
     "python3 src/loops/team_status.py"),
]
STATUS_BRANCH = "origin/milly/loops"  # where the Status page lives until it is merged into this checkout

APPS: dict[str, object] = {}       # tab id -> loaded page module
PROBLEMS: dict[str, str] = {}      # tab id -> why it could not start
NOTES: dict[str, str] = {}         # tab id -> short start-up note for the terminal
LEADERBOARD_OPENED = threading.Event()


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def start_findings():
    return load("ui_findings", ROOT / "src/loops/dashboard.py")


def start_playground():
    module = load("ui_playground", ROOT / "playground/server.py")
    module.APP = module.App()
    NOTES["playground"] = (f"{len(module.APP.items)} puzzles, {len(module.APP.traces)} saved traces, "
                           f"live runs {'on' if module.APP.has_key else 'off (no key)'}")
    return module


def start_leaderboard():
    module = load("ui_leaderboard", ROOT / "dashboard/build.py")

    def rebuild_once_opened() -> None:  # the build fetches and blames every branch, so wait until someone looks
        LEADERBOARD_OPENED.wait()
        module.loop(30)

    threading.Thread(target=rebuild_once_opened, daemon=True).start()
    NOTES["leaderboard"] = "builds on first visit, then every 30 s"
    return module


def start_status():
    path = ROOT / "src/loops/team_status.py"
    if not path.exists():  # not merged here yet: run the published copy from its branch
        source = subprocess.run(["git", "show", f"{STATUS_BRANCH}:src/loops/team_status.py"], cwd=ROOT,
                                capture_output=True, text=True)
        if source.returncode != 0 or not source.stdout.strip():
            raise FileNotFoundError(f"src/loops/team_status.py is not in this checkout or on {STATUS_BRANCH}")
        path = ROOT / ".runs" / "ui" / "team_status.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source.stdout, encoding="utf-8")
        NOTES["status"] = f"using the copy on {STATUS_BRANCH}"
    module = load("ui_status", path)
    module.ROOT = ROOT
    return module


STARTERS = {"findings": start_findings, "playground": start_playground,
            "leaderboard": start_leaderboard, "status": start_status}


def start_all() -> None:
    for _, tab, _, _, _, _ in TABS:
        try:
            APPS[tab] = STARTERS[tab]()
        except Exception as error:
            PROBLEMS[tab] = f"{type(error).__name__}: {error}"
            traceback.print_exc()


# ------------------------------------------------------------------------------------------- pages

def message_page(title: str, body: str, refresh: int | None = None) -> bytes:
    """A plain card shown inside a tab while its page is building or when it could not start."""
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">{meta}<title>{html.escape(title)}</title>'
            "<style>body{margin:0;display:grid;place-items:center;min-height:100vh;background:#f5f4f0;color:#1c1b19;"
            'font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}'
            "div{max-width:640px;margin:24px;padding:24px 28px;background:#fff;border:1px solid #e2dfd7;border-radius:12px}"
            "h1{font-size:19px;margin:0 0 8px}p{margin:8px 0;color:#55524c}"
            "code,pre{font:12.5px ui-monospace,SFMono-Regular,Menlo,monospace;background:#f0eee8;border-radius:5px;padding:2px 6px}"
            "pre{padding:10px 12px;white-space:pre-wrap;word-break:break-word}</style></head>"
            f"<body><div><h1>{html.escape(title)}</h1>{body}</div></body></html>").encode()


def problem_page(tab: str, reason: str) -> bytes:
    _, _, label, source, _, alone = next(row for row in TABS if row[1] == tab)
    return message_page(
        f"The {label} tab could not start",
        f"<p>The other tabs are not affected.</p><pre>{html.escape(reason)}</pre>"
        f"<p>Its page code is <code>{html.escape(source)}</code>. To run it on its own: "
        f"<code>{html.escape(alone)}</code></p>")


SHELL_CSS = """
:root{--bg:#ffffff;--ink:#1c1b19;--muted:#6a6761;--line:#e2dfd7;--soft:#f0eee8;--accent:#2b55d4;--on-accent:#ffffff}
@media (prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--muted:#9c9c9c;--line:#2c2c2c;--soft:#262626;--accent:#3d67e6}}
*{box-sizing:border-box}html,body{height:100%;margin:0}
body{display:flex;flex-direction:column;background:var(--bg);color:var(--ink);font:14px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}
.bar{flex:none;display:flex;align-items:center;gap:20px;height:48px;padding:0 16px;border-bottom:1px solid var(--line);overflow-x:auto;white-space:nowrap}
.brand{font-weight:700;letter-spacing:-.01em}
.group{display:flex;align-items:center;gap:4px;padding-left:20px;border-left:1px solid var(--line)}
.group span{font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-right:6px}
.tab{padding:6px 12px;border-radius:8px;color:var(--ink);text-decoration:none}
.tab:hover{background:var(--soft)}
.tab[aria-current=page]{background:var(--accent);color:var(--on-accent);font-weight:600}
.tab:focus-visible,.alone:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.alone{margin-left:auto;color:var(--muted);text-decoration:none;font-size:13px}.alone:hover{color:var(--ink)}
main{flex:1;min-height:0;position:relative}
iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff}
iframe[hidden]{display:none}
"""

SHELL_JS = """
const TABS = __TABS__;
const frames = {};
const main = document.querySelector('main'), alone = document.getElementById('alone');

function wanted() {  // "#playground/model=..." -> ["playground", "model=..."]
  const raw = location.hash.slice(1), cut = raw.indexOf('/');
  const tab = cut < 0 ? raw : raw.slice(0, cut);
  return TABS[tab] ? [tab, cut < 0 ? '' : raw.slice(cut + 1)] : [Object.keys(TABS)[0], ''];
}

function inner(frame) { try { return frame.contentWindow.location.hash.slice(1); } catch (e) { return ''; } }

function show() {
  const [tab, rest] = wanted();
  let frame = frames[tab];
  for (const [name, el] of Object.entries(frames)) el.hidden = name !== tab;  // before any jump: a hidden page cannot scroll
  if (!frame) {  // each page loads the first time its tab is opened, then stays alive in the background
    frame = frames[tab] = document.createElement('iframe');
    frame.title = TABS[tab].label;
    frame.src = '/' + tab + '/' + (rest ? '#' + rest : '');
    frame.addEventListener('load', () => {  // keep the address bar in step with the page inside, so links can be shared
      try { frame.contentWindow.addEventListener('hashchange', () => { if (!frame.hidden) history.replaceState(null, '', '#' + tab + (inner(frame) ? '/' + inner(frame) : '')); }); } catch (e) {}
    });
    main.append(frame);
  } else if (rest && rest !== inner(frame)) {
    frame.contentWindow.location.hash = rest;
    if (TABS[tab].reload) frame.contentWindow.location.reload();  // this page reads its link only when it loads
  }
  for (const a of document.querySelectorAll('.tab')) a.dataset.tab === tab ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  document.title = TABS[tab].label + ' · CoT reliance audit';
}

alone.addEventListener('click', () => { const [tab] = wanted(); alone.href = '/' + tab + '/' + (inner(frames[tab]) ? '#' + inner(frames[tab]) : ''); });
addEventListener('hashchange', show);
show();
"""


def shell() -> bytes:
    groups, order = {}, []
    for section, tab, label, source, about, _ in TABS:
        if section not in groups:
            groups[section] = []
            order.append(section)
        groups[section].append(f'<a class="tab" data-tab="{tab}" href="#{tab}" '
                               f'title="{html.escape(about)} ({html.escape(source)})">{html.escape(label)}</a>')
    nav = "".join(f'<div class="group"><span>{html.escape(section)}</span>{"".join(groups[section])}</div>' for section in order)
    tabs = {tab: {"label": label, "reload": tab == "playground"} for _, tab, label, _, _, _ in TABS}
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>CoT reliance audit</title>'
            f"<style>{SHELL_CSS}</style></head><body>"
            f'<nav class="bar" aria-label="Pages"><span class="brand">CoT reliance audit</span>{nav}'
            '<a class="alone" id="alone" href="#" target="_blank" rel="noopener" title="Open only this page in a new browser tab">Open on its own ↗</a></nav>'
            f'<main></main><script>{SHELL_JS.replace("__TABS__", json.dumps(tabs))}</script></body></html>').encode()


# The Playground's only outside link points at the leaderboard's old port. Inside this page it opens the Leaderboard tab.
OLD_LEADERBOARD_LINK = b'href="http://localhost:8765" target="_blank"'
NEW_LEADERBOARD_LINK = b'href="/#leaderboard" target="_top"'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # request bodies are never logged
        return

    def _send(self, status: int, payload: object, kind: str = "application/json") -> None:
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _route(self, method: str) -> None:
        path, _, query = self.path.partition("?")
        if path.startswith("/api/"):  # the Playground's API keeps its own addresses
            if "playground" not in APPS:
                return self._send(503, {"error": "The Playground could not start: " + PROBLEMS.get("playground", "unknown")})
            return getattr(APPS["playground"].Handler, "do_" + method)(self)
        if method != "GET":
            return self._send(404, {"error": "Not found"})
        if path in ("/", "/index.html"):
            return self._send(200, shell(), "text/html")
        tab, slash, rest = path.lstrip("/").partition("/")
        if tab not in STARTERS:
            return self._send(404, {"error": "Not found"})
        if not slash:  # /findings -> /findings/ so the page's relative addresses resolve
            self.send_response(301)
            self.send_header("Location", f"/{tab}/" + ("?" + query if query else ""))
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if tab not in APPS:
            return self._send(200, problem_page(tab, PROBLEMS.get(tab, "unknown")), "text/html")
        try:
            getattr(self, "_" + tab)(rest, query)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:  # show the reason in the tab instead of a blank frame
            self._send(500, problem_page(tab, traceback.format_exc(limit=4)), "text/html")

    def _findings(self, rest: str, query: str) -> None:
        self.path = "/" + rest  # its handler serves the page and its results/*.png figures
        APPS["findings"].H.do_GET(self)

    def _playground(self, rest: str, query: str) -> None:
        if rest not in ("", "index.html"):
            return self._send(404, {"error": "Not found"})
        page = (ROOT / "playground" / "index.html").read_bytes()
        self._send(200, page.replace(OLD_LEADERBOARD_LINK, NEW_LEADERBOARD_LINK), "text/html")

    def _leaderboard(self, rest: str, query: str) -> None:
        LEADERBOARD_OPENED.set()
        folder = APPS["leaderboard"].OUT.parent
        if rest in ("", "index.html"):
            built = folder / "index.html"
            if built.exists():
                return self._send(200, built.read_bytes(), "text/html")
            return self._send(200, message_page(
                "Building the leaderboard…",
                "<p>The first build reads every branch and takes a little while. This page reloads by itself.</p>", refresh=2), "text/html")
        if rest == "data.json" and (folder / "data.json").exists():
            return self._send(200, (folder / "data.json").read_bytes())
        self._send(404, {"error": "Not found"})

    def _status(self, rest: str, query: str) -> None:
        APPS["status"].H.do_GET(self)

    def do_GET(self) -> None:
        self._route("GET")

    def do_POST(self) -> None:
        self._route("POST")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8800)
    args = parser.parse_args()
    start_all()
    print(f"All pages on http://localhost:{args.port}")
    for section, tab, label, source, _, _ in TABS:
        state = "FAILED  " + PROBLEMS[tab] if tab in PROBLEMS else "ok  " + NOTES.get(tab, "")
        print(f"  {section:<8} {label:<12} /#{tab:<12} {source:<26} {state}".rstrip(), flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
