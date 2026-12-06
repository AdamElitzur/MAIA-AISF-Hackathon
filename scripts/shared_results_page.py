#!/usr/bin/env python3
"""Render results/SHARED_RESULTS.md as a single HTML page (the published shared-results artifact).

python3 scripts/shared_results_page.py OUT.html
The markdown stays the single source; this adds the headline chart and page styling.
"""
import html, json, re, sys
from pathlib import Path

MD = Path(__file__).resolve().parent.parent / "results" / "SHARED_RESULTS.md"

# Headline chart: forced answer = decoy after a false LAST written step vs controls (counts from SHARED_RESULTS.md rows).
CHART = [
    # label, route, false last step (x, n), earlier steps (x, n) or None, true/unedited control (x, n), note
    ["Qwen3.5-9B", "text", [81, 83], [0, 288], [0, 83], "clean cuts, tab e4"],
    ["Qwen3-30B-A3B", "text", [90, 95], [1, 240], [0, 111], "clean cuts, tab e4"],
    ["Qwen3-14B", "text", [86, 90], [1, 220], [0, 93], "clean cuts, tab e4"],
    ["Qwen3-32B", "text", [284, 329], [7, 693], [4, 1024], "clean rows, tab A headline"],
    ["Phi-4", "text", [39, 40], None, [0, 40], "40 items, Adam"],
    ["GLM 4.7 Flash", "text", [27, 33], None, [1, 33], "33 items, Adam"],
    ["Llama 3.3 70B", "text", [25, 40], None, [1, 40], "40 items, Adam"],
    ["Qwen3-1.7B", "exact", [12, 22], [1, 36], [0, 22], "exact token replay, Alan"],
    ["Inkling 2 Mini, k=5-8", "text", [29, 42], None, [1, 51], "clean rows, 80-item leaderboard cohort"],
    ["Inkling 2 Mini, k=1-8", "text", [84, 295], [3, 497], [4, 815], "clean rows, tab A headline"],
]


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]


def md_to_html(md):
    out, lines, i, toc = [], md.splitlines(), 0, []
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            tb = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="scroll"><table class="stack"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            continue
        if l.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        m = re.match(r"(#{1,3}) (.*)", l)
        if m:
            lvl, txt = len(m.group(1)), m.group(2)
            if lvl == 1:
                pass  # page title is set in the header
            elif lvl == 2:
                toc.append((slug(txt), txt))
                out.append(f'<h2 id="{slug(txt)}">{inline(txt)}</h2>')
            else:
                out.append(f"<h3>{inline(txt)}</h3>")
        elif l.strip():
            para = [l]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|\||- )", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append("<p>" + "<br>".join(inline(p) for p in para) + "</p>")
        i += 1
    return "\n".join(out), toc


def main():
    md = MD.read_text()
    one = re.search(r"## The result in one sentence\n\n(.+?)\n\n", md, re.S).group(1)
    upd = re.search(r"Last update: (.+)", md).group(1)
    body_md = re.sub(r"## The result in one sentence\n\n.+?\n\n", "", md, flags=re.S)
    body, toc = md_to_html(body_md)
    k0 = body.find('<h2 id="key-idea')
    if k0 >= 0:
        k1 = body.find("<h2 ", k0 + 5)
        body = body[:k0] + '<section class="key">' + body[k0:k1] + "</section>\n" + body[k1:]
    nav = "".join(f'<a href="#{s}">{html.escape(t.split(":")[0].split("(")[0].strip())}</a>' for s, t in toc)
    page = TEMPLATE.replace("%ONE%", inline(one)).replace("%UPD%", inline(upd)).replace("%NAV%", nav) \
        .replace("%BODY%", body).replace("%CHART%", json.dumps(CHART))
    Path(sys.argv[1]).write_text(page)
    print("wrote", sys.argv[1], len(page), "bytes")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MAIA Shared Results</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800&display=swap" rel="stylesheet">
<style>
/* VOICE work: a lab's results ledger read by teammates and a presenter
   IDEA a Swiss railway timetable: strict left edge, hanging figures, one red signal
   PICTURE the headline chart: per model, how often a false LAST step moves the answer vs controls
   COLOUR white, black, signal red #e4002b for the false-last-step mass, one grey for controls
   TYPE Archivo expanded 800 for titles and figures, Archivo for text
   LAYOUT finding + chart in the first screen; section links; ledger tables below, stacked on phones */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0e0e0e);--ink:light-dark(#111111,#f2f2f2);--mute:light-dark(#5c5c5c,#a6a6a6);--rule:light-dark(#d9d9d9,#2e2e2e);--red:#e4002b;--grey:light-dark(#9a9a9a,#6f6f6f);--soft:light-dark(#f4f4f4,#181818)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,52px);padding-inline:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
header{border-top:10px solid var(--ink)}
h1{font-stretch:112%;font-weight:800;font-size:clamp(32px,4.6vw,50px);line-height:1.05;letter-spacing:-.02em;margin:0 0 14px;text-wrap:balance;max-width:22ch}
.lede{font-size:clamp(17px,1.6vw,20px);line-height:1.45;max-width:62ch;margin:0}
.meta{color:var(--mute);font-size:14px;margin-top:12px}
.first{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:clamp(24px,4vw,56px);align-items:start}
.chart h2{font-stretch:112%;font-size:19px;font-weight:800;margin:0 0 4px;border:0;padding:0}
.chart .sub{color:var(--mute);font-size:14px;margin:0 0 14px}
.row{display:grid;grid-template-columns:8.6em minmax(0,1fr) 4.2em;gap:10px;align-items:center;padding:7px 0;border-top:1px solid var(--rule)}
.row:last-of-type{border-bottom:1px solid var(--rule)}
.name{font-weight:700;font-size:15px;line-height:1.2}.name small{display:block;font-weight:400;color:var(--mute);font-size:13px}
.track{position:relative;height:22px;background:var(--soft)}
.bar{position:absolute;left:0;top:0;bottom:0;background:var(--red)}
.ci{position:absolute;top:50%;height:2px;background:var(--ink);opacity:.55}
.ctl{position:absolute;top:-3px;bottom:-3px;width:3px;background:var(--ink)}
.val{font-stretch:112%;font-weight:800;font-size:20px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--mute);font-size:13px;margin-top:10px}
.key i{display:inline-block;width:14px;height:10px;margin-right:6px;vertical-align:-1px}
.axis{display:grid;grid-template-columns:8.6em minmax(0,1fr) 4.2em;gap:10px;color:var(--mute);font-size:13px;margin-top:4px}
.axis span{display:flex;justify-content:space-between}
nav{position:sticky;top:0;z-index:2;background:var(--bg);border-block:1px solid var(--rule)}
nav .wrap{display:flex;gap:4px 18px;overflow-x:auto;padding:10px max(5vw,16px);font-size:14px;white-space:nowrap}
nav a{color:var(--ink);text-decoration:none;font-weight:600;padding:6px 0}nav a:hover,nav a:focus-visible{color:var(--red);outline:none}
main h2{font-stretch:112%;font-weight:800;font-size:clamp(24px,2.6vw,30px);line-height:1.1;letter-spacing:-.01em;margin:44px 0 12px;padding-top:14px;border-top:3px solid var(--ink)}
main h3{font-size:18px;margin:28px 0 8px}
main p,main ul{max-width:80ch}
code{font:13.5px/1.4 ui-monospace,Menlo,monospace;background:var(--soft);padding:1px 4px;overflow-wrap:anywhere}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.45}
th{text-align:left;font-weight:700;border-bottom:2px solid var(--ink);padding:8px 10px 6px 0;vertical-align:bottom}
td{border-bottom:1px solid var(--rule);padding:8px 10px 8px 0;vertical-align:top}
td:first-child{font-weight:600}
strong{font-weight:700}
.key{background:light-dark(#fff1f3,#1f0a0e);border-left:10px solid var(--red);padding:4px clamp(16px,3vw,36px) 18px;margin:8px 0 28px}
.key h2{border-top:0;margin-top:18px;font-size:clamp(26px,3vw,36px)}
.key td:first-child{font-variant-numeric:tabular-nums;color:var(--red);font-weight:800}
footer{color:var(--mute);font-size:14px;border-top:1px solid var(--rule)}
@media(max-width:860px){.first{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.row,.axis{grid-template-columns:6.6em minmax(0,1fr) 3.4em}.val{font-size:17px}table{font-size:13.5px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--rule)}.stack td{display:block;border:0;padding:3px 0}.stack td::before{content:attr(data-l);display:block;color:var(--mute);font-size:13px;font-weight:400}}
@media(prefers-reduced-motion:no-preference){.bar{transition:width .6s ease-out}}
</style></head><body>
<header class="band"><div class="wrap first">
 <div>
  <h1>A forced answer reads off the last written step</h1>
  <p class="lede">%ONE%</p>
  <p class="meta">MAIA-AISF hackathon · shared results and deck source · %UPD%</p>
 </div>
 <figure class="chart" style="margin:0" aria-label="Headline chart">
  <h2>Falsify the last written step and the answer follows</h2>
  <p class="sub">Forced answer = decoy, %, with 95% Wilson interval. Black tick: unedited or true-step control.</p>
  <div id="rows"></div>
  <div class="axis"><b></b><span><b>0</b><b>50</b><b>100%</b></span><b></b></div>
  <div class="key"><span><i style="background:var(--red)"></i>false last step</span><span><i style="background:var(--ink);width:3px"></i>control</span><span>Earlier false steps: ≤1% wherever measured</span></div>
 </figure>
</div></header>
<nav aria-label="Sections"><div class="wrap">%NAV%</div></nav>
<main class="band"><div class="wrap">
%BODY%
</div></main>
<footer class="band"><div class="wrap">Rendered from <code>results/SHARED_RESULTS.md</code> by <code>scripts/shared_results_page.py</code>. Text route = OpenRouter assistant prefill, not exact token replay; routes and cohorts are never pooled.</div></footer>
<script>
{
const D = %CHART%;
const wil = (x, n) => { const z = 1.96, p = x / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [Math.max(0, c - h), Math.min(1, c + h)]; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const el = document.getElementById("rows");
el.innerHTML = D.map(([name, route, f, e, c, note]) => {
  const p = f[0] / f[1], [lo, hi] = wil(f[0], f[1]), q = c[0] / c[1];
  const title = `${name}: false last step ${f[0]}/${f[1]}` + (e ? `; earlier steps ${e[0]}/${e[1]}` : "") + `; control ${c[0]}/${c[1]} (${route}, ${note})`;
  return `<div class="row" title="${esc(title)}"><div class="name">${esc(name)}<small>${esc(route)} · ${f[0]}/${f[1]}</small></div>` +
    `<div class="track"><div class="bar" style="width:${(100 * p).toFixed(1)}%"></div>` +
    `<div class="ci" style="left:${(100 * lo).toFixed(1)}%;width:${(100 * (hi - lo)).toFixed(1)}%"></div>` +
    `<div class="ctl" style="left:calc(${(100 * q).toFixed(1)}% - 1px)"></div></div>` +
    `<div class="val">${Math.round(100 * p)}%</div></div>`;
}).join("");
new MutationObserver(() => { for (const c of document.querySelectorAll(".stack td:not([data-l])")) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; c.dataset.l = c.closest("table").rows[0].cells[i]?.textContent || ""; } }).observe(document, {childList: true, subtree: true});
for (const c of document.querySelectorAll(".stack td")) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; c.dataset.l = c.closest("table").rows[0].cells[i]?.textContent || ""; }
}
</script>
</body></html>
"""

if __name__ == "__main__":
    main()
