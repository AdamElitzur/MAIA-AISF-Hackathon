"""Dashboard part: the four human lanes (Adam, Alan, Arjun, Milly), as committed.

Loaded by src/eval/dashboard_e4.py (PARTS). Everything is discovered at render time:
  catalogue rows   results/final/all_experiments.csv (lanes below) + results/final/catalog/07-10_*.csv (late rows win by id)
  figures          every PNG under each lane's result dirs, plus PNGs named in that lane's catalogue rows
  links            every .md and .csv (and summary/manifest files) under the lane dirs
A PNG that another section already shows is listed by name with that section, not repeated.
Standard library only; any failure renders a short note instead of the section.
"""
import csv, html, importlib.util, inspect, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPO = "https://github.com/AdamElitzur/MAIA-AISF-Hackathon/blob/main/"
SELF = Path(__file__).resolve()
E = html.escape

LANES = [
    ("Adam", "Shared puzzles and corruption: repeated false steps, same-text readers, held-out puzzles",
     {"corruption", "Adam: corruption"}, "07_", ["results/corruption", "data"],
     ["src/data", "src/inject/injection.py"]),
    ("Alan", "Exact Qwen3-1.7B capture and replay; cross-model bounded transfer",
     {"replay", "Alan: exact replay"}, "08_", ["results/replay", "configs/actor", "results/injection/extensions/foreign_budget"],
     ["src/exp/capture.py", "src/exp/replay.py"]),
    ("Arjun", "Masks and ablation analysis",
     {"ablation", "Arjun: ablation"}, "09_", ["results/ablation"],
     ["src/exp/ablation.py", "src/eval/ablation.py"]),
    ("Milly", "Native Inkling varloop runs: square, forced pre-answer, native, prompt swap, steps removed, text route",
     {"loops", "Milly: loops"}, "10_", ["results/loops"],
     ["src/loops"]),
]
KEY_FILES = re.compile(r"(\.md|\.csv|summary\.json|summary\.txt|manifest\.json|engines\.json|gate\.json|cohort\.json)$")
STYLE = """<style>
#e4-humanlanes details.hl{border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}
#e4-humanlanes details.hl>summary{cursor:pointer;font-size:16px}
#e4-humanlanes .hlwrap{overflow-x:auto}
#e4-humanlanes table.hl{border-collapse:collapse;font-size:12px;width:100%;margin:8px 0}
#e4-humanlanes table.hl td,#e4-humanlanes table.hl th{border-bottom:1px solid var(--line);padding:5px 7px;vertical-align:top;text-align:left}
#e4-humanlanes table.hl td.m{font-size:11px;color:var(--ink2);max-width:220px}
#e4-humanlanes table.hl td.r{min-width:260px}
#e4-humanlanes tr.flag td{background:rgba(236,70,71,.06)}
#e4-humanlanes .st{font-weight:700;white-space:nowrap}
#e4-humanlanes .st.bad{color:#ec4647}
#e4-humanlanes .st.warn{color:#b26b00}
#e4-humanlanes .hlgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
#e4-humanlanes .hlgrid img{width:100%;border:1px solid var(--line);border-radius:6px;background:#fff}
#e4-humanlanes .cap{font-size:12px;color:var(--ink2);word-break:break-all}
@media (max-width:820px){#e4-humanlanes .hlgrid{grid-template-columns:1fr}}
</style>"""


def _rel(p):
    return str(Path(p).resolve().relative_to(ROOT))


def _csv(p):
    f = ROOT / p
    return list(csv.DictReader(open(f, newline="", encoding="utf-8"))) if f.is_file() else []


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _rows():
    """{lane name: [row dicts]} from the catalogue, late catalog rows override by id."""
    out = {}
    base = _csv("results/final/all_experiments.csv")
    for name, _, lanes, late_prefix, _, _ in LANES:
        rows = [dict(r) for r in base if r.get("lane", "") in lanes]
        idx = {r.get("id"): i for i, r in enumerate(rows)}
        for f in sorted((ROOT / "results/final/catalog").glob(late_prefix + "*.csv")):
            for r in _csv(_rel(f)):
                r = dict(r, _src=f.name)
                if r.get("id") in idx:
                    rows[idx[r["id"]]] = r
                else:
                    idx[r.get("id")] = len(rows); rows.append(r)
        out[name] = rows
    superseded = set()
    for rows in out.values():
        for r in rows:
            superseded.update(m.strip() for m in re.findall(r"supersedes:\s*([\w\-]+)", r.get("notes", "") or ""))
    return out, superseded


def _flag(r, superseded):
    """(status label, css class, reason) with the agreed overrides."""
    st = (r.get("status") or "").strip()
    blob = " ".join(r.get(k, "") or "" for k in ("id", "experiment", "path", "models", "notes"))
    if "exact continuation" in (r.get("experiment") or "").lower() or "CORRECTIONS #20" in blob:
        return "EXCLUDED", "bad", "identity gate failed (0/4 pairs); CORRECTIONS row 20: no exact continuation outcome"
    if "qwen17-frozen-pilot" in blob:
        return f"{st or 'pilot'} · DO NOT CITE", "warn", "qwen17-frozen-pilot: 3/8 traces censored at the token cap; superseded by qwen17-frozen-heldout-k1-k5"
    if st.lower() in ("excluded", "failed"):
        return st.upper(), "bad", ""
    if r.get("id") in superseded:
        return f"{st} · superseded", "warn", "superseded by a later catalogue row"
    if st.lower() in ("stale", "not run", "board-only", "pilot", "partial"):
        return st, "warn", ""
    return st, "", ""


def _shown_elsewhere(h):
    """{path: {section ids}} for every img src / link on the rest of the page, rebuilt from the other builders."""
    if h.get("_e4_humanlanes_scan"):
        return {}
    h["_e4_humanlanes_scan"] = True
    htmls = []
    try:
        try:  # base sections, in the order build() lists them
            src = inspect.getsource(h["build"])
        except Exception:
            src = (ROOT / "src/loops/dashboard.py").read_text()
        line = next((l for l in src.splitlines() if re.match(r"\s*parts\s*=\s*\[", l)), "")
        for n in re.findall(r"(sec_\w+)\(\)", line):
            try:
                htmls.append(h[n]())
            except Exception:
                pass
        try:  # tab e4 sections and the other dash_e4_parts
            e4 = _load(ROOT / "src/eval/dashboard_e4.py", "dash_e4_hl_scan")
            for _, _, _, fn in e4.PLAN:
                try:
                    htmls.append(fn(h))
                except Exception:
                    pass
        except Exception:
            pass
        for f in sorted((ROOT / "src/eval/dash_e4_parts").glob("[0-9]*.py")):
            if f.resolve() == SELF:
                continue
            try:
                for _, _, _, fn in _load(f, f"dash_e4_hl_scan_{f.stem}").PARTS:
                    try:
                        htmls.append(fn(h))
                    except Exception:
                        pass
            except Exception:
                pass
        try:  # extensions lane
            ext = _load(ROOT / "src/cot/ext/dashboard_ext.py", "dash_ext_hl_scan")
            htmls += ext.extend([], [], h)[0]
        except Exception:
            pass
    finally:
        h.pop("_e4_humanlanes_scan", None)
    shown = {}
    for s in htmls:
        for chunk in re.split(r"(?=<section )", s or ""):
            m = re.search(r'<section id="([^"]+)"', chunk)
            sid = m.group(1) if m else "?"
            for p in re.findall(r'(?:src|href)="([^"]+)"', chunk):
                p = p.split("/blob/main/", 1)[-1].split("#")[0]
                if p.startswith(("results/", "data/", "configs/", "src/")):
                    shown.setdefault(p, set()).add(sid)
    return shown


def _files(dirs):
    out = []
    for d in dirs:
        p = ROOT / d
        if p.is_file():
            out.append(d)
        elif p.is_dir():
            out += sorted(_rel(f) for f in p.rglob("*") if f.is_file() and not any(x.startswith(".") for x in f.relative_to(ROOT).parts))
    return out


def _row_figs(rows):
    figs = []
    for r in rows:
        for fld in ("figure", "path"):
            for p in re.findall(r"(results/[\w./\-]+?\.png)", r.get(fld, "") or ""):
                if (ROOT / p).is_file():
                    figs.append(p)
    return figs


def _lane(h, name, blurb, rows, superseded, dirs, code, shown):
    files = _files(dirs)
    missing = [d for d in dirs if not (ROOT / d).exists()]
    pngs = sorted(set(f for f in files if f.endswith(".png")) | set(_row_figs(rows)))
    new = [p for p in pngs if p not in shown]
    old = [p for p in pngs if p in shown]
    # (a) catalogue table
    trs = []
    nflag = 0
    for r in rows:
        lab, cls, why = _flag(r, superseded)
        nflag += cls == "bad" or "DO NOT CITE" in lab
        note = f'<div class="small">{E(why)}</div>' if why else ""
        trs.append(f'<tr class="{"flag" if cls == "bad" else ""}"><td><b>{E(r.get("experiment", ""))}</b><div class="small"><code>{E(r.get("id", ""))}</code></div></td>'
                   f'<td class="m">{E(r.get("models", ""))}</td><td class="m">{E(r.get("route", ""))}</td><td class="m">{E(r.get("n", ""))}</td>'
                   f'<td class="r">{E(r.get("result", ""))}</td><td class="m">{E(r.get("ci", ""))}</td>'
                   f'<td><span class="st {cls}">{E(lab)}</span>{note}</td></tr>')
    table = (f'<div class="hlwrap"><table class="hl"><tr><th>experiment</th><th>models</th><th>route</th><th>n</th><th>result</th><th>CI</th><th>status</th></tr>{"".join(trs)}</table></div>'
             if trs else '<p class="note">No catalogue rows for this lane.</p>')

    # (b) figures not shown elsewhere
    def cap(p):
        refs = [r for r in rows if p in (r.get("figure", "") or "") or (r.get("path", "") and p.startswith((r.get("path") or "").split(";")[0].strip().rstrip("/") + "/"))]
        tags = []
        for r in refs:
            lab, cls, _ = _flag(r, superseded)
            tags.append(f'<code>{E(r.get("id", ""))}</code>' + (f' <span class="st {cls}">{E(lab)}</span>' if cls else ""))
        if "qwen17-frozen-pilot" in p and not any("DO NOT CITE" in t for t in tags):
            tags.append('<span class="st warn">DO NOT CITE (pilot)</span>')
        return f'<div class="cap"><a href="{p}">{E(p)}</a>{" · " + ", ".join(tags) if tags else ""}</div>'
    figs = "".join(f'<div><img src="{E(p)}" alt="{E(Path(p).name)}" loading="lazy">{cap(p)}</div>' for p in new)
    figs = f'<div class="hlgrid">{figs}</div>' if figs else '<p class="note">Every figure in this lane is already shown elsewhere on the page.</p>'
    olds = ", ".join(f'<a href="{p}"><code>{E(p)}</code></a> (in <a href="#{sorted(shown[p])[0]}">§{E(", ".join(sorted(shown[p])))}</a>)' for p in old)
    olds = f'<p class="small">Already on this page: {olds}</p>' if olds else ""

    # (c) links
    keys = [f for f in files if KEY_FILES.search(f)]
    li = "".join(f'<li><a href="{REPO}{f}"><code>{E(f)}</code></a>' + (' <span class="small">(also linked above)</span>' if f in shown else "") + "</li>" for f in keys)
    codes = [c for c in code if (ROOT / c).exists()]
    code_html = ", ".join(f'<a href="{REPO}{c}"><code>{E(c)}</code></a>' for c in codes)
    miss = f'<p class="small">Not present in this checkout: {", ".join("<code>" + E(d) + "</code>" for d in missing)}.</p>' if missing else ""
    summary = (f"<b>{E(name)}</b> · {E(blurb)} <span class=\"small\">· {len(rows)} catalogue rows"
               f"{f' ({nflag} excluded / do-not-cite)' if nflag else ''} · {len(new)} figures new here, {len(old)} shown elsewhere · {len(keys)} files</span>")
    return f"""<details class="hl"><summary>{summary}</summary>
<div class="label">Catalogue rows</div>{table}
<div class="label">Figures not shown elsewhere on this page</div>{figs}{olds}
<div class="label">Write-ups and data</div><ul class="small">{li or "<li>none</li>"}</ul>{miss}
<p class="small">Code: {code_html or "none found"}.</p>
</details>""", len(rows), len(new), len(old), len(keys)


def sec_human_lanes(h):
    try:
        rows, superseded = _rows()
        shown = _shown_elsewhere(h)
        blocks, stats = [], []
        for name, blurb, _, _, dirs, code in LANES:
            b, nr, nn, no, nk = _lane(h, name, blurb, rows[name], superseded, dirs, code, shown)
            blocks.append(b); stats.append(f"{name} {nr}")
        src = h["source"]("results/final/all_experiments.csv", "python3 scripts/merge_catalog.py") if "source" in h else ""
        return f"""
<section id="e4-humanlanes">{STYLE}<div class="kicker">Lane results · Adam · Alan · Arjun · Milly</div>
<h2>Every result from the four human lanes, as committed</h2>
<p class="lede">These are the lane owners' results, shown as committed: their catalogue rows, every figure the rest of this page does not already show, and links to each write-up and data file.
The owners may replace this view with their own section.</p>
<p class="note">Rows per lane: {E(", ".join(stats))}. Rows marked <span class="st bad">EXCLUDED</span> must not be quoted: the exact continuation injection failed its identity gate (<code>results/final/CORRECTIONS.md</code> row 20).
The <code>qwen17-frozen-pilot</code> run is <span class="st warn">do not cite</span>; quote <code>qwen17-frozen-heldout-k1-k5</code> instead. Late rows from <code>results/final/catalog/07–10_*.csv</code> replace earlier rows with the same id.</p>
{"".join(blocks)}
{src}
</section>"""
    except Exception as e:
        return f'<section id="e4-humanlanes"><div class="kicker">Lane results</div><p class="note">section unavailable: {E(repr(e))}</p></section>'


PARTS = [("e4-samples", "e4-humanlanes", "Adam · Alan · Arjun · Milly", sec_human_lanes)]
