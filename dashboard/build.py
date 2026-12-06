#!/usr/bin/env python3
"""Build the team leaderboard: dashboard/index.html (self-contained).

Mines every remote branch: commits (+numstat), collab/log board notes and
collab/tasks statuses, attributes each to a teammate, scores it, and embeds
the data into dashboard/template.html.

    python3 dashboard/build.py            # fetch + build once
    python3 dashboard/build.py --serve 8000   # live: rebuild every 30 s, serve on :8000
    python3 dashboard/build.py --watch 30     # rebuild every 30 s without serving
"""
import json, re, subprocess, sys, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "index.html"
TEMPLATE = ROOT / "dashboard" / "template.html"

PEOPLE = {
    "Alan":      {"lane": "Qwen capture & replay · Lead", "color": "#3a5bd9"},
    "Arjun":     {"lane": "Masks & ablation",             "color": "#c9731c"},
    "Adam":      {"lane": "Puzzles & false steps",        "color": "#24855b"},
    "Francesco": {"lane": "Continuations & outcomes",     "color": "#c2335f"},
    "Milly":     {"lane": "Inkling loops",                "color": "#7349c2"},
}
# Who wrote it: author identity, then the commit's lane prefix, then handles in
# touched note files. Bare Claude sessions on this repo belong to Francesco.
AUTHOR = [(r"alan|coolbluealan", "Alan"), (r"arjun", "Arjun"), (r"adam", "Adam"),
          (r"francesco|hamcoderfran", "Francesco"), (r"jiachen|milly|millie", "Milly")]
PREFIX = {"actor": "Alan", "lead": "Alan", "replay": "Alan", "ablation": "Arjun",
          "data": "Adam", "inject": "Adam", "injection": "Francesco", "eval": "Francesco",
          "milly": "Milly", "millie": "Milly", "loops": "Milly"}
HANDLE = {"alan": "Alan", "arjun": "Arjun", "adam": "Adam", "francesco": "Francesco",
          "milly": "Milly", "millie": "Milly", "lead": "Alan"}
CODE = re.compile(r"^(src|scripts|configs|tests|results|data|dashboard)/")
NOTE_RE = re.compile(r"collab/log/(?:(\d{8})-)?(\d{6})-([a-z]+)")

PTS = {"commit": 10, "note_commit": 2, "line_per": 15, "line_cap": 40,
       "note": 4, "task_done": 30, "task_claimed": 8}


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def who_author(s):
    s = s.lower()
    return next((p for pat, p in AUTHOR if re.search(pat, s)), None)


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def commits():
    raw = git("log", "--remotes=origin", "--no-merges", "--numstat",
              "--format=\x1e%H\x1f%an\x1f%ae\x1f%at\x1f%s")
    out, seen = [], set()
    for block in raw.split("\x1e")[1:]:
        head, *rest = block.strip("\n").split("\n")
        h, an, ae, at, subj = head.split("\x1f")
        files, add, dele = [], 0, 0
        for ln in rest:
            parts = ln.split("\t")
            if len(parts) != 3:
                continue
            a, d, f = parts
            files.append(f)
            if CODE.match(f) and a != "-":
                add += int(a); dele += int(d)
        person = who_author(an + " " + ae)
        if not person:
            pre = subj.split(":", 1)[0].strip().lower() if ":" in subj else ""
            person = PREFIX.get(pre)
        if not person:
            hs = {HANDLE.get(m.group(3)) for f in files if (m := NOTE_RE.match(f))}
            hs.discard(None)
            person = hs.pop() if len(hs) == 1 else None
        if not person and an == "Claude":
            person = "Francesco"
        if not person:
            continue
        sig = (person, add, dele, tuple(sorted(files)))
        if sig in seen:  # same patch cherry-picked onto another branch
            continue
        seen.add(sig)
        notes_only = files and all(f.startswith("collab/") for f in files)
        pts = PTS["note_commit"] if notes_only else PTS["commit"] + min(PTS["line_cap"], add // PTS["line_per"])
        out.append({"h": h[:7], "who": person, "t": int(at), "s": subj, "add": add,
                    "del": dele, "pts": pts, "kind": "notes" if notes_only else "code"})
    return out


def branches():
    return [b.strip() for b in git("branch", "-r", "--format=%(refname:short)").split()
            if b.strip() and not b.endswith("/HEAD")]


def notes(brs):
    seen = {}
    for b in brs:
        for f in git("ls-tree", "-r", "--name-only", b, "collab/log/").split():
            m = NOTE_RE.match(f)
            if not m or f in seen:
                continue
            who = HANDLE.get(m.group(3))
            if not who:
                continue
            day = m.group(1) or "20261206"
            t = datetime.strptime(day + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
            title = re.sub(r"-[0-9a-f]{8}\.md$|\.md$", "", f.split("/")[-1])
            title = re.sub(r"^\d{8}-\d{6}-[a-z]+-(claude|codex|agent)-|^\d{6}-[a-z]+-(agent-)?", "", title)
            text = git("show", f"{b}:{f}")
            lines = text.splitlines()
            head = next((l.lstrip("# ").strip() for l in lines if l.startswith("#")), title.replace("-", " "))
            body = " ".join(l.strip() for l in lines if l.strip() and not l.startswith("#") and not l.startswith("_20"))
            body = re.sub(r"[*`_]", "", body)
            seen[f] = {"who": who, "t": int(t.timestamp()), "s": head, "body": body[:420] + ("…" if len(body) > 420 else ""),
                       "agent": (re.search(r"-(claude|codex|agent)-", f) or [None, ""])[1], "file": f, "pts": PTS["note"]}
    return list(seen.values())


RANK = {"done": 4, "claimed": 3, "blocked": 2, "open": 1, "deferred": 0}


def tasks(brs):
    best = {}
    for b in brs:
        for f in git("ls-tree", "-r", "--name-only", b, "collab/tasks/").split():
            if not f.endswith(".md"):
                continue
            body = git("show", f"{b}:{f}")
            fm = dict(re.findall(r"^(\w+):\s*(.*)$", body.split("---")[1] if body.count("---") >= 2 else "", re.M))
            st = fm.get("status", "open")
            key = f.split("/")[-1]
            if key not in best or RANK.get(st, 0) > RANK.get(best[key]["status"], 0):
                owner = fm.get("owner", "-")
                best[key] = {"id": key[:-3], "title": fm.get("title", key), "status": st,
                             "who": HANDLE.get(owner.split("-")[0]) if owner != "-" else None,
                             "lane": fm.get("lane", "")}
    return list(best.values())


def build():
    subprocess.run(["git", "fetch", "-q", "--prune", "origin"], cwd=ROOT)
    brs = [b for b in branches() if b.startswith("origin/")]
    cs, ns, ts = commits(), notes(brs), tasks(brs)
    for t in ts:
        t["pts"] = PTS["task_done"] if t["status"] == "done" else PTS["task_claimed"] if t["status"] == "claimed" else 0
    data = {"generated": iso(time.time()), "people": PEOPLE, "points": PTS,
            "commits": sorted(cs, key=lambda c: c["t"]), "notes": sorted(ns, key=lambda n: n["t"]),
            "tasks": ts, "branches": len(brs)}
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(data))
    OUT.write_text(html)
    sig = f"{len(cs)}-{len(ns)}-{sum(c['t'] for c in cs)}-{sum(n['t'] for n in ns)}-" + "".join(t["status"][0] for t in sorted(ts, key=lambda t: t["id"]))
    (OUT.parent / "data.json").write_text(json.dumps({"sig": sig, "generated": data["generated"]}))
    html = html.replace("/*__SIG__*/\"\"", json.dumps(sig))
    OUT.write_text(html)
    tot = defaultdict(int)
    for e in cs + ns + [t for t in ts if t["who"]]:
        tot[e["who"]] += e["pts"]
    print(f"{OUT.relative_to(ROOT)}: {len(cs)} commits, {len(ns)} notes, {len(ts)} tasks | " +
          ", ".join(f"{k} {v}" for k, v in sorted(tot.items(), key=lambda x: -x[1])))


def loop(every):
    while True:
        try:
            build()
        except Exception as e:  # keep the board alive through a bad fetch
            print("build failed:", e)
        time.sleep(every)


if __name__ == "__main__":
    if "--serve" in sys.argv:
        import functools, http.server, threading
        port = int(sys.argv[sys.argv.index("--serve") + 1])
        build()
        threading.Thread(target=loop, args=(30,), daemon=True).start()
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT.parent))
        h.log_message = lambda *a: None
        print(f"live board: http://localhost:{port}/  (rebuilds every 30 s)")
        http.server.ThreadingHTTPServer(("", port), h).serve_forever()
    elif "--watch" in sys.argv:
        loop(int(sys.argv[sys.argv.index("--watch") + 1]))
    else:
        build()
