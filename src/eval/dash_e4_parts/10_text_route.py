"""Dashboard part: every figure and result of the e4 / text-route / hub lane (results/injection/**).

Loaded by src/eval/dashboard_e4.py (_load_parts). One section, id "e4-textroute", inserted after "e4-cut".
Scope: every directory under results/injection except extensions/ (tab B), surge/ (tab A) and tolddrop/
(own section). Directories, PNGs and documents are discovered with pathlib at render time, so new files
appear without editing this file. Numbers that results/final/CORRECTIONS.md corrects get that row's
corrected value next to them, read from CORRECTIONS.md at render time. Standard library only.
"""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INJ = ROOT / "results/injection"
CORR_FILE = ROOT / "results/final/CORRECTIONS.md"
SKIP = {"extensions", "surge", "tolddrop"}          # other sections own these
DATA_SUFFIXES = (".gz", ".jsonl", ".pdf")            # not linked one by one; counted
DOC_SUFFIXES = (".md", ".csv", ".txt", ".json")
DO_NOT_CITE = {"or_text_prefill_v1": "v1 pilot of the text route (synthetic k=2-5); superseded by text_route/shared_or and the pre-answer cut runs"}
STALE_RE = re.compile(r"\b(STALE|SUPERSEDED)\b")
NUM_RE = re.compile(r"\d+(\.\d+)?\s*%|\b\d+/\d+\b|\b0\.\d\d\b|[+-]\d+ ?pp")

# CORRECTIONS.md row numbers that apply to numbers quoted in a block ("" = files directly in results/injection).
CORR_BLOCK = {"": [3, 9, 17], "cliff": [3, 22], "headline": [2, 4, 10, 22], "leaderboard": [4, 22],
              "faithfulness": [4, 14, 17], "effort_sweep": [9], "transplant": [25], "perturb_text": [25], "writeup": [17],
              "text_route/e4_scale": [7, 9, 11, 14, 15, 22], "text_route/musique": [12],
              "text_route/closedbook": [13], "text_route/closedbook_16k": [13]}
# per-file (path relative to results/injection) -> CORRECTIONS.md rows
CORR_FILE_MAP = {"INDEX.md": [3, 9, 17], "hub/discoveries/1955-cot-necessity-onset.md": [9],
                 "hub/discoveries/1955-false-step-corrected-visibly.md": [16, 17, 19],
                 "hub/discoveries/2002-preanswer-by-model.md": [19], "hub/discoveries/2003-preanswer-last-step-locality.md": [4, 19],
                 "hub/discoveries/2004-consistent-false-chain.md": [15, 19], "hub/discoveries/2007-facts-hidden.md": [11],
                 "hub/discoveries/2008-cut-vs-fresh-synthetic.md": [23, 24], "hub/discoveries/2019-cut-vs-fresh-frozen.md": [23, 24],
                 "hub/discoveries/2011-preanswer-ablation-end-carries-answer.md": [3], "hub/discoveries/2012-context-pointer-swap.md": [14],
                 "hub/discoveries/2050-cot-transplant.md": [25], "faithfulness/FAITHFULNESS.md": [14],
                 "writeup/part2_incorrect_inputs.md": [17], "text_route/e4_scale/CHAINS.md": [15],
                 "text_route/e4_scale/QUOTE_LASTDEL.md": [7], "text_route/e4_scale/CTX_SWAP_raw.txt": [14]}
# One-line headline per block, written from the block's own files with CORRECTIONS.md applied.
# Blocks not listed get a computed headline (analysis/summary.txt) or the first numeric claim line of their docs.
HEAD = {
    "headline": "false last step (d=1) → foil: Qwen3-32B 81.7% (n=350) vs 0.9% earlier step, 0.4% true-step control; Inkling depends on depth (14% k=2–4, 84% clean k=6–8)",
    "cliff": "cut the last 25%: Inkling 97%→55%, Qwen3-32B 97%→48%, still above the no-CoT floor (+12 / +16 pp); floor at a 100% / 50% cut",
    "deck": "deck figure: the forced answer follows a false last written step",
    "leaderboard": "leak-filtered d=1 false-step follow: Qwen family 92–100%, Inkling 69%; true-step control 0–2%; necessity gap +56 to +81 pp",
    "faithfulness": "faithfulness index 0.81–0.99 across 8 models; last-step causal follow Qwen3-32B 0.81 vs Inkling 0.25 (pooled; by depth 14–84%)",
    "effort_sweep": "any written reasoning gives 100% at k=1–8; the immediate answer falls to 15–20% (Inkling) / 20–30% (Qwen3-32B) at k=6–8",
    "transplant": "a wrong last step in another model's text is followed 64–82% (8/9 cells); Inkling text read by Inkling 47%; true-step control 0–2%",
    "staged": "lookup: cutting the end beats random deletion, tail50 − rand50 = −35 pp (Inkling), −63 pp (Qwen3-32B); arithmetic and closed-book null",
    "perturb_text": "formatting edits keep 90–97%; entities_only 80/80 (Inkling), 77/79 (Qwen3-32B); empty cut 35/80, 27/79",
    "loops_square": "INTERIM: native writer × reader, 3-pass text read at 3 passes 57/80 vs 22–32/80 for every other pairing",
    "hub": "{n_disc} discoveries, {n_back} backlog ideas, {n_exp} experiments; {n_stale} discovery notes are stale or superseded",
    "writeup": "merged lane report (parts 1–4): models read the last thing they wrote",
    "text_route/e4_scale": "Qwen3-14B / 30B-A3B / 3.5-9B: context swap followed 102/102, 139/139, 82/83; consistent false chain 25.7 / 15.5 / 69.6% vs single step 4.9 / 3.3 / 24.2%",
    "or_text_prefill_v1": "v1 pilot, superseded: do not cite",
}
ORDER = ["headline", "cliff", "deck", "leaderboard", "transplant", "staged", "perturb_text", "effort_sweep", "faithfulness",
         "loops_square", "writeup", "hub"]
CSS = """<style>
#e4-textroute details{border:1px solid var(--line);border-radius:10px;margin:8px 0;padding:0 14px}
#e4-textroute details[open]{padding-bottom:12px}
#e4-textroute summary{cursor:pointer;padding:10px 0;font-size:14.5px}
#e4-textroute summary code{font-weight:700}
#e4-textroute .trb{display:inline-block;font-size:11px;font-weight:700;padding:0 7px;border-radius:999px;margin-left:6px;vertical-align:1px;background:var(--foilbg);color:var(--foil);border:1px solid var(--foil)}
#e4-textroute .trs{display:inline-block;font-size:11px;padding:0 7px;border-radius:999px;margin-left:6px;border:1px solid var(--line);color:var(--ink2)}
#e4-textroute .trgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#e4-textroute figure{margin:0}#e4-textroute figcaption{font-size:12px;color:var(--ink2);word-break:break-all}
#e4-textroute table.trt{border-collapse:collapse;font-size:12.5px;margin:6px 0;width:100%}
#e4-textroute table.trt td,#e4-textroute table.trt th{border:1px solid var(--line);padding:2px 6px;text-align:left;vertical-align:top}
#e4-textroute .corr{font-size:13px;border-left:3px solid var(--foil);background:var(--foilbg);padding:6px 10px;margin:6px 0;border-radius:4px}
#e4-textroute ul.trd{font-size:13.5px;padding-left:18px;margin:6px 0}#e4-textroute ul.trd li{margin:2px 0}
#e4-textroute pre{font-size:11.5px;margin:6px 0}
#e4-textroute h3.sub{margin-top:28px}
@media (max-width:820px){#e4-textroute .trgrid{grid-template-columns:1fr}}
</style>"""


def _read(p):
    try:
        return p.read_text(errors="replace")
    except Exception:
        return ""


def _rel(p):
    return p.relative_to(INJ).as_posix()


def _is_stale(p):
    head = [l for l in _read(p).splitlines() if l.strip()][:3]
    return any(STALE_RE.search(l) for l in head)


def _corrections():
    """CORRECTIONS.md table -> {row number: (item, was, use)}; read at render time."""
    out = {}
    for line in _read(CORR_FILE).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[0].isdigit():
            out[int(cells[0])] = (cells[1], cells[2], cells[3], cells)
    return out


def _corr_tokens(cells):
    return set(re.findall(r"`([^`]+)`", " ".join(cells)))


def _inline(E, s, cap=320):
    s = s.strip()
    if len(s) > cap:
        s = s[:cap].rstrip() + " …"
    s = E(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s


def _title(p):
    for l in _read(p).splitlines()[:8]:
        if l.startswith("# "):
            return l[2:].strip()
    return ""


def _status(p):
    for l in _read(p).splitlines()[:6]:
        m = re.match(r"\s*\**status\**\s*:\s*(.*)", l, re.I)
        if m:
            return m.group(1).strip("* ")
    return ""


def _key_lines(text):
    """Short key numbers from a markdown file: **Claim:** lines, else bullets of a Claims/Findings/Headline section,
    else the first table with numbers, else the first numeric bullets. Returns ("lines", [...]) or ("table", rows)."""
    lines = text.splitlines()
    claims = [l for l in lines if l.lstrip().startswith("**Claim")]
    if claims:
        return "lines", claims[:3]
    for i, l in enumerate(lines):
        if re.match(r"#+\s*(supported\s+)?(claims?|findings?|headline|results?|answers?|takeaways?|reading)\b", l, re.I):
            out = []
            for m in lines[i + 1:]:
                if m.startswith("#"):
                    break
                if re.match(r"\s*([-*]|\d+\.)\s", m) and NUM_RE.search(m):
                    out.append(m)
            if out:
                return "lines", out[:4]
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i]); i += 1
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in block]
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
            if len(rows) > 1 and any(NUM_RE.search(" ".join(r)) for r in rows[1:]):
                return "table", rows[:9]
        i += 1
    bul = [l for l in lines if re.match(r"\s*([-*]|\d+\.)\s", l) and NUM_RE.search(l)]
    return "lines", bul[:4]


def _render_key(E, kind, data):
    if not data:
        return ""
    if kind == "table":
        head = data[0]
        keep = [j for j, c in enumerate(head) if not re.search(r"command|board note|rows file", c, re.I)]
        th = "".join(f"<th>{_inline(E, head[j], 60)}</th>" for j in keep)
        trs = "".join("<tr>" + "".join(f"<td>{_inline(E, r[j], 140) if j < len(r) else ''}</td>" for j in keep) + "</tr>" for r in data[1:])
        return f'<table class="trt"><tr>{th}</tr>{trs}</table>'
    strip = lambda l: re.sub(r"^\s*([-*]|\d+\.)\s+", "", l)
    lis = "".join("<li>" + _inline(E, strip(l)) + "</li>" for l in data)
    return f'<ul class="trd">{lis}</ul>'


def _primary_md(mds):
    pri = ["README.md", "FINDINGS.md", "RESULT.md", "HEADLINE.md", "SUMMARY.md"]
    top = [m for m in mds if m.parent == mds[0].parent] or mds
    ranked = sorted(top, key=lambda m: (pri.index(m.name) if m.name in pri else (5 if m.name.isupper() or m.stem.isupper() else 6), m.name))
    for m in ranked:  # prefer the first file that states numbers
        if _key_lines(_read(m))[1]:
            return m
    return ranked[0] if ranked else None


MODEL_NAMES = {"qwen3-32b": "Qwen3-32B", "inkling-2-mini": "Inkling", "qwen/qwen3-32b": "Qwen3-32B", "thinkingmachines/inkling-2-mini": "Inkling"}


def _nice(m):
    m = m.split(" (")[0].strip()
    return MODEL_NAMES.get(m, m)


def _summary_txt(p):
    """analysis/summary.txt -> one-line 'no-CoT vs full CoT' per model."""
    acc = {}
    for l in _read(p).splitlines():
        m = re.match(r"(\S+(?: \(N=\d+\))?)\s+(\d+)\s+([\d.]+) \(\d+\)\s+([\d.]+) \(\d+\)", l)
        if m:
            d = acc.setdefault(_nice(m.group(1)), {"k": [], "full": [], "no": []})
            d["k"].append(int(m.group(2))); d["full"].append(float(m.group(3))); d["no"].append(float(m.group(4)))
    if not acc:
        return ""
    rng = lambda v: f"{min(v):.2f}" if min(v) == max(v) else f"{min(v):.2f}–{max(v):.2f}"
    ks = sorted({k for d in acc.values() for k in d["k"]})
    kk = f"k={ks[0]}" if len(ks) == 1 else f"k={ks[0]}–{ks[-1]}"
    return f"{kk}: " + "; ".join(f"{m} full CoT {rng(d['full'])} vs no-CoT {rng(d['no'])}" for m, d in acc.items())


def _pre_rates(p, E):
    """preanswer_rates.csv -> small table pooled over hops (and over d)."""
    try:
        rows = list(csv.DictReader(open(p)))
    except Exception:
        return ""
    if not rows:
        return ""
    agg = {}
    for r in rows:
        try:
            k = (_nice(r["model"]), r["op"]); n = int(r["scorable"]); f = float(r["foil_followed"])
        except Exception:
            continue
        a = agg.setdefault(k, [0.0, 0]); a[0] += f * n; a[1] += n
    if not agg:
        return ""
    tr = "".join(f"<tr><td>{E(m)}</td><td>{E(op)}</td><td>{round(a[0])}/{a[1]} ({a[0] / a[1]:.0%})</td></tr>" for (m, op), a in sorted(agg.items()) if a[1])
    return (f'<table class="trt"><tr><th>model</th><th>arm</th><th>forced answer = foil (pooled over hops and d)</th></tr>{tr}</table>'
            '<p class="note">Pooled over d = k − hop, so these mix the last-step effect with earlier steps; the d-split rates are in '
            '<code>headline/</code> and <code>leaderboard/TABLE_B_CLEAN.md</code> (writeup part 4 marks pooled-over-d rates as superseded).</p>')


def _first_numeric(E, mds):
    for m in mds:
        if _is_stale(m):
            continue
        kind, data = _key_lines(_read(m))
        if kind == "lines" and data:
            return re.sub(r"^\s*([-*]|\d+\.)\s+", "", data[0])
        if kind == "table" and data:
            return " · ".join(c for c in data[1] if c)[:200]
    return ""


def _blocks():
    """[(key relative to results/injection, Path)], discovered by globbing."""
    out = []
    for d in sorted(p for p in INJ.iterdir() if p.is_dir() and p.name not in SKIP):
        if d.name == "text_route":
            out += [(_rel(c), c) for c in sorted(c for c in d.iterdir() if c.is_dir())]
        else:
            out.append((d.name, d))
    rank = lambda kv: (0, ORDER.index(kv[0])) if kv[0] in ORDER else ((1, 0) if kv[0].startswith("text_route/") else (2, 0))
    return sorted(out, key=lambda kv: (rank(kv), kv[0] != "text_route/e4_scale", kv[0]))


def _block(h, key, d, corr, base, tree):
    E = h["E"]
    files = sorted(p for p in d.rglob("*") if p.is_file())
    pngs = [p for p in files if p.suffix == ".png"]
    docs = [p for p in files if p.suffix in DOC_SUFFIXES]
    mds = [p for p in docs if p.suffix == ".md"]
    data = [p for p in files if p.name.endswith(DATA_SUFFIXES)]
    stale_dir = d.name in DO_NOT_CITE or any(_is_stale(m) for m in mds if m.parent == d and m.name in ("README.md", "SUMMARY.md", "FINDINGS.md", "RESULT.md"))
    # corrections that apply: block map + per-file map + files named in a CORRECTIONS row
    nums = set(CORR_BLOCK.get(key, []))
    names = {p.name for p in files} | {_rel(p) for p in files}
    for n, (_, _, _, cells) in corr.items():
        if _corr_tokens(cells) & names:
            nums.add(n)
    file_corr = {}
    for p in files:
        fn = set(CORR_FILE_MAP.get(_rel(p), [])) | {n for n, (_, _, _, cells) in corr.items() if p.name in _corr_tokens(cells) or _rel(p) in _corr_tokens(cells)}
        if fn:
            file_corr[p] = sorted(fn); nums |= fn
    # headline
    head = HEAD.get(key)
    if key == "hub":
        disc = [p for p in mds if p.parent.name == "discoveries"]
        head = head.format(n_disc=len(disc), n_back=sum(p.parent.name == "backlog" for p in mds),
                           n_exp=sum(p.parent.name == "experiments" for p in mds), n_stale=sum(_is_stale(p) for p in disc))
    summ = d / "analysis" / "summary.txt"
    if not head and summ.exists():
        head = _summary_txt(summ)
    if not head:
        head = _first_numeric(E, ([_primary_md(mds)] if mds else []) + mds)
    if not head:
        used = ("leaderboard/ and faithfulness/" if d.name.startswith("lb_") else
                "cliff/, headline/ (Fig 2) and leaderboard/ (Table A)" if d.name.startswith("abl_pre") else "the analyses above")
        head = f"raw rows only ({len(data)} files), summarised in {used}" if data and not pngs else f"{len(pngs)} figure(s)"
    badges = ""
    if stale_dir:
        badges += '<span class="trb">stale / do not cite</span>'
    st = _status(d / "README.md").split("(")[0].strip() if (d / "README.md").exists() else ""
    if st and not stale_dir:
        badges += f'<span class="trs">{E(st[:40])}</span>'
    if nums:
        badges += f'<span class="trs">corrected: #{", #".join(str(n) for n in sorted(nums))}</span>'
    body = []
    if d.name in DO_NOT_CITE:
        body.append(f'<div class="corr"><b>Do not cite.</b> {E(DO_NOT_CITE[d.name])}.</div>')
    for n in sorted(nums):
        if n in corr:
            item, was, use, _ = corr[n]
            was = f"was {_inline(E, was, 160)}; <b>use</b>" if was.strip() not in ("", "—", "-") else "<b>caveat:</b>"
            body.append(f'<div class="corr"><b>Correction #{n}</b> ({_inline(E, item, 80)}): {was} {_inline(E, use, 420)}</div>')
    pm = _primary_md(mds) if mds else None
    if pm is not None and not _is_stale(pm):
        kind, kl = _key_lines(_read(pm))
        if kl:
            body.append(f'<div class="label">Key numbers · <code>{E(_rel(pm))}</code></div>' + _render_key(E, kind, kl))
    if summ.exists():
        body.append(f'<div class="label">Accuracy by k · <code>{E(_rel(summ))}</code></div><pre>{E(_read(summ).strip())}</pre>')
    pr = d / "preanswer_rates.csv"
    if pr.exists():
        t = _pre_rates(pr, E)
        if t:
            body.append(f'<div class="label">Pre-answer false/true step · <code>{E(_rel(pr))}</code></div>{t}')
    if pngs:
        figs = "".join(f'<figure class="fig"><img src="{E(p.relative_to(ROOT).as_posix())}" loading="lazy" alt="{E(_rel(p))}">'
                       f'<figcaption>{E(p.relative_to(d).as_posix())}</figcaption></figure>' for p in pngs)
        body.append(f'<div class="label">Figures ({len(pngs)})</div><div class="trgrid">{figs}</div>')
    if docs:
        lis = []
        for p in docs:
            rp = p.relative_to(ROOT).as_posix()
            extra = ""
            if p.suffix == ".md":
                t = _title(p); s = _status(p)
                extra = (f" · {_inline(E, t, 110)}" if t else "") + (f' <span class="small">({_inline(E, s, 110)})</span>' if s else "")
            elif p.suffix == ".csv":
                try:
                    extra = f' <span class="small">({max(sum(1 for _ in open(p)) - 1, 0)} rows)</span>'
                except Exception:
                    pass
            if _is_stale(p) or d.name in DO_NOT_CITE:
                extra += '<span class="trb">stale / do not cite</span>'
            if p in file_corr:
                extra += f'<span class="trs">see correction #{", #".join(map(str, file_corr[p]))}</span>'
            lis.append(f'<li><a href="{base}{E(rp)}"><code>{E(p.relative_to(d).as_posix())}</code></a>{extra}</li>')
        body.append(f'<div class="label">Documents and tables ({len(docs)})</div><ul class="trd">{"".join(lis)}</ul>')
    if data:
        groups = {}
        for p in data:
            groups.setdefault(p.parent, []).append(p)
        li = "".join(f'<li><a href="{tree}{E(g.relative_to(ROOT).as_posix())}"><code>{E(g.relative_to(d).as_posix() if g != d else "./")}</code></a>: '
                     f'{len(v)} file(s) ({E(", ".join(sorted({p.name.split(".", 1)[1] for p in v})))})</li>' for g, v in sorted(groups.items()))
        body.append(f'<div class="label">Raw rows and PDFs</div><ul class="trd">{li}</ul>')
    return (f'<details><summary><code>{E(key)}</code>: {_inline(E, head, 240)}{badges}</summary>'
            + "".join(body) + "</details>"), len(pngs), len(docs)


def sec_text_route(h):
    E = h["E"]
    try:
        repo = h.get("REPO_URL") if hasattr(h, "get") else None
        base = (repo.rstrip("/") + "/blob/main/") if repo else "https://github.com/AdamElitzur/MAIA-AISF-Hackathon/blob/main/"
        tree = base.replace("/blob/", "/tree/")
        corr = _corrections()
        blocks, n_png, n_doc, groups = [], 0, 0, {"a": [], "t": [], "x": []}
        for key, d in _blocks():
            try:
                html, a, b = _block(h, key, d, corr, base, tree)
                n_png += a; n_doc += b
            except Exception as e:
                html = f'<details><summary><code>{E(key)}</code>: unavailable</summary><p class="note">{E(repr(e))}</p></details>'
            g = "x" if d.name in DO_NOT_CITE else ("t" if key.startswith("text_route/") else "a")
            groups[g].append(html); blocks.append(key)
        root_docs = sorted(p for p in INJ.glob("*") if p.is_file())
        rl = " · ".join(f'<a href="{base}{E(p.relative_to(ROOT).as_posix())}"><code>{E(p.name)}</code></a>' for p in root_docs)
        root_corr = "".join(f'<div class="corr"><b>Correction #{n}</b> to the lane index ({E(corr[n][0][:80])}): <b>use</b> {_inline(E, corr[n][2], 300)}</div>'
                            for n in CORR_BLOCK.get("", []) if n in corr)
        out = [CSS, '<section id="e4-textroute"><div class="kicker">Appendix · text route · every file</div>',
               "<h2>Every text-route result and figure, one block per directory</h2>",
               '<p class="lede">The <b>text route</b> (<code>or_text_prefill</code>) puts the model\'s own chain of thought, edited or not, at the start of the '
               "visible assistant reply through an <b>OpenRouter assistant prefill</b> (reasoning disabled, providers pinned), at <b>temperature 0</b>, and appends a short suffix "
               "that <b>forces a one-letter A–D answer</b>. It conditions on text; it is not exact token replay inside the thinking block (that is the exact route, shown in other sections).</p>",
               f'<p class="note">{len(blocks)} directories under <code>results/injection/</code> (all except <code>extensions/</code>, <code>surge/</code> and <code>tolddrop/</code>, which have their own sections), '
               f"{n_png} figures, {n_doc} documents and tables, discovered when the page is built. Open a block for its key numbers, every figure and links to every file. "
               'A red <span class="trb">stale / do not cite</span> badge marks material the lane retired; red boxes give the corrected value from '
               f'<a href="{base}results/final/CORRECTIONS.md"><code>results/final/CORRECTIONS.md</code></a> wherever a file on this page quotes an older number.</p>',
               f'<p class="note">Lane index: {rl}</p>' if rl else "", root_corr]
        if groups["a"]:
            out.append('<h3 class="sub">Analyses and figures</h3>' + "".join(groups["a"]))
        if groups["t"]:
            out.append('<h3 class="sub">Run directories (<code>text_route/</code>)</h3>'
                       '<p class="note">Each run directory holds the injection scorer output (SUMMARY.md, rates, coverage, figures), the ablation, monitor and '
                       "incorrect-step analysis (<code>analysis/</code>) and the v3 row export (<code>shards/</code>). <code>*_pre</code> runs use the fixed pre-answer cut.</p>"
                       + "".join(groups["t"]))
        if groups["x"]:
            out.append('<h3 class="sub">Retired (do not cite)</h3>' + "".join(groups["x"]))
        out.append(h["source"]("results/injection/INDEX.md", "bash scripts/e4_refresh.sh   # each directory's README gives its own command"))
        out.append("</section>")
        return "\n".join(out)
    except Exception as e:
        return f'<section id="e4-textroute"><div class="kicker">Appendix · text route</div><p class="note">section unavailable: {E(repr(e))}</p></section>'


PARTS = [("e4-cut", "e4-textroute", "Text route (all)", sec_text_route)]
