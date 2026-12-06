#!/usr/bin/env python3
"""Build the team leaderboard: dashboard/index.html (self-contained).

Scores work that is still standing, not activity volume:

- code:    hand-written lines that survive at some branch tip (git blame across
           every origin branch, de-duplicated by origin commit + line), blank and
           comment lines excluded, credited to the commit that wrote them.
- results: run directories under results/ that contain a figure, credited to
           whoever first added the figure; a written summary adds a bonus.
- data:    frozen dataset files under data/.
- notes:   board notes weighted by type (finding/handoff/checkpoint/decision
           count, chatter barely does), at most a few per person per 15 minutes.
- tasks:   only tasks marked done with a result. Claims earn nothing.

Excluded: generated rows (results CSV/JSONL), notes-sync commits, merges,
cherry-picked duplicates, rewritten or deleted code, and this dashboard.

    python3 dashboard/build.py                # fetch + build once
    python3 dashboard/build.py --serve 8000   # live: rebuild every 30 s, serve on :8000
    python3 dashboard/build.py --watch 30     # rebuild every 30 s without serving
"""
import json, re, subprocess, sys, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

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
AUTHOR = [(r"alan|coolbluealan", "Alan"), (r"arjun", "Arjun"), (r"adam", "Adam"),
          (r"francesco|hamcoderfran", "Francesco"), (r"jiachen|milly|millie", "Milly")]
PREFIX = {"actor": "Alan", "lead": "Alan", "replay": "Alan", "ablation": "Arjun",
          "data": "Adam", "inject": "Adam", "injection": "Francesco", "eval": "Francesco",
          "milly": "Milly", "millie": "Milly", "loops": "Milly"}
HANDLE = {"alan": "Alan", "arjun": "Arjun", "adam": "Adam", "francesco": "Francesco",
          "milly": "Milly", "millie": "Milly", "lead": "Alan"}

CODE_DIR = re.compile(r"^(src|scripts|configs|tests)/")
CODE_EXT = {".py", ".sh", ".yaml", ".yml", ".toml", ".js", ".ts", ""}
CODE_SKIP = re.compile(r"/fixtures/|\.jsonl$|__init__\.py$")
FIG = re.compile(r"\.(png|svg|pdf)$")
SUMMARY = re.compile(r"(^|/)(summary[^/]*|readme\.md)$", re.I)
NOTE_RE = re.compile(r"collab/log/(?:(\d{8})-)?(\d{6})-([a-z]+)(?:-(claude|codex|agent))?-([a-z]+)?")

PTS = {
    "code_commit": 2,         # per commit that still has surviving code
    "lines_per_pt": 10,       # surviving non-blank, non-comment lines per point
    "result": 15, "result_doc": 5,
    "dataset": 15,
    "note": {"finding": 6, "handoff": 6, "checkpoint": 4, "decision": 4, "failure": 3},
    "note_other": 1, "note_window": 900, "note_window_max": 3,
    "task_done": 20,
}


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def attribute(an, ae, subj, files):
    s = (an + " " + ae).lower()
    p = next((p for pat, p in AUTHOR if re.search(pat, s)), None)
    if not p and ":" in subj:
        p = PREFIX.get(subj.split(":", 1)[0].strip().lower())
    if not p:
        hs = {HANDLE.get(m.group(3)) for f in files if (m := NOTE_RE.match(f))} - {None}
        p = hs.pop() if len(hs) == 1 else None
    if not p and an == "Claude":
        p = "Francesco"  # unlabeled Claude sessions on this repo are Francesco's
    return p


def is_code(f):
    return bool(CODE_DIR.match(f)) and PurePosixPath(f).suffix in CODE_EXT and not CODE_SKIP.search(f)


def branches():
    return [b for b in git("branch", "-r", "--format=%(refname:short)").split()
            if b.startswith("origin/") and b != "origin/HEAD" and "/" in b[7:] or b == "origin/main"]


def commit_index():
    """sha -> commit info for every non-merge commit on any origin branch."""
    raw = git("log", "--remotes=origin", "--no-merges", "--name-only",
              "--format=\x1e%H\x1f%an\x1f%ae\x1f%at\x1f%s\x1f%(trailers:key=Claude-Session,valueonly,separator=%x20)")
    idx = {}
    for block in raw.split("\x1e")[1:]:
        head, *files = block.strip("\n").split("\n")
        h, an, ae, at, subj, sess = head.split("\x1f")
        files = [f for f in files if f]
        who = attribute(an, ae, subj, files)
        # One agent = one Claude session, or one human/Codex identity.
        agent = ("claude:" + sess.split("session_")[-1][:12]) if an == "Claude" and sess.strip() else f"{who}:{an}"
        idx[h] = {"h": h[:7], "who": who, "t": int(at), "s": subj, "agent": agent,
                  "code": any(is_code(f) for f in files), "live": 0}
    return idx


def surviving_lines(brs, idx):
    """Blame every code file at every branch tip; count each origin line once,
    and each distinct line of text once per person (copied files don't double)."""
    seen, texts = set(), set()
    for b in brs:
        for f in git("ls-tree", "-r", "--name-only", b).split("\n"):
            if not is_code(f):
                continue
            raw = git("blame", "-w", "-M", "--line-porcelain", b, "--", f)
            sha = orig = path = None
            for ln in raw.split("\n"):
                if re.match(r"^[0-9a-f]{40} \d+ \d+", ln):
                    sha, orig = ln.split()[:2]
                elif ln.startswith("filename "):
                    path = ln[9:]
                elif ln.startswith("\t"):
                    code = ln[1:].strip()
                    if not code or code.startswith(("#", "//", '"""', "'''")):
                        continue
                    key = (sha, path, orig)
                    if key in seen or sha not in idx:
                        continue
                    seen.add(key)
                    tk = (idx[sha]["who"], code)
                    if tk in texts:
                        continue
                    texts.add(tk)
                    idx[sha]["live"] += 1


def first_adds():
    """path -> sha of the earliest commit that added it."""
    raw = git("log", "--remotes=origin", "--no-merges", "--diff-filter=A", "--reverse",
              "--name-only", "--format=\x1e%H")
    first = {}
    for block in raw.split("\x1e")[1:]:
        h, *files = block.strip("\n").split("\n")
        for f in files:
            if f and f not in first:
                first[f] = h
    return first


def cited_paths():
    """Paths the team's curated pages cite: a result counts only if it made the deck."""
    out = set()
    for page in ("results/SHARED_RESULTS.md", "results/NARRATIVE.md"):
        for p in re.findall(r"`([^`\s]+)`", git("show", f"origin/main:{page}")):
            p = p.split(" ")[0].rstrip("*")
            for k, v in {"e4_scale/": "results/injection/text_route/e4_scale/",
                         "extensions/": "results/injection/extensions/",
                         "text_route/": "results/injection/text_route/",
                         "injection/": "results/injection/", "headline/": "results/injection/headline/",
                         "leaderboard/": "results/injection/leaderboard/", "hub/": "results/injection/hub/",
                         "loops_square/": "results/injection/loops_square/",
                         "transplant/": "results/injection/transplant/"}.items():
                if p.startswith(k):
                    p = v + p[len(k):]
                    break
            if p.startswith("results/"):
                out.add(p.rstrip("/"))
    return out


def results_and_data(brs, idx, first):
    cited = cited_paths()
    files = set()
    for b in brs:
        files.update(git("ls-tree", "-r", "--name-only", b, "results/", "data/").split("\n"))
    runs = defaultdict(list)
    for f in files:
        if f.startswith("results/") and FIG.search(f):
            d = str(PurePosixPath(f).parent)
            d = re.sub(r"/(analysis|figures?|plots?)$", "", d)
            runs[d].append(f)
    out, families = [], set()
    # Variants of one experiment (x_pre, x_16k, x_v2) earn the full credit once;
    # later variants earn only the documentation bonus.
    def family(d):
        return re.sub(r"(_pre|_\d+k|_v\d+|_rerun\d*)+$", "", d)
    for d, figs in sorted(runs.items(), key=lambda kv: min((idx[first[f]]["t"] for f in kv[1] if f in first and first[f] in idx), default=0)):
        shas = [first[f] for f in figs if f in first and first[f] in idx]
        if not shas:
            continue
        c = min((idx[s] for s in shas), key=lambda c: c["t"])
        documented = any(SUMMARY.search(f) for f in files if f.startswith(d + "/"))
        if not c["who"]:
            continue
        fam = family(d)
        variant = fam in families
        families.add(fam)
        is_cited = any(p == d or p.startswith(d + "/") or d.startswith(p + "/") or f"{p}" in figs for p in cited)
        out.append({"kind": "result", "who": c["who"], "t": c["t"], "s": d.replace("results/", ""),
                    "figs": len(figs), "doc": documented, "variant": variant, "cited": is_cited,
                    "agent": c["agent"],
                    "pts": (0 if variant else PTS["result"]) + (PTS["result_doc"] if documented else 0)})
    for f in files:
        if re.match(r"^data/[^/]+\.(jsonl|json|csv)$", f) and "manifest" not in f and f in first and first[f] in idx:
            c = idx[first[f]]
            if c["who"]:
                out.append({"kind": "dataset", "who": c["who"], "t": c["t"], "s": f, "pts": PTS["dataset"], "agent": c["agent"]})
    return out


def notes(brs):
    seen = {}
    for b in brs:
        for f in git("ls-tree", "-r", "--name-only", b, "collab/log/").split("\n"):
            m = NOTE_RE.match(f)
            if not m or f in seen or not HANDLE.get(m.group(3)):
                continue
            day = m.group(1) or "20261206"
            t = datetime.strptime(day + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
            kind = (m.group(5) or "message") if m.group(4) else "message"
            text = git("show", f"{b}:{f}")
            lines = text.splitlines()
            head = next((l.lstrip("# ").strip() for l in lines if l.startswith("#")), f)
            body = " ".join(l.strip() for l in lines if l.strip() and not l.startswith(("#", "_20")))
            body = re.sub(r"[*`_]", "", body)
            seen[f] = {"who": HANDLE[m.group(3)], "t": int(t.timestamp()), "s": head, "kind": kind,
                       "agent": m.group(4) or "", "words": len(body.split()),
                       "body": body[:420] + ("…" if len(body) > 420 else "")}
    ns = sorted(seen.values(), key=lambda n: n["t"])
    # Weight by type; a near-empty note counts as chatter; rate-limit bursts.
    window = defaultdict(list)
    for n in ns:
        n["substantive"] = n["kind"] in PTS["note"] and n["words"] >= 25
        n["pts"] = PTS["note"][n["kind"]] if n["substantive"] else PTS["note_other"]
        window[(n["who"], n["t"] // PTS["note_window"])].append(n)
    for group in window.values():  # keep the best few per window, not the first few
        for n in sorted(group, key=lambda n: -n["pts"])[PTS["note_window_max"]:]:
            n["pts"] = 0
    return ns


RANK = {"done": 4, "claimed": 3, "blocked": 2, "open": 1, "deferred": 0}


def tasks(brs):
    best = {}
    for b in brs:
        for f in git("ls-tree", "-r", "--name-only", b, "collab/tasks/").split("\n"):
            if not f.endswith(".md"):
                continue
            body = git("show", f"{b}:{f}")
            fm = dict(re.findall(r"^(\w+):\s*(.*)$", body.split("---")[1] if body.count("---") >= 2 else "", re.M))
            st, key = fm.get("status", "open"), f.split("/")[-1]
            if key not in best or RANK.get(st, 0) > RANK.get(best[key]["status"], 0):
                owner = fm.get("owner", "-")
                res = fm.get("result", "-").strip()
                best[key] = {"id": key[:-3], "title": fm.get("title", key), "status": st,
                             "who": HANDLE.get(owner.split("-")[0]) if owner != "-" else None,
                             "result": res if res not in ("-", "") else None}
    for t in best.values():
        t["pts"] = PTS["task_done"] if t["status"] == "done" and t["result"] else 0
    return list(best.values())


def raw_volume():
    """What a naive line count would have credited, for the exclusions panel."""
    add = defaultdict(int)
    for ln in git("log", "--remotes=origin", "--no-merges", "-M", "--numstat", "--format=").split("\n"):
        p = ln.split("\t")
        if len(p) == 3 and p[0] != "-":
            add["code" if is_code(p[2]) else "generated" if p[2].startswith(("results/", "data/")) else "other"] += int(p[0])
    return dict(add)


def build():
    subprocess.run(["git", "fetch", "-q", "--prune", "origin"], cwd=ROOT)
    brs = branches()
    idx = commit_index()
    surviving_lines(brs, idx)
    first = first_adds()
    cs = []
    for c in idx.values():
        if c["who"] and c["code"] and c["live"] > 0:
            c["pts"] = PTS["code_commit"] + round(c["live"] / PTS["lines_per_pt"])
            cs.append(c)
    arts, ns, ts = results_and_data(brs, idx, first), notes(brs), tasks(brs)
    agents = defaultdict(set)
    for e in cs + arts:
        agents[e["who"]].add(e["agent"])
    data = {"generated": datetime.now(timezone.utc).isoformat(), "people": PEOPLE, "points": PTS,
            "commits": sorted(cs, key=lambda c: c["t"]), "artifacts": sorted(arts, key=lambda a: a["t"]),
            "notes": ns, "tasks": ts, "branches": len(brs),
            "agents": {k: len(v) for k, v in agents.items()},
            "raw": {"commits": len(idx), "notes": len(ns), "added": raw_volume(),
                    "live": sum(c["live"] for c in cs)}}
    sig = "|".join([str(len(idx)), str(sum(c["live"] for c in cs)), str(len(arts)), str(len(ns)),
                    "".join(t["status"][0] for t in sorted(ts, key=lambda t: t["id"]))])
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(data)).replace('/*__SIG__*/""', json.dumps(sig))
    OUT.write_text(html)
    (OUT.parent / "data.json").write_text(json.dumps({"sig": sig, "generated": data["generated"]}))
    tot = defaultdict(int)
    for e in cs + arts + ns + [t for t in ts if t["who"]]:
        tot[e["who"]] += e["pts"]
    print(f"{OUT.relative_to(ROOT)}: {len(cs)} live code commits, {len(arts)} results/datasets, {len(ns)} notes | " +
          ", ".join(f"{k} {v}" for k, v in sorted(tot.items(), key=lambda x: -x[1])), flush=True)


def loop(every):
    while True:
        try:
            build()
        except Exception as e:  # keep the board alive through a bad fetch
            print("build failed:", e, flush=True)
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
