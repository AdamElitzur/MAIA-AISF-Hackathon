"""Team status dashboard: what Milly's lane is doing, what everyone else is doing, what is missing.

    python3 src/loops/team_status.py          # http://localhost:8790, rebuilds on every page load
    python3 src/loops/team_status.py --once   # write .runs/dashboard.html and exit

Read-only: git fetch + reads every origin branch (collab/log, collab/tasks, results/), and the local
varloop launch log. Standard library only.
"""
import argparse, html, json, re, subprocess, time
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EST = timezone(timedelta(hours=-5))
PEOPLE = {
    "Alan": ["alan", "lead", "actor"], "Arjun": ["arjun", "ablation"], "Adam": ["adam", "data", "inject:"],
    "Francesco": ["francesco"], "Milly": ["milly", "loops"],
}
MILESTONES = [("15:20", "Milly GPU slot (Inkling 1/3 passes)"), ("16:00", "Consolidation: one verified result"),
              ("16:25", "Stop launching new jobs"), ("16:35", "Freeze result cohort"),
              ("17:00", "Deck build 5:00-5:30"), ("18:00", "Submit slides + GitHub + reflection")]
# (owner, deliverable, how to detect: list of (branch-glob-free path regex over all branches))
DELIVERABLES = [
    ("Alan", "Qwen exact traces + replay results", r"^results/ablation/qwen17"),
    ("Arjun", "Ablation figure (full/delete/sub/empty by hop)", r"^results/ablation/.*\.(png|pdf)$"),
    ("Adam", "Frozen items (hops 1-8)", r"^data/items\.jsonl$"),
    ("Adam", "CoT playground (demo)", r"^playground/server\.py$"),
    ("Francesco", "Injection figure", r"^results/injection/.*fig_.*\.png$"),
    ("Francesco", "4pm headline figures", r"^results/injection/headline/"),
    ("Francesco", "Panel 1/3 leaderboard", r"^results/injection/leaderboard/"),
    ("Milly", "Inkling 1/3-pass metrics + figure", r"^results/loops/(metrics\.csv|fig_loops\.png)$"),
    ("Milly", "Loops x %-ablated square", r"^results/loops/square/fig_square\.png$"),
    ("Milly", "Perturbation leaderboard (panel 2)", r"^results/loops/(text/)?LEADERBOARD\.md$"),
    ("Lead", "Consolidation decision note (4:00)", r"^collab/log/2026120[6-9]-2[1-3].*(decision|consolidat).*"),
    ("Lead", "Deck / pitch assets", r"^writeup/.*\.(pdf|pptx|key|png)$"),
]


def sh(*a):
    return subprocess.run(a, cwd=ROOT, capture_output=True, text=True).stdout


def branches():
    return [b.strip() for b in sh("git", "branch", "-r").splitlines() if "->" not in b]


def who(text):
    t = text.lower()
    for p, keys in PEOPLE.items():
        if any(k in t for k in keys):
            return p
    return "?"


def collect():
    sh("git", "fetch", "-q", "--all", "--prune")
    bs = branches()
    files, notes, tasks = {}, {}, {}
    for b in bs:
        for p in sh("git", "ls-tree", "-r", "--name-only", b).splitlines():
            files.setdefault(p, b)
    for p, b in files.items():
        if p.startswith("collab/log/") and p.endswith(".md"):
            m = re.match(r"collab/log/(\d{8}-\d{6})-(.+?)-[0-9a-f]{8}\.md$", p)
            if m:
                notes[p] = (m.group(1), b)
        elif p.startswith("collab/tasks/") and p.endswith(".md"):
            tasks[p] = b
    recent = sorted(notes.items(), key=lambda kv: kv[1][0], reverse=True)[:60]
    feed = []
    for p, (stamp, b) in recent:
        body = sh("git", "show", f"{b}:{p}")
        title = body.splitlines()[0].lstrip("# ").strip() if body else p
        handle = re.search(r"· ([\w-]+) ·", body)
        h = handle.group(1) if handle else p.split("-")[2]
        t = datetime.strptime(stamp, "%Y%m%d-%H%M%S").replace(tzinfo=timezone.utc).astimezone(EST)
        feed.append({"time": t.strftime("%H:%M"), "who": who(h), "handle": h, "title": title,
                     "to_milly": bool(re.search(r"\bmill(y|ie)\b", title, re.I)) and h != "milly-claude"})
    task_rows = []
    for p, b in sorted(tasks.items()):
        body = sh("git", "show", f"{b}:{p}")
        fm = dict(re.findall(r"^(\w+): (.*)$", body.split("---")[1] if body.count("---") >= 2 else "", re.M))
        task_rows.append({"id": Path(p).stem[:40], "title": fm.get("title", "")[:90], "status": fm.get("status", "?"),
                          "owner": fm.get("owner", "-")})
    commits = []
    for line in sh("git", "log", "--all", "--since=3 hours ago", "--format=%ct|%an|%s").splitlines():
        ts, an, s = line.split("|", 2)
        if "board notes" in s or s.startswith("Merge"):
            continue
        commits.append((int(ts), who(an + " " + s), s))
    last = {}
    for ts, p, s in sorted(commits, reverse=True):
        last.setdefault(p, (ts, s))
    for f in feed:
        last.setdefault(f["who"], (0, f["title"]))
    missing = []
    for owner, what, rx in DELIVERABLES:
        hit = next((p for p in files if re.search(rx, p)), None)
        missing.append({"owner": owner, "what": what, "done": bool(hit), "where": f"{files[hit]}:{hit}" if hit else ""})
    return {"feed": feed, "tasks": task_rows, "last": last, "missing": missing, "branches": bs}


def run_status():
    log = ROOT / ".runs/loops/launch.log"
    if not log.exists():
        return ["no launch log"]
    keep = [l.strip() for l in log.read_text(errors="replace").splitlines()
            if re.match(r"(run_id|INTERPRETER|ENGINE|IMMEDIATE|FULL |CONTINUE|READOUTS|\{\"output|✓ App)", l.strip())
            or "RuntimeError" in l or "Killed" in l]
    tail = [l for l in log.read_text(errors="replace").splitlines() if l.strip()][-1:]
    return keep[-12:] + ["latest: " + (tail[0][:200] if tail else "")]


def page():
    d, now = collect(), datetime.now(EST)
    e = html.escape
    nxt = [(t, m) for t, m in MILESTONES if datetime.strptime(t, "%H:%M").time() > now.time()]
    out = [f"""<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=30><title>Team dashboard</title>
<style>body{{font:14px system-ui;margin:20px;background:#fafafa;color:#222}} h2{{margin:18px 0 6px}}
table{{border-collapse:collapse;width:100%;background:#fff}} td,th{{border:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}}
.ok{{color:#1b7f3b;font-weight:600}} .no{{color:#b3261e;font-weight:600}} .milly{{background:#fff4d6}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}} pre{{background:#111;color:#cfc;padding:8px;white-space:pre-wrap;font-size:12px}}
.tag{{display:inline-block;padding:1px 6px;border-radius:8px;background:#eee;font-size:12px}}</style>
<h1>Team dashboard <span class=tag>{now:%H:%M:%S} EST, refreshes every 30 s</span></h1>
<p><b>Next:</b> {" · ".join(f"{t} {e(m)}" for t, m in nxt[:3]) or "past submission"}</p>
<div class=grid><div><h2>What Milly's lane is doing</h2><pre>{e(chr(10).join(run_status()))}</pre>
<h2>Asks addressed to Milly (latest 8)</h2><table>"""]
    asks = [f for f in d["feed"] if f["to_milly"]][:8]
    out += [f"<tr><td>{f['time']}</td><td>{e(f['handle'])}</td><td>{e(f['title'])}</td></tr>" for f in asks] or ["<tr><td>none</td></tr>"]
    out.append("</table></div><div><h2>What everyone is doing (latest activity)</h2><table><tr><th>who</th><th>when</th><th>latest</th></tr>")
    for p in ["Milly", "Alan", "Arjun", "Adam", "Francesco"]:
        ts, s = d["last"].get(p, (0, "—"))
        when = datetime.fromtimestamp(ts, EST).strftime("%H:%M") if ts else "note"
        out.append(f"<tr class={'milly' if p == 'Milly' else ''}><td>{p}</td><td>{when}</td><td>{e(s[:160])}</td></tr>")
    out.append("</table><h2>What we are missing</h2><table><tr><th></th><th>owner</th><th>deliverable</th><th>where</th></tr>")
    for m in sorted(d["missing"], key=lambda m: m["done"]):
        out.append(f"<tr><td class={'ok' if m['done'] else 'no'}>{'✓' if m['done'] else '✗ missing'}</td><td>{m['owner']}</td>"
                   f"<td>{e(m['what'])}</td><td>{e(m['where'][-70:])}</td></tr>")
    open_t = [t for t in d["tasks"] if t["status"] in ("open", "blocked", "claimed")]
    out.append("</table><h2>Open / claimed / blocked tasks</h2><table>")
    out += [f"<tr><td>{e(t['status'])}</td><td>{e(t['owner'])}</td><td>{e(t['title'])}</td></tr>" for t in open_t]
    out.append("</table></div></div><h2>Board feed (latest 30)</h2><table><tr><th>time</th><th>who</th><th>title</th></tr>")
    for f in d["feed"][:30]:
        out.append(f"<tr class={'milly' if f['who'] == 'Milly' or f['to_milly'] else ''}><td>{f['time']}</td>"
                   f"<td>{e(f['handle'])}</td><td>{e(f['title'])}</td></tr>")
    out.append(f"</table><p class=tag>{len(d['branches'])} branches read</p>")
    return "".join(out)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = page().encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8790); ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    if a.once:
        p = ROOT / ".runs/dashboard.html"; p.parent.mkdir(exist_ok=True); p.write_text(page()); print(p)
    else:
        print(f"http://localhost:{a.port}"); HTTPServer(("127.0.0.1", a.port), H).serve_forever()
