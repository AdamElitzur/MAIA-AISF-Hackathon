"""Every experiment row from results/final/all_experiments.csv, plus the corrections table."""
import csv
import html as _html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = "https://github.com/AdamElitzur/MAIA-AISF-Hackathon/blob/main/"
COL = {"final": "#1a7f37", "partial": "#b7791f", "pilot": "#1f6feb", "null": "#6e7781", "stale": "#cf222e",
       "excluded": "#cf222e", "failed": "#cf222e", "board-only": "#8250df", "not run": "#b0b7c0"}
CSS = """<style>
#e4-allrows table{border-collapse:collapse;font-size:11px;width:100%}
#e4-allrows th,#e4-allrows td{border:1px solid #d0d7de;padding:2px 5px;vertical-align:top;text-align:left}
#e4-allrows th{position:sticky;top:0;background:#f3f4f6;z-index:2}
#e4-allrows .bd{color:#fff;border-radius:8px;padding:0 6px;white-space:nowrap}
#e4-allrows details{margin:8px 0}#e4-allrows summary{cursor:pointer;font-weight:600}
#e4-allrows #e4-filter{width:100%;max-width:420px;padding:4px 8px;margin:6px 0}
</style>"""
JS = """<script>(function(){var i=document.getElementById('e4-filter');if(!i)return;
i.addEventListener('input',function(){var q=i.value.toLowerCase();
document.querySelectorAll('#e4-allrows tr.e4r').forEach(function(r){r.style.display=r.textContent.toLowerCase().indexOf(q)<0?'none':'';});});})();</script>"""


def _cells(line):
    line = line.strip().strip("|")
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def _inline(E, s):
    s = s.replace("\\|", "|")
    parts = re.split(r"(`[^`]*`)", s)
    return "".join(f"<code>{E(p[1:-1])}</code>" if p.startswith("`") and p.endswith("`") and len(p) > 1 else E(p) for p in parts)


def _corrections(E):
    p = ROOT / "results/final/CORRECTIONS.md"
    lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip().startswith("|")]
    if len(lines) < 3:
        return "<p>No corrections table found.</p>"
    head = _cells(lines[0])
    body = [_cells(l) for l in lines[2:]]
    th = "".join(f"<th>{E(c)}</th>" for c in head)
    tr = "".join("<tr>" + "".join(f"<td>{_inline(E, c)}</td>" for c in row) + "</tr>" for row in body)
    return f'<table class="e4corr"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def sec_allrows(h):
    E = h["E"]
    try:
        with open(ROOT / "results/final/all_experiments.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        lanes = {}
        for r in rows:
            lanes.setdefault(r["lane"], []).append(r)
        out = []
        for lane, rs in lanes.items():
            trs = []
            for r in rs:
                st = r["status"].strip()
                badge = f'<span class="bd" style="background:{COL.get(st, "#6e7781")}">{E(st)}</span>'
                path = re.split(r"[;\s,]+", r["path"].strip())[0] if r["path"].strip() else ""
                plink = f'<a href="{BASE}{E(path)}"><code>{E(path)}</code></a>' if path else ""
                mr = " · ".join(x for x in (r["models"], r["route"]) if x)
                res = r["result"] + (f" [{r['ci']}]" if r["ci"] else "")
                tds = [E(r["id"]), E(r["experiment"]), E(mr), E(r["n"]), E(res), E(r["control"]), badge, plink]
                trs.append('<tr class="e4r">' + "".join(f"<td>{t}</td>" for t in tds) + "</tr>")
            out.append(f"<details open><summary>{E(lane)} ({len(rs)})</summary><table><thead><tr>"
                       "<th>id</th><th>experiment</th><th>models · route</th><th>n</th><th>result [ci]</th>"
                       "<th>control</th><th>status</th><th>path</th></tr></thead><tbody>"
                       + "".join(trs) + "</tbody></table></details>")
        tables = "".join(out)
        total = len(rows)
    except Exception as e:
        tables, total = f"<p>Could not load the catalogue: {E(str(e))}</p>", 0
    try:
        corr = _corrections(E)
    except Exception as e:
        corr = f"<p>Could not load corrections: {E(str(e))}</p>"
    links = [("results/compiled/HUMAN_SUMMARY.md", "the single plain-language summary"),
             ("FIGURES/index.html", "every figure, on GitHub"),
             ("results/final/SUMMARY.md", "final summary"),
             ("results/final/FINAL_RESULTS.md", "full write-up"),
             ("results/compiled/CLAIMS_CHECK.md", "claims check")]
    ls = "".join(f'<li><a href="{BASE}{p}"><code>{p}</code></a>: {d}</li>' for p, d in links)
    return f"""{CSS}
<section id="e4-allrows"><div class="kicker">9c · Corrections</div>
<h2>Numbers that changed on recount</h2>
<p class="lede">Every catalogued experiment ({total} rows) is listed in the UI tab's "Every result" section at the end of the page and in <a href="{BASE}results/final/ALL_EXPERIMENTS.md"><code>results/final/ALL_EXPERIMENTS.md</code></a>. These are the values that changed when the section writers recounted from committed rows.</p>
<p><b>Quote the "use" column.</b></p>
{corr}
<div class="label">Read next</div><ul>{ls}</ul>
{h["source"]("results/final/all_experiments.csv", "python3 scripts/merge_catalog.py")}
</section>"""


def _safe(h):
    try:
        return sec_allrows(h)
    except Exception as e:
        return f'<section id="e4-allrows"><h2>Every result</h2><p>Unavailable: {h["E"](str(e))}</p></section>'


PARTS = [("e4-catalog", "e4-allrows", "Corrections", _safe)]
