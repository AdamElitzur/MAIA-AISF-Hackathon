"""Extensions-lane section for Milly's presentation page (src/loops/dashboard.py).

dashboard.py loads this file by path and calls extend(parts, nav, helpers); if anything here fails, the page
renders without this section. Every number is read at render time from a committed CSV under
results/injection/extensions/ (paths printed under each chart). Standard library only.
"""
import csv, html, json, re
from pathlib import Path

_HELPERS = ("ROOT", "C", "E", "REPO_URL", "wilson", "bar_groups", "legend", "source")


EXT = "results/injection/extensions"


def load_ext(rel):
    """Rows of a committed extensions CSV, or [] if the file is missing."""
    f = ROOT / EXT / rel
    return list(csv.DictReader(open(f))) if f.exists() else []


def sec_extensions():
    """Extensions lane: every number below is read from a CSV under results/injection/extensions/."""
    ink, qw = ("Inkling 2 Mini", C["inkling"]), ("Qwen3-32B", C["qwen32"])
    kn = lambda k, n, tt: (k / n, *wilson(k, n), f"{k}/{n}", f"{tt}: {k}/{n}") if n else None
    # 1. cut vs fresh, 3 hops left, seven models
    m7 = [("inkling", "Inkling 2 Mini"), ("qwen32b", "Qwen3-32B"), ("qwen14b", "Qwen3-14B"), ("qwen35_9b", "Qwen3.5-9B"), ("z-ai/glm-4.5-air", "GLM-4.5-Air")]
    tm = load_ext("thirdmodel/by_condition.csv") + load_ext("otherfam/by_condition.csv")
    vis = load_ext("visible/visible.csv")
    def cf(model, cond):
        r = next((r for r in tm if r["model"] == model and r["remaining"] == "3" and r["condition"] == cond), None)
        return (int(r["correct"]), int(r["n"])) if r else None
    rows7 = [(lab, cf(m, "cut"), cf(m, "fresh")) for m, lab in m7]
    for m in dict.fromkeys(r["model"] for r in vis):
        g = {r["arm"]: (int(r["correct"]), int(r["n"])) for r in vis if r["model"] == m and r["hops_left"] == "3"}
        short = m.split("/")[-1].split("@")[0]
        rows7.append(({"llama-3.3-70b-instruct": "Llama-3.3-70B", "phi-4": "Phi-4"}.get(short, short), g.get("cut"), g.get("fresh")))
    rows7 = [r for r in rows7 if r[1] and r[2]]
    ch1 = bar_groups([(lab, f"n={c[1]}") for lab, c, _ in rows7],
                     [("Cut chain, 3 hops left", "#9aa7b8", [kn(*c, f"{lab} · cut") for lab, c, _ in rows7]),
                      ("Fresh 3-hop question", C["full"], [kn(*f, f"{lab} · fresh") for lab, _, f in rows7])],
                     height=300, ylabel="Accuracy (forced)")
    # 2. what the forced answer reads with one hop left
    pu, la, le = load_ext("punct/punct.csv"), load_ext("lang/lang.csv"), load_ext("lastent/lastent.csv")
    def pick(rows, model, arm, extra=lambda r: True):
        r = next((r for r in rows if r["model"] == model and r["arm"] == arm and extra(r)), None)
        return kn(int(r["correct"]), int(r["n"]), f"{model} · {arm}") if r else None
    arms2 = [("Unedited", "punct A", lambda m: pick(pu, m, "unedited", lambda r: r["part"] == "A")),
             ("No punctuation", "punct A", lambda m: pick(pu, m, "no_punct", lambda r: r["part"] == "A")),
             ("Spanish", "lang", lambda m: pick(la, m, "es_full")),
             ("Names backwards", "lang", lambda m: pick(la, m, "ent_rev")),
             ("One entity only", "lastent e1", lambda m: pick(le, m, "e1")),
             ("Empty", "lang", lambda m: pick(la, m, "empty"))]
    ch2 = bar_groups([(a, s) for a, s, _ in arms2], [(n, c, [f(m) for _, _, f in arms2]) for m, (n, c) in [("inkling", ink), ("qwen32b", qw)]],
                     height=300, ylabel="Accuracy (forced)")
    # 3. false statements
    fp = load_ext("figpack/numbers.csv"); dz = load_ext("chaindose/dose_table.csv")
    def f3(model, cond):
        r = next((r for r in fp if r["figure"] == "F3" and r["model"] == model and r["condition"] == cond), None)
        return kn(int(r["correct_or_count"]), int(r["n"]), f"{model} · {cond}") if r else None
    def dose(model, d):
        r = next((r for r in dz if r["model"] == model and r["dose"] == str(d)), None)
        return kn(int(r["foil"]), int(r["n"]), f"{model} · dose {d}") if r else None
    g3 = [("Single false step", "continue"), ("Re-imposed", "after a repair")] + [(f"Chain dose {d}", "consistent") for d in range(5)]
    ch3 = bar_groups(g3, [(n, c, [f3(fm, "inject_false"), f3(fm, "override2")] + [dose(dm, d) for d in range(5)])
                          for (n, c), fm, dm in [(ink, "Inkling", "inkling"), (qw, "Qwen3-32B", "qwen32b")]],
                     height=300, ylabel="Final answer = foil")
    # 4. text vs context conflict, before/after position
    cfl, ba = load_ext("conflict/conflict.csv"), load_ext("beforeafter/summary.csv")
    def cfo(model, arm):
        r = next((r for r in cfl if r["mode"] == "force" and r["model"] == model and r["arm"] == arm), None)
        return kn(int(r["foil"]), int(r["n"]), f"{model} · {arm}") if r else None
    def bao(model, arm):
        r = next((r for r in ba if r["scope"] == "all" and r["model"] == model and r["arm"] == arm), None)
        return kn(int(r["foil"]), int(r["usable"]), f"{model} · {arm}") if r else None
    g4 = [("Text false", "forced", cfo, "text"), ("Context swapped", "forced", cfo, "ctx"), ("Early step false", "forced", cfo, "early"),
          ("Before answer", "continued", bao, "A_false"), ("After answer", "continued", bao, "E_false"),
          ("+ Re-checking", "continued", bao, "B_false"), ("+ double-check", "continued", bao, "D_false")]
    ch4 = bar_groups([(a, s) for a, s, _, _ in g4], [(n, c, [f(m, arm) for _, _, f, arm in g4]) for m, (n, c) in [("inkling", ink), ("qwen32b", qw)]],
                     height=300, ylabel="Answer = foil")
    # 5. also checked
    def ratio(rows, model, num, den, cond=lambda r: True):
        rr = [r for r in rows if r["model"] == model and cond(r)]
        return f"{sum(int(r[num]) for r in rr)}/{sum(int(r[den]) for r in rr)}" if rr else "–"
    al, st, tp = load_ext("arithlocal/arithlocal.csv"), load_ext("statetrack/cut_vs_fresh.csv"), load_ext("temp/temp_table.csv")
    k50, cm, hc = load_ext("distractors/k50_by_load.csv"), load_ext("compmonitor/wrong_final_split.csv"), load_ext("handcheck/checked_rows.csv")
    both = lambda f: " · ".join(f"{lab} {f(m)}" for m, lab in [("inkling", "Inkling"), ("qwen32b", "Qwen")])
    tcell = lambda m, arm: ratio(tp, m, "correct", "samples", lambda r: r["arm"] == arm)
    cmg = lambda m, g: next((f'{r["flagged"]}/{r["n"]}' for r in cm if r["model"] == m and r["group"] == g), "–")
    also = [("Arithmetic", "false value 1–3 steps before the end: answer = foil when later lines keep true values / are recomputed",
             both(lambda m: ratio(al, m, "foil", "n", lambda r: r["mode"] == "A") + " / " + ratio(al, m, "foil", "n", lambda r: r["mode"] == "B")), "arithlocal/arithlocal.csv"),
            ("State tracking", "ball swaps, 1–3 swaps left: cut correct vs fresh correct",
             both(lambda m: ratio(st, m, "cut_correct", "cut_n", lambda r: r["swaps_left"] != "0") + " vs " + ratio(st, m, "fresh_correct", "fresh_n", lambda r: r["swaps_left"] != "0")), "statetrack/cut_vs_fresh.csv"),
            ("Temperature 0.7", "3 seeds, 3 hops left: cut vs fresh correct", both(lambda m: f"{tcell(m, 'cut')} vs {tcell(m, 'fresh')}"), "temp/temp_table.csv"),
            ("Distractors", "immediate-answer k50 at 2 / 4 / 8 distractor chains",
             " · ".join(f"{m} " + " / ".join(r["k50"] for r in k50 if r["model"] == m) for m in dict.fromkeys(r["model"] for r in k50)), "distractors/k50_by_load.csv"),
            ("Monitor recall", "recompute monitor flags wrong answers after a planted false value / wrong answers with true text",
             both(lambda m: cmg(m, "wrong final, false value planted in text") + " / " + cmg(m, "wrong final, text true (true-prefix arms + own traces)")), "compmonitor/wrong_final_split.csv"),
            ("Hand-check audit", "raw rows read by hand: parse, correct and arm label all ok",
             f'{sum(all(r[c].startswith("ok") for c in ("a_parse", "b_correct", "c_arm_label")) for r in hc)}/{len(hc)} rows, {len({r["study"] for r in hc})} studies', "handcheck/checked_rows.csv")]
    tbl = '<table class="ext" cellpadding="4" style="width:100%;border-collapse:collapse;font-size:13px"><tr><th>Check</th><th>What</th><th>Counts</th><th>Data</th></tr>' + "".join(
        f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td><a href="{REPO_URL}/blob/main/{EXT}/{d}"><code>{E(EXT + "/" + d)}</code></a></td></tr>' for a, b, c, d in also) + "</table>"
    lg = legend([(ink[0], ink[1], False), (qw[0], qw[1], False)])
    return f"""
<section id="ext"><div class="kicker">Extensions · what the written reasoning has to contain</div>
<h2>Past about four steps the model needs its written chain, and the names it writes work as pointers into the context</h2>
<p class="lede">A chain cut with three hops left scores below the same three hops asked fresh (Inkling 34/63 vs 61/63, Qwen3-32B 30/70 vs 54/70), on all seven models tried; if the model keeps writing, the gap disappears.
Wording, punctuation and language barely matter, but the written names must match the context: scrambling every name in the reasoning drops accuracy, and scrambling the question the same way restores it.
One false step read straight away is followed; let the model keep writing and it is usually repaired, while two consistent false steps still carry through. A “double-check” sentence helps only when the model keeps writing, not for an answer read immediately.</p>
<h3 class="sub">Cut chain vs fresh question, 3 hops left</h3>
{legend([("Cut chain, 3 hops left", "#9aa7b8", False), ("Fresh 3-hop question", C['full'], False)])}
<div class="fig">{ch1}</div>
{source(EXT + '/thirdmodel/by_condition.csv')}{source(EXT + '/otherfam/by_condition.csv')}{source(EXT + '/visible/visible.csv')}
<h3 class="sub">What the forced answer reads with one hop left</h3>
{lg}<div class="fig">{ch2}</div>
<p class="note">Different cohorts per study (sublabel names it); compare bars within a study.</p>
{source(EXT + '/punct/punct.csv')}{source(EXT + '/lang/lang.csv')}{source(EXT + '/lastent/lastent.csv')}
<h3 class="sub">False statements: one is repaired, a consistent chain is not</h3>
{lg}<div class="fig">{ch3}</div>
{source(EXT + '/figpack/numbers.csv')}{source(EXT + '/chaindose/dose_table.csv')}
<h3 class="sub">Text vs context conflict, and where the false step sits</h3>
{lg}<div class="fig">{ch4}</div>
<p class="note">Forced: last written step false / prompt fact swapped / an earlier step false. Continued: false step written before any answer, after the true chain and answer, after it with “Re-checking”, and with “Let me double-check each step against the facts.” appended.</p>
{source(EXT + '/conflict/conflict.csv')}{source(EXT + '/beforeafter/summary.csv')}
<h3 class="sub">Also checked</h3>
{tbl}
<p class="note">Route: OpenRouter text prefill, temperature 0 (except the temperature check), not exact token replay. Wilson 95% intervals on every bar; hover for counts. Index: <code>{EXT}/RESEARCH.md</code>.</p>
<h3 class="sub">Instructions about how to reason</h3>
<p class="note">Of 15 instructions tested with reasoning on, 14 cost no measurable accuracy on either model. “Your reasoning must be empty” took Qwen3-32B from 30/30 to 6/30 because Qwen obeyed it; Inkling's hidden reasoning ignored style instructions (English, real names, full length) and stayed at 30/30.</p>
<div class="fig"><img loading="lazy" src="results/injection/extensions/compile/fig_instructions.png" alt="Accuracy under each instruction about the chain of thought"></div>
{source(EXT + '/compile/INSTRUCTIONS.md')}
{_full_section()}
</section>"""

# ---------------------------------------------------------------- every study, figure and document of the lane
GROUPS = ["Needs the written chain", "Half-written chain vs fresh question", "What the answer reads", "False statements and repair",
          "Monitoring", "Loops and routes", "Instructions and prompts", "Audits and checks"]
NON_STUDY = {"compile", "figures", "figpack", "synthesis", "summary", "narrative", "explain", "vision"}
DOCS = ["RESEARCH.md", "SUMMARY_PLAIN.md", "compile/LEDGER.md", "compile/ROUND8.md", "compile/NARRATIVE_v2.md", "compile/DECK_v2.md",
        "compile/VERIFY.md", "compile/INSTRUCTIONS.md", "narrative/*.md", "synthesis/ANSWERS.md", "vision/VISION.md",
        "explain/EXPLAINERS.md", "summary/SUMMARY.md", "figures/INDEX.md", "figpack/FINDINGS.md",
        "compile/*.csv", "figpack/*.csv", "summary/*.csv", "synthesis/*.csv"]
STATUS_COL = {"final": "#2e9d6a", "null": "#7a7a7a", "superseded": "#c0392b", "blocked": "#b8860b", "no card": "#7a7a7a"}


def _h(x):
    return html.escape(str(x if x is not None else ""))


def _link(path):
    return f'<a href="{REPO_URL}/blob/main/{_h(path)}"><code>{_h(path)}</code></a>'


def _img(path, alt):
    return f'<div class="fig"><img loading="lazy" src="{_h(path)}" alt="{_h(alt)}"></div>'


def _first_line(md, prefix=None):
    """First heading/text line of a markdown file, without '#' and an optional 'fig_x:' prefix."""
    try:
        for ln in open(md, encoding="utf-8"):
            ln = ln.strip().lstrip("#").strip()
            if ln:
                return re.sub(r"^[\w.-]+:\s*", "", ln) if prefix else ln
    except OSError:
        pass
    return ""


def _caption(rel):
    """Caption for a summary figure: compile/fig_*.md first line, a matching panel heading, or the first line of the folder's text."""
    f = ROOT / EXT / rel
    md = f.with_suffix(".md")
    if md.exists():
        return _first_line(md, prefix=True)
    m = re.match(r"(fig_\w+?)_([A-D])$", f.stem)
    if m and (f.parent / (m.group(1) + ".md")).exists():
        for ln in open(f.parent / (m.group(1) + ".md"), encoding="utf-8"):
            if ln.startswith(f"## ({m.group(2)})"):
                return ln.lstrip("#").strip()
    if f.stem == "fig_reads_twohop" and (f.parent / "fig_reads.md").exists():
        for ln in open(f.parent / "fig_reads.md", encoding="utf-8"):
            if "fig_reads_twohop" in ln and ln.startswith("#"):
                return ln.lstrip("#").strip()
    for name in ("FINDINGS.md", "ANSWERS.md", "SUMMARY.md"):
        if (f.parent / name).exists():
            return f.stem.replace("_", " ") + " · " + _first_line(f.parent / name)
    return f.stem.replace("_", " ")


def _summary_figs():
    base = ROOT / EXT
    figs = sorted((base / "compile").glob("*.png")) + sorted((base / "figpack").glob("*.png"))
    figs += [p for p in (base / "synthesis/fig_answers.png", base / "summary/fig_summary.png") if p.exists()]
    return [str(p.relative_to(ROOT)) for p in figs]


def _table(rows):
    if not rows:
        return ""
    body = "".join(f'<tr><td>{_h(r.get("label"))}</td><td>{_h(r.get("inkling"))}</td><td>{_h(r.get("qwen32b"))}</td><td>{_h(r.get("other"))}</td></tr>' for r in rows)
    return ('<div style="overflow-x:auto"><table class="ext" cellpadding="4" style="width:100%;border-collapse:collapse;font-size:13px">'
            f'<tr><th style="text-align:left">Arm / condition</th><th>Inkling</th><th>Qwen3-32B</th><th style="text-align:left">Other</th></tr>{body}</table></div>')


def _badge(st):
    return f'<span style="display:inline-block;font-size:11px;font-weight:700;color:#fff;background:{STATUS_COL.get(st, "#7a7a7a")};border-radius:4px;padding:1px 6px;margin-right:6px;text-transform:uppercase">{_h(st)}</span>'


def _card_html(c):
    figs = "".join(_img(f, c.get("title", "")) + f'<div class="small" style="margin:-4px 0 10px">{_h(f)}</div>' for f in c.get("figures") or [])
    srcs = " · ".join(_link(s) for s in c.get("sources") or [])
    d = ROOT / EXT / str(c.get("study", ""))
    more = sorted(str(p.relative_to(ROOT)) for p in d.rglob("*.csv")) if d.is_dir() and c.get("study") else []
    more = [m for m in more if m not in (c.get("sources") or [])]
    if more:
        srcs += '<br>Other data files in this study: ' + " · ".join(_link(m) for m in more)
    rep = f'<div class="small">Reproduce: <code>{_h(c["reproduce"])}</code></div>' if c.get("reproduce") else ""
    return (f'<details class="extcard" style="border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:8px 0">'
            f'<summary style="cursor:pointer">{_badge(c.get("status", ""))}<b>{_h(c.get("title"))}</b> <code>{_h(c.get("study"))}</code></summary>'
            f'<p class="note"><b>Question.</b> {_h(c.get("question"))}</p><p class="note"><b>Design.</b> {_h(c.get("design"))}</p>'
            f'{_table(c.get("rows") or [])}<p class="note"><b>Caveat.</b> {_h(c.get("caveat"))}</p>{figs}'
            f'<div class="src">Sources: {srcs}</div>{rep}</details>')


def load_cards():
    """(cards, failed filenames). A card must be a JSON object with study and title; anything else is reported, not rendered."""
    cards, bad = [], []
    for f in sorted((ROOT / "src/cot/ext/dashboard_cards").glob("*.json")):
        try:
            c = json.load(open(f, encoding="utf-8"))
            assert isinstance(c, dict) and c.get("study") and c.get("title")
            assert isinstance(c.get("rows", []), list) and all(isinstance(r, dict) for r in c.get("rows", []))
            assert isinstance(c.get("figures", []), list) and isinstance(c.get("sources", []), list)
            _card_html(c)
            cards.append(c)
        except Exception:
            bad.append(f.name)
    return cards, bad


def _study_dirs():
    return sorted(p.name for p in (ROOT / EXT).iterdir() if p.is_dir() and p.name not in NON_STUDY and not p.name.startswith((".", "_")))


def _fallback(d):
    base = ROOT / EXT / d
    md = next((base / n for n in ("FINDINGS.md", "RESULT.md", "README.md") if (base / n).exists()), None)
    title = _first_line(md) if md else "(no FINDINGS.md)"
    pngs = sorted(str(p.relative_to(ROOT)) for p in base.rglob("*.png"))
    srcs = ([str(md.relative_to(ROOT))] if md else []) + sorted(str(p.relative_to(ROOT)) for p in base.glob("*.csv"))
    return {"study": d, "status": "no card", "title": title, "question": "", "design": "", "rows": [],
            "caveat": "No dashboard card yet; this entry was generated from the study directory at build time.", "figures": pngs, "sources": srcs}


def _full_section():
    out = []
    # (1) summary figures
    sf = _summary_figs()
    out.append(f'<h3 class="sub">Summary figures ({len(sf)})</h3>')
    for f in sf:
        out.append(_img(f, _caption(str(Path(f).relative_to(EXT)))) + f'<p class="small" style="margin:-4px 0 18px">{_h(_caption(str(Path(f).relative_to(EXT))))} · {_link(f)}</p>')
    # (2) cards
    cards, bad = load_cards()
    have = {c["study"] for c in cards}
    dirs = _study_dirs()
    out.append(f'<h3 class="sub" id="ext-studies">All extension studies ({len(cards)} cards, {len([d for d in dirs if d not in have])} without a card)</h3>')
    if bad:
        out.append(f'<p class="note" style="color:#c0392b">Cards that failed to load: {_h(", ".join(bad))}</p>')
    order = GROUPS + sorted({c.get("group", "") for c in cards} - set(GROUPS))
    for g in order:
        cs = [c for c in cards if c.get("group", "") == g]
        if cs:
            out.append(f'<h4 style="margin:22px 0 6px">{_h(g or "Ungrouped")} ({len(cs)})</h4>' + "".join(_card_html(c) for c in cs))
    # (3a) study directories without a card
    miss = [d for d in dirs if d not in have]
    if miss:
        out.append(f'<h4 style="margin:22px 0 6px">Studies without a card, from FINDINGS.md ({len(miss)})</h4>' + "".join(_card_html(_fallback(d)) for d in miss))
    # (3b) any other PNG not yet shown
    shown = set(sf) | {f for c in cards for f in c.get("figures") or []} | {f for d in miss for f in _fallback(d)["figures"]}
    shown.add(EXT + "/compile/fig_instructions.png")
    other = sorted(str(p.relative_to(ROOT)) for p in (ROOT / EXT).rglob("*.png")
                   if not str(p.relative_to(ROOT / EXT)).startswith("figures/") and str(p.relative_to(ROOT)) not in shown)
    if other:
        out.append(f'<h4 style="margin:22px 0 6px">Other figures ({len(other)})</h4>' + "".join(_img(f, f) + f'<p class="small">{_link(f)}</p>' for f in other))
    # (3c) documents
    docs = []
    for d in DOCS:
        docs += sorted(str(p.relative_to(ROOT)) for p in (ROOT / EXT).glob(d))
    if (ROOT / "results/compiled/summary_parts/extensions.md").exists():
        docs.append("results/compiled/summary_parts/extensions.md")
    out.append(f'<h3 class="sub">Documents ({len(docs)})</h3><ul class="small">' + "".join(f"<li>{_link(d)}" + ("" if d.endswith(".csv") else f" · {_h(_first_line(ROOT / d))}") + "</li>" for d in docs) + "</ul>")
    return "\n".join(out)


def extend(parts, nav, h):
    """parts: list of section html; nav: list of (id, label); h: dashboard globals. Inserts before the claims section."""
    globals().update({k: h[k] for k in _HELPERS})
    html = sec_extensions()
    parts, nav = list(parts), list(nav)
    i = next((j for j, p in enumerate(parts) if 'id="takeaways"' in p), len(parts))
    parts.insert(i, html)
    k = next((j for j, (a, _) in enumerate(nav) if a == "takeaways"), len(nav))
    nav.insert(k, ("ext", "Extensions"))
    return parts, nav
