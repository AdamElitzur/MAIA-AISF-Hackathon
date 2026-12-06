"""Merge results/final/catalog/0N_*.{md,csv} into results/final/ALL_EXPERIMENTS.{md,csv}.

    python3 scripts/merge_catalog.py
"""
import csv, collections, pathlib, re

D = pathlib.Path("results/final/catalog")
COLS = "id,lane,owner,experiment,question,branch,path,models,route,cohort,n,result,ci,control,figure,command,status,notes".split(",")
rows = []
for p in sorted(D.glob("[0-9][0-9]_*.csv")):
    with open(p, newline="") as f:
        for r in csv.DictReader(f):
            r = {c: (r.get(c) or "").strip() for c in COLS}
            r["_src"] = p.name
            LANE = {"01": "injection: text route, e4, hub", "02": "injection: extensions (tab B)", "03": "injection: surge, headline (tab A)"}
            HUM = {"corruption": "Adam: corruption", "replay": "Alan: exact replay", "ablation": "Arjun: ablation", "loops": "Milly: loops", "board": "board-only"}
            r["lane"] = LANE.get(p.name[:2]) or HUM.get(r["lane"], r["lane"])
            rows.append(r)
# a late row whose notes contain "supersedes:<id>[,<id>]" replaces those earlier rows
import re as _re
sup = {i.strip() for r in rows for m in _re.findall(r"supersedes:\s*([A-Za-z0-9][\w\-]*(?:\s*,\s*[A-Za-z0-9][\w\-]*)*)", r["notes"]) for i in m.split(",") if i.strip()}
dropped = [r["id"] for r in rows if r["id"] in sup and "supersedes:" not in r["notes"]]
rows = [r for r in rows if not (r["id"] in sup and "supersedes:" not in r["notes"])]
print("superseded:", dropped)
with open("results/final/all_experiments.csv", "w", newline="") as f:
    w = csv.DictWriter(f, COLS + ["_src"]); w.writeheader(); w.writerows(rows)

st = collections.Counter(r["status"].lower() or "?" for r in rows)
lane = collections.Counter(r["lane"] or "?" for r in rows)
esc = lambda x: x.replace("|", "\\|").replace("\n", " ")
out = ["# All experiments: catalogue for the Lead", "",
       f"Every experiment result found on every branch (main, lane branches, the board), {len(rows)} rows. "
       "Built by four catalogue agents from committed files only; numbers are taken from each experiment's FINDINGS/README/RESULT "
       "and spot-checked against rows. Corrected values follow `results/final/CORRECTIONS.md`. Machine-readable: "
       "`results/final/all_experiments.csv`. Narrative and verification: `results/final/FINAL_RESULTS.md`. Deck source: "
       "`results/SHARED_RESULTS.md`. Corrections table: `results/final/CORRECTIONS.md`. All figures with captions: `FIGURES/README.md` (main). Rebuild: `python3 scripts/merge_catalog.py`.", "", "Status key: final = complete, numbers usable; partial = run or write-up incomplete; pilot = small or exploratory; null = no effect / floor / ceiling; stale = superseded, do not quote; excluded = failed a validity check or out of scope; failed = run failed; board-only = reported on the board, no committed file; not run = planned, never run.", "",
       "**Status counts:** " + ", ".join(f"{k} {v}" for k, v in st.most_common()), "",
       "**Rows by lane:** " + ", ".join(f"{k} {v}" for k, v in lane.most_common()), "",
       "## Index", "",
       "| id | experiment | owner | models · route · n | result [CI] | status | path |", "|---|---|---|---|---|---|---|"]
for r in rows:
    res = r["result"] + (f" [{r['ci']}]" if r["ci"] else "")
    out.append("| " + " | ".join(esc(x) for x in (r["id"], r["experiment"], r["owner"],
               f"{r['models']} · {r['route']} · {r['n']}", res, r["status"], f"`{r['path']}`")) + " |")
out += ["", "---", ""]
for p in sorted(D.glob("[0-9][0-9]_*.md")):
    t = p.read_text().strip()
    t = re.sub(r"^# ", "## ", t, count=1)
    out += [t.replace("\n# ", "\n## "), "", f"_source: `results/final/catalog/{p.name}`_", "", "---", ""]
pathlib.Path("results/final/ALL_EXPERIMENTS.md").write_text("\n".join(out))
print(f"rows {len(rows)}; status {dict(st)}; lanes {dict(lane)}")
