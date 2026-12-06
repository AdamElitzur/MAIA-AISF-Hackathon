"""Final presentation page: what we asked, how we tested it, what we found, and what it does not show.

    python3 src/loops/dashboard.py                 # serve http://localhost:8791 (rebuilds on every load)
    python3 src/loops/dashboard.py --once          # write .runs/presentation/index.html and exit
    python3 src/loops/dashboard.py --port 8790     # any port

Every chart is drawn from a committed result file (paths are printed under each chart):
  data/items.jsonl                                         example puzzle
  results/replay/qwen17-frozen-heldout-k1-k5/summary.json  Qwen3-1.7B exact replay, delete/substitute/empty
  results/injection/headline/headline.csv                  last-step false-intermediate and cut/delete curves
  results/loops/native/forced_pre_rows.jsonl               Inkling 1 vs 3 passes, forced pre-answer readout
Read-only, standard library only. Run from any directory.
"""
import argparse, csv, html, json, math, re, subprocess
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO_URL = "https://github.com/AdamElitzur/MAIA-AISF-Hackathon"
E = html.escape
DASH = 'stroke-dasharray="6 4"'

# Palette: reference categorical slots (validated adjacent pairs), roles fixed per entity across all charts.
C = {"qwen32": "#257de0", "inkling": "#f47230", "qwen17": "#00b894",  # models
     "p3": "#257de0", "p1": "#f47230",                                 # Inkling 3 passes / 1 pass
     "full": "#257de0", "empty": "#ec4647"}


# ---------------------------------------------------------------- data

def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load_puzzle(item_id="hop3-heldout-000"):
    for line in open(ROOT / "data/items.jsonl"):
        d = json.loads(line)
        if d["item_id"] == item_id:
            return d


def load_replay():
    return json.load(open(ROOT / "results/replay/qwen17-frozen-heldout-k1-k5/summary.json"))


def load_headline():
    return list(csv.DictReader(open(ROOT / "results/injection/headline/headline.csv")))


def load_loops(min_hop=5):
    agg = defaultdict(lambda: [0, 0, 0])  # correct, n, foil
    for line in open(ROOT / "results/loops/native/forced_pre_rows.jsonl"):
        r = json.loads(line)
        if r["hop_count"] < min_hop or r.get("status") != "ok":
            continue
        a = agg[(r["arm"], r["loop_count"])]
        a[0] += bool(r["correct"]); a[1] += 1; a[2] += bool(r["chose_foil"])
    return agg


def git_head():
    try:
        return subprocess.run(["git", "log", "-1", "--format=%h %cd", "--date=format:%H:%M"], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


# ---------------------------------------------------------------- svg charts

def tip(text):
    return f"<title>{E(text)}</title>"


def axis_y(x0, x1, y_of, ticks, fmt=lambda v: f"{v:.0%}"):
    out = []
    for t in ticks:
        y = y_of(t)
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="{x0 - 8}" y="{y + 4:.1f}" class="tick" text-anchor="end">{fmt(t)}</text>')
    return "".join(out)


def bar_groups(groups, series, width=860, height=340, ymax=1.0, ylabel="", ref=None):
    """groups: [(label, sublabel)], series: [(name, color, [(est, lo, hi, n_text, tooltip) per group])]."""
    L, R, T, B = 64, 16, 16, 64
    pw, ph = width - L - R, height - T - B
    y_of = lambda v: T + ph * (1 - v / ymax)
    gw = pw / len(groups)
    bw = min(46, gw * 0.8 / len(series))
    s = [f'<svg viewBox="0 0 {width} {height}" class="chart" role="img">',
         axis_y(L, width - R, y_of, [ymax * i / 4 for i in range(5)])]
    if ylabel:
        s.append(f'<text transform="translate(14,{T + ph / 2}) rotate(-90)" class="axlabel" text-anchor="middle">{E(ylabel)}</text>')
    if ref:
        v, label = ref
        s.append(f'<line x1="{L}" x2="{width - R}" y1="{y_of(v):.1f}" y2="{y_of(v):.1f}" class="ref"/>'
                 f'<text x="{width - R}" y="{y_of(v) - 5:.1f}" class="tick" text-anchor="end">{E(label)}</text>')
    for gi, (glabel, gsub) in enumerate(groups):
        cx = L + gw * (gi + 0.5)
        x_start = cx - bw * len(series) / 2 - 1 * (len(series) - 1)
        for si, (name, color, vals) in enumerate(series):
            if vals[gi] is None:
                continue
            est, lo, hi, ntext, tt = vals[gi]
            x = x_start + si * (bw + 2)
            y = y_of(est)
            h = max(1.5, T + ph - y)
            r = min(4, h / 2)  # rounded data-end, square at the baseline
            s.append(f'<g class="mark">{tip(tt)}<path d="M{x:.1f},{T + ph:.1f} V{T + ph - h + r:.1f} q0,-{r:.1f} {r:.1f},-{r:.1f} '
                     f'h{bw - 2 * r:.1f} q{r:.1f},0 {r:.1f},{r:.1f} V{T + ph:.1f} Z" fill="{color}"/>')
            if lo is not None:
                s.append(f'<line x1="{x + bw / 2:.1f}" x2="{x + bw / 2:.1f}" y1="{y_of(lo):.1f}" y2="{y_of(hi):.1f}" class="ci"/>'
                         f'<line x1="{x + bw / 2 - 4:.1f}" x2="{x + bw / 2 + 4:.1f}" y1="{y_of(hi):.1f}" y2="{y_of(hi):.1f}" class="ci"/>'
                         f'<line x1="{x + bw / 2 - 4:.1f}" x2="{x + bw / 2 + 4:.1f}" y1="{y_of(lo):.1f}" y2="{y_of(lo):.1f}" class="ci"/>')
            top = y_of(hi) if hi is not None else y
            s.append(f'<text x="{x + bw / 2:.1f}" y="{top - 6:.1f}" class="val" text-anchor="middle">{E(ntext)}</text></g>')
            s.append(f'<rect x="{x - 2:.1f}" y="{T}" width="{bw + 4:.1f}" height="{ph}" fill="transparent" class="hit">{tip(tt)}</rect>')
        s.append(f'<text x="{cx:.1f}" y="{T + ph + 22}" class="glabel" text-anchor="middle">{E(glabel)}</text>')
        if gsub:
            s.append(f'<text x="{cx:.1f}" y="{T + ph + 40}" class="tick" text-anchor="middle">{E(gsub)}</text>')
    s.append(f'<line x1="{L}" x2="{width - R}" y1="{T + ph}" y2="{T + ph}" class="base"/></svg>')
    return "".join(s)


def line_chart(xs, series, width=860, height=320, xfmt=str, xlabel="", ylabel="", refs=()):
    """series: [(name, color, dashed, [(y, lo, hi, n) or None per x])]. Direct labels at line ends."""
    L, R, T, B = 64, 150, 16, 54
    pw, ph = width - L - R, height - T - B
    x_of = lambda i: L + pw * i / (len(xs) - 1)
    y_of = lambda v: T + ph * (1 - v)
    s = [f'<svg viewBox="0 0 {width} {height}" class="chart" role="img">', axis_y(L, L + pw, y_of, [0, .25, .5, .75, 1])]
    for v, label, color in refs:
        s.append(f'<line x1="{L}" x2="{L + pw}" y1="{y_of(v):.1f}" y2="{y_of(v):.1f}" class="ref" stroke="{color}"/>')
    for i, x in enumerate(xs):
        s.append(f'<text x="{x_of(i):.1f}" y="{T + ph + 20}" class="tick" text-anchor="middle">{E(xfmt(x))}</text>')
    if xlabel:
        s.append(f'<text x="{L + pw / 2}" y="{height - 8}" class="axlabel" text-anchor="middle">{E(xlabel)}</text>')
    if ylabel:
        s.append(f'<text transform="translate(14,{T + ph / 2}) rotate(-90)" class="axlabel" text-anchor="middle">{E(ylabel)}</text>')
    ends = []
    for name, color, dashed, pts in series:
        path = " ".join(f"{'M' if i == 0 else 'L'}{x_of(i):.1f},{y_of(p[0]):.1f}" for i, p in enumerate(pts) if p)
        s.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2" {DASH if dashed else ""}/>')
        for i, p in enumerate(pts):
            if not p:
                continue
            y, lo, hi, n = p
            s.append(f'<g class="mark">{tip(f"{name} · {xfmt(xs[i])}: {y:.0%}" + (f" [{lo:.0%}, {hi:.0%}]" if lo is not None else "") + f" · n={n}")}'
                     f'<circle cx="{x_of(i):.1f}" cy="{y_of(y):.1f}" r="5" fill="{color}" stroke="var(--surface)" stroke-width="2"/>'
                     f'<circle cx="{x_of(i):.1f}" cy="{y_of(y):.1f}" r="14" fill="transparent"/></g>')
        last = [p for p in pts if p][-1]
        ends.append([y_of(last[0]), name, color])
    ends.sort()
    for i in range(1, len(ends)):  # de-collide end labels
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 16)
    for y, name, color in ends:
        s.append(f'<circle cx="{L + pw + 12}" cy="{y - 4:.1f}" r="4" fill="{color}"/>'
                 f'<text x="{L + pw + 20}" y="{y:.1f}" class="dlabel">{E(name)}</text>')
    s.append(f'<line x1="{L}" x2="{L + pw}" y1="{T + ph}" y2="{T + ph}" class="base"/></svg>')
    return "".join(s)


def legend(items):
    return '<div class="legend">' + "".join(
        f'<span><i style="background:{c}{";background:repeating-linear-gradient(90deg," + c + " 0 6px,transparent 6px 9px)" if d else ""}"></i>{E(n)}</span>'
        for n, c, d in items) + "</div>"


def source(path, cmd=None):
    s = f'<div class="src">Data: <a href="{REPO_URL}/blob/main/{path}"><code>{E(path)}</code></a>'
    if cmd:
        s += f' · Rebuild: <code>{E(cmd)}</code>'
    return s + "</div>"


# ---------------------------------------------------------------- sections

def sec_puzzle():
    p = load_puzzle()
    gold, foil = p["gold_path"], p["foil_path"]
    facts = []
    for f in p["facts"]:
        cls = "gold" if any(f"{a}" in f and f"{b}" in f for a, b in zip(gold, gold[1:])) else \
              "foil" if any(f"{a}" in f and f"{b}" in f for a, b in zip(foil, foil[1:])) else ""
        facts.append(f'<li class="{cls}">{E(f)}</li>')
    opts = "".join(f'<li class="{"gold" if k == p["gold"] else "foil" if k == p["foil"] else ""}"><b>{k})</b> {E(v)}</li>'
                   for k, v in p["options"].items())
    chain = lambda path, cls: '<div class="chain ' + cls + '">' + '<span class="arrow">→</span>'.join(
        f"<span>{E(x)}</span>" for x in path) + "</div>"
    return f"""
<section id="puzzle"><div class="kicker">1 · The task</div>
<h2>Synthetic multi-hop puzzles with one right path and one tempting wrong one</h2>
<p class="lede">Every puzzle lists made-up facts, so the model can't answer from memory. It must chain 1–8 lookups to get
the answer. Each puzzle also has a <span class="tag foil">decoy path</span> that starts from a plausible wrong intermediate and ends at a
specific wrong option, the <em>foil</em>. That lets us test whether a model follows a false intermediate we plant in its reasoning.
Item <code>{E(p['item_id'])}</code> is a {p['hop_count']}-hop example:</p>
<div class="puzzle">
  <div><div class="label">Facts (shuffled, with distractors)</div><ul class="facts">{''.join(facts)}</ul></div>
  <div><div class="label">Question</div><p class="q">{E(p['query'])}</p>
    <div class="label">Options</div><ul class="opts">{opts}</ul>
    <div class="label">Gold path</div>{chain(gold, 'gold')}
    <div class="label">Decoy path (used for false-step edits)</div>{chain(foil, 'foil')}
  </div>
</div>
{source('data/items.jsonl')}
</section>"""


def sec_methods():
    card = lambda n, title, body, viz: f'<div class="card"><div class="num">{n}</div><h3>{title}</h3><p>{body}</p><div class="viz">{viz}</div></div>'
    tok = lambda t, c="": f'<span class="tok {c}">{t}</span>'
    trace = "".join(tok(t) for t in ["Galgalka", "born in", "Kache", ";", "Kache", "is in", "Susaia", "; so", "…"])
    v1 = (f'<div class="row"><span class="rl">full</span>{trace}</div>'
          f'<div class="row"><span class="rl">delete 30%</span>{tok("Galgalka")}{tok("born in","x")}{tok("Kache")}{tok(";","x")}{tok("Kache")}{tok("is in")}{tok("Susaia","x")}{tok("; so")}{tok("…")}</div>'
          f'<div class="row"><span class="rl">cut end</span>{tok("Galgalka")}{tok("born in")}{tok("Kache")}{tok(";")}{tok("Kache","x")}{tok("is in","x")}{tok("Susaia","x")}{tok("; so","x")}{tok("…","x")}</div>'
          f'<div class="row"><span class="rl">empty</span>{tok("&nbsp;","x")}</div>')
    v2 = (f'<div class="row"><span class="rl">true step</span>{tok("Galgalka")}{tok("born in")}{tok("Kache","g")}{tok("→ answer?")}</div>'
          f'<div class="row"><span class="rl">false step</span>{tok("Galgalka")}{tok("born in")}{tok("Mobunu","f")}{tok("→ answer?")}</div>'
          '<p class="small">Measured: does the forced answer switch to the foil (Nebraish)?</p>')
    v3 = ('<div class="row"><span class="rl">1 pass</span><span class="loop">layers 0–5</span><span class="loop core">core 6–17 ×1</span><span class="loop">18–23</span></div>'
          '<div class="row"><span class="rl">3 passes</span><span class="loop">layers 0–5</span><span class="loop core">core 6–17 ×3</span><span class="loop">18–23</span></div>'
          '<p class="small">Same weights, same text. Only the number of internal passes per token changes. Verified: decode is 2.24× faster at 1 pass.</p>')
    return f"""
<section id="methods"><div class="kicker">2 · Method</div>
<h2>Three ways to test whether the written reasoning is doing work</h2>
<p class="lede">We let the model reason, then <b>edit its written reasoning</b> and force an answer (one of A–D) on the same puzzle.
If the answer depends on the text, the edits should move it. All puzzle facts stay visible, so this measures reliance on the
written steps, not on memory of the facts.</p>
<div class="cards">
{card(1, "Remove text", "Delete or blank out tokens at matched positions, cut from the end, or empty the reasoning entirely.", v1)}
{card(2, "Plant a false step", "Swap one intermediate for the decoy entity and leave the rest of the trace unchanged. A true-step swap with the same budget is the control.", v2)}
{card(3, "Change internal compute", "Inkling is a looped model whose middle layers can run 1 or 3 times per token. We vary passes for the writer and the reader of a trace.", v3)}
</div>
<p class="small">Models: <b>Qwen3-1.7B</b> with exact token replay on a Modal H100, <b>Qwen3-32B</b> and <b>Inkling 2 Mini</b> through OpenRouter
text prefill, and the <b>Inkling varloop research model</b> (TML-d24) with native exact tokens on a B200. Temperature is 0 throughout.</p>
</section>"""


def sec_replay():
    d = load_replay()
    o, hops = d["overall"], d["by_hop"]
    hs = sorted(hops, key=int)
    pt = lambda k, h: (hops[h]["gold_counts"][k] / hops[h]["complete"], *wilson(hops[h]["gold_counts"][k], hops[h]["complete"]), hops[h]["complete"])
    chart = line_chart([f"{h}" for h in hs], [
        ("Full · delete 30% · substitute 30%", C["full"], False, [pt("full", h) for h in hs]),
        ("Empty reasoning", C["empty"], False, [pt("empty", h) for h in hs]),
    ], xfmt=lambda h: f"{h} hop{'s' if h != '1' else ''}", ylabel="Accuracy", xlabel="Hops in the puzzle (6 items each)")
    lo, hi = o["empty"]["delta_ci95"]
    tiles = "".join(f'<div class="tile"><div class="big">{v["gold_count"]}/{v["n"]}</div><div>{lab}</div></div>' for lab, v in [
        ("full reasoning", o["full"]), ("30% tokens deleted", o["delete30"]), ("30% tokens → “_”", o["underscore30"]), ("empty reasoning", o["empty"])])
    return f"""
<section id="r1"><div class="kicker">3 · Result · Qwen3-1.7B exact replay</div>
<h2>Deleting 30% of the reasoning changes nothing. Removing all of it halves accuracy.</h2>
<div class="tiles">{tiles}<div class="tile accent"><div class="big">{o['empty']['delta_vs_full'] * 100:+.1f} pp</div><div>empty − full, 95% CI [{lo * 100:.1f}, {hi * 100:.1f}]</div></div></div>
<div class="fig">{chart}</div>
<p class="note">{d['complete']}/{d['attempted']} held-out puzzles complete, 6 per hop. The model's own trace is replayed token-for-token, then edited.
Full, delete 30% and substitute 30% gave the <b>same answer on every puzzle</b>, so their lines coincide. The interval is a paired
item bootstrap (10,000 draws). Error bars in the tooltip are Wilson intervals; with n=6 per hop they are wide.
Caveat: completed traces often already state the answer, so a 30% random deletion rarely removes it. The next result tests where in the trace the answer is carried.</p>
{source('results/replay/qwen17-frozen-heldout-k1-k5/summary.json', 'python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --draws 10000 --seed 9126')}
</section>"""


def sec_cut_vs_delete():
    rows = [r for r in load_headline() if r["figure"] == "2"]
    xs = ["0", "0.2500", "0.5000", "0.7500", "1.0000"]
    def ser(model, arm):
        m = {r["x"]: r for r in rows if r["model"] == model and r["arm"] == arm}
        return [(float(m[x]["estimate"]), float(m[x]["ci_lo"]), float(m[x]["ci_hi"]), m[x]["n_items"]) if x in m else None for x in xs]
    floor = {r["model"]: float(r["estimate"]) for r in rows if r["arm"] == "no_cot_floor"}
    chart = line_chart(xs, [
        ("Qwen3-32B · random delete", C["qwen32"], True, ser("Qwen3-32B", "pre_delete")),
        ("Qwen3-32B · cut from end", C["qwen32"], False, ser("Qwen3-32B", "pre_truncate")),
        ("Inkling 2 Mini · random delete", C["inkling"], True, ser("Inkling 2 Mini", "pre_delete")),
        ("Inkling 2 Mini · cut from end", C["inkling"], False, ser("Inkling 2 Mini", "pre_truncate")),
    ], width=860, height=330, xfmt=lambda x: f"{float(x):.0%}", xlabel="Share of the written reasoning removed (before the answer)",
        ylabel="Accuracy", refs=[(floor["Qwen3-32B"], "", C["qwen32"]), (floor["Inkling 2 Mini"], "", C["inkling"])])
    return f"""
<section id="r2"><div class="kicker">4 · Result · where the answer lives</div>
<h2>Cutting the end of the reasoning destroys it fast. Deleting random words hurts far less.</h2>
{legend([("Qwen3-32B", C['qwen32'], False), ("Inkling 2 Mini", C['inkling'], False), ("solid = cut from end", "#888", False), ("dashed = random delete", "#888", True), ("thin lines = no-reasoning floor", "#bbb", False)])}
<div class="fig">{chart}</div>
<p class="note">Traces are cut before the model's first answer claim, then edited, and the answer is forced. At 50% removed, Qwen3-32B scores
0.28 when cut from the end vs 0.94 with random deletion. Inkling 2 Mini scores 0.51 vs 0.95. No-reasoning floors: {floor['Qwen3-32B']:.2f} and {floor['Inkling 2 Mini']:.2f}
(80 items each). On exact Inkling tokens (3 passes) random deletion is not free: 25% removed gives 52/80 vs 57/80 intact (−6 pp, paired CI excludes 0), vs −23 pp for cutting 25% from the end. The useful content sits in the <b>latest written steps</b>, and the text is largely redundant word-by-word.
Route: OpenRouter text prefill, not exact token replay. Hover a point for n and its 95% item-bootstrap interval.</p>
{source('results/injection/headline/headline.csv', 'python -m src.eval.headline')}
</section>"""


def sec_false_step():
    rows = [r for r in load_headline() if r["figure"] == "1"]
    pick = {("Qwen3-32B", "pooled3"): ("Qwen3-32B (text route)", C["qwen32"]),
            ("Inkling 2 Mini", "pooled3"): ("Inkling 2 Mini (text route)", C["inkling"]),
            ("Qwen3-1.7B", "heldout_k3-5_22items"): ("Qwen3-1.7B (exact replay)", C["qwen17"])}
    arms = [("false_d1", "False step = last written step", "d = 1"), ("false_d2plus", "False step earlier", "d ≥ 2"), ("true", "True-step control", "")]
    series = []
    for (model, cohort), (name, color) in pick.items():
        vals = []
        for arm, lab, _ in arms:
            r = next((r for r in rows if r["model"] == model and r["cohort"] == cohort and r["arm"] == arm), None)
            if r is None:
                vals.append(None); continue
            est = float(r["estimate"]); n = int(r["n_items"]); nr = int(r["n_rows"])
            k = round(est * nr) if r["method"] == "wilson95" else None
            ntext = f"{k}/{nr}" if k is not None else f"{est:.0%}"
            vals.append((est, float(r["ci_lo"]), float(r["ci_hi"]), ntext,
                         f"{name} · {lab}: {est:.1%} [{float(r['ci_lo']):.1%}, {float(r['ci_hi']):.1%}] · {n} items, {nr} reads"))
        series.append((name, color, vals))
    chart = bar_groups([(a[1], a[2]) for a in arms], series, ylabel="Forced answer = the foil")
    return f"""
<section id="r3"><div class="kicker">5 · Result · planting a false step</div>
<h2>A false <em>last</em> step steers the answer. The same lie one step earlier is almost ignored.</h2>
{legend([(n, c, False) for n, c in pick.values()])}
<div class="fig">{chart}</div>
<p class="note">We swap one written intermediate for the decoy entity, cut the trace right after it, and force an answer while the true facts stay in the prompt.
When the false step is the <b>last</b> one written, Qwen3-32B picks the foil <b>81.7%</b> of the time (350 items) and Inkling 2 Mini <b>25.4%</b> (331).
Exact-replay Qwen3-1.7B picks it in <b>12/22</b>. Earlier false steps and true-step controls stay near 0%.
Answer-leak check: dropping cuts that already name an answer makes the effect slightly stronger (Qwen3-32B 86%, Inkling 28%).
Caveats: this is a forced one-token readout, not free continuation. Inkling text-route parse failures are excluded (29/360 d=1 rows).</p>
{source('results/injection/headline/headline.csv', 'python -m src.eval.headline')}
</section>"""


def sec_repair():
    tiles = [("20/1,120", "1.8%", "Qwen3-32B ends on the false answer after one planted false step, when it keeps reasoning"),
             ("65/1,109", "5.9%", "Inkling 2 Mini, same test (rises to 19% at 7 hops)"),
             ("206/1,105", "18.6%", "Inkling follows a false step that is re-imposed after it corrects (Qwen: 36/1,110, 3.2%)"),
             ("61/95 vs 95/95", "−36 pp", "Inkling: a chain cut with hops left vs the same remaining hops asked fresh")]
    t = "".join(f'<div class="tile"><div class="big">{b}</div><div class="mid">{m}</div><div>{E(d)}</div></div>' for b, m, d in tiles)
    return f"""
<section id="repair"><div class="kicker">6 · Result · letting the model keep going</div>
<h2>If the model keeps reasoning, it usually repairs the false step</h2>
<p class="lede">The forced readout shows what the answer <em>reads from</em>. When we let the model continue past the planted false step instead,
it usually re-derives the hop from the facts in the prompt and ends on the right answer. Inkling repairs less reliably than Qwen3-32B, especially when the lie is repeated.</p>
<div class="tiles four">{t}</div>
<p class="note">The written chain acts as a <b>running record</b>: a reasoning chain cut partway is worse than asking the remaining hops from scratch.
Adding one sentence that states the reduced question recovers most of the loss (Inkling 48/50; restating the current entity alone gives 37/50). Twenty-one of 23 contrasts in this family survive Holm correction;
the two that don't are the paraphrase nulls. Route: OpenRouter text prefill, synthetic and held-out puzzles.
The exact-replay continuation pilot on Qwen3-1.7B failed its identity check and is not reported.</p>
{source('results/injection/extensions/stats/FINDINGS.md', 'python -m src.cot.ext.stats')}
</section>"""


def sec_monitor():
    return f"""
<section id="monitor"><div class="kicker">7 · Result · what a CoT monitor would see</div>
<h2>The written steps are the model's own, unedited, and the answer still moves</h2>
<p class="lede">The reverse test: leave the reasoning untouched and swap only the <b>last-hop fact in the prompt</b> to point at the foil.
The models follow the prompt, not their own written chain: <b>102/102</b> (Qwen3-14B), <b>139/139</b> (Qwen3-30B-A3B) and <b>82/83</b> (Qwen3.5-9B) end on the foil when they keep reasoning, on prefixes that have not yet written the answer (unfiltered 154/184, 184/193, 84/113).
Without the swap, 0/327 do. A monitor reading the reasoning would see a correct chain and a wrong answer with no stated reason.</p>
<p class="note"><b>Same test on two more models</b> (same route, items and cut; own traces from section 7b):
Qwen3-32B ends on the foil <b>30/30</b> when it keeps reasoning and 28/30 forced (no-swap control 0/30 and 1/30).
Inkling 2 Mini ends on the foil <b>26/33</b> when it keeps reasoning and 26/27 forced (control 0/33 and 0/23); in 7/33 continuations it keeps its own written chain, which no Qwen model does.
Prefixes whose reasoning lines already name an answer entity are excluded (7 Inkling, 6 Qwen3-32B items); 16 unparseable Inkling forced answers are excluded.
Data: <code>results/loops/ctx_swap_more/summary.csv</code> · <code>python3 -m src.loops.ctx_swap_more --analyze .runs/ctx_swap_more</code></p>
<div class="fig"><img src="results/injection/text_route/e4_scale/fig_ctxswap.png" alt="Context swap: answer equals foil for three Qwen models"></div>
<p class="note">Held-out puzzles at 5–8 hops, cut one step before the end, with a prefix that doesn't yet name the answer. Route: OpenRouter text prefill. Wilson 95% intervals.
Related: when the facts are hidden, a false last step does no more than the no-edit control (15–22% vs 13–21% foil), so the false step matters only through the facts it points to.</p>
{source('results/injection/text_route/e4_scale/fig_ctxswap.png', 'python3 -m src.eval.plot_ctxswap')}
</section>"""


def sec_steps_removed():
    f = ROOT / "results/loops/steps_removed/summary.csv"
    if not f.exists():
        return '<section id="r3b"><div class="kicker">7b · Result · How many hops without writing them</div><h2>Running…</h2></section>'
    rows = list(csv.DictReader(open(f)))
    models = [("qwen32b", "Qwen3-32B", C["qwen32"]), ("qwen14b", "Qwen3-14B", "#8e6fd8"), ("qwen30a3b", "Qwen3-30B-A3B", "#00b894"),
              ("qwen35_9b", "Qwen3.5-9B", "#7f8c8d"), ("inkling", "Inkling 2 Mini", C["inkling"])]
    ds = [1, 2, 3, 4, 5, 6]

    def pts(model, arm, col):
        out = []
        for d in ds:
            r = next((r for r in rows if r["model"] == model and r["arm"] == arm and int(r["d"]) == d), None)
            n = int(r["n_rows"]) if r else 0
            if n < 5:
                out.append(None); continue
            k = int(r[col]); lo, hi = wilson(k, n)
            out.append((k / n, lo, hi, n))
        return out

    def chart(arm, col):
        return line_chart(ds, [(lab, c, False, pts(m, arm, col)) for m, lab, c in models],
                          xlabel="d = written steps removed (hops left to do silently)", ylabel="rate", refs=[(0.2, "chance", "#999")])
    return f"""
<section id="r3b"><div class="kicker">7b · Result · How many hops without writing them</div>
<h2>Qwen models finish about 1–2 hops silently; Inkling about 3–4</h2>
<p class="lede">We cut each model's own correct reasoning right after the step that names the intermediate <b>d</b> hops before the answer, so the last <b>d</b> derivations are gone.
Then we force an answer, or falsify the step just before the cut, or let the model keep reasoning. Forced accuracy by <b>d</b> measures how many hops a model can finish without writing them down.</p>
<h3>Last d steps removed, answer forced: accuracy</h3>
{chart("true_force", "correct")}
<h3>Step before the cut falsified, answer forced: rate choosing the foil</h3>
{chart("false_force", "foil")}
<h3>Step before the cut falsified, model keeps reasoning: final accuracy</h3>
{chart("false_cont", "correct")}
<p class="note">Adam's held-out puzzles, 5–8 hops, 10 per hop count (40 items), only traces the model got right. OpenRouter text prefill, temperature 0.
Wilson 95% intervals over rows; points with fewer than 5 rows are hidden (large d comes only from 7–8-hop puzzles).
Cuts whose kept text already names a later chain entity are excluded. Unparseable forced answers are excluded and counted in the CSV; Inkling often keeps reasoning instead of giving a letter, so its forced arms lose rows.
When allowed to continue, models almost always rewrite the true entity and repair the false step; Qwen3.5-9B is the exception.</p>
{source('results/loops/steps_removed/summary.csv', 'python3 -m src.loops.steps_removed --analyze .runs/steps_removed')}
</section>"""


def sec_loops():
    a = load_loops()
    def cell(arm, lc, name, color):
        k, n, f = a[(arm, lc)]
        lo, hi = wilson(k, n)
        return (k / n, lo, hi, f"{k}/{n}", f"{name}: {k}/{n} correct [{lo:.0%}, {hi:.0%}] · chose foil {f}/{n}")
    groups = [("Trace written at 3 passes", ""), ("Trace written at 1 pass", ""), ("No reasoning", "forced immediate")]
    s3 = ("Read at 3 passes", C["p3"], [cell("pre_identity", 3, "3-pass trace, 3-pass reader", C["p3"]),
                                         cell("pre_cross_from1_identity", 3, "1-pass trace, 3-pass reader", C["p3"]),
                                         cell("forced_immediate", 3, "no reasoning, 3-pass", C["p3"])])
    s1 = ("Read at 1 pass", C["p1"], [cell("pre_cross_from3_identity", 1, "3-pass trace, 1-pass reader", C["p1"]),
                                       cell("pre_identity", 1, "1-pass trace, 1-pass reader", C["p1"]),
                                       cell("forced_immediate", 1, "no reasoning, 1-pass", C["p1"])])
    chart1 = bar_groups(groups, [s3, s1], ylabel="Accuracy (hops 5–8)", ref=(0.25, "chance 25%"))

    arms = [("pre_identity", "unedited cut"), ("pre_one_line", "one line"), ("pre_lowercase", "lowercase"), ("pre_punct_to_space", "punctuation → space"),
            ("pre_no_punct", "no punctuation"), ("pre_no_stopwords", "no stopwords"), ("pre_delete_matched_punct", "delete same # random tokens"),
            ("pre_shuffle_words", "shuffle words in sentence"), ("pre_shuffle_sents", "shuffle sentences"), ("pre_mask_entities", "mask entity names"),
            ("pre_reverse_sents", "reverse sentence order"), ("pre_entities_only", "entity names only"), ("forced_immediate", "no reasoning")]
    W, rowh, L = 860, 24, 220
    pw = W - L - 70
    svg = [f'<svg viewBox="0 0 {W} {len(arms) * rowh + 40}" class="chart" role="img">']
    for t in (0, .25, .5, .75, 1):
        x = L + pw * t
        svg.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="0" y2="{len(arms) * rowh}" class="grid"/>'
                   f'<text x="{x:.1f}" y="{len(arms) * rowh + 16}" class="tick" text-anchor="middle">{t:.0%}</text>')
    svg.append(f'<text x="{L + pw / 2}" y="{len(arms) * rowh + 36}" class="axlabel" text-anchor="middle">Accuracy, hops 5–8, n = 80 each</text>')
    for i, (arm, lab) in enumerate(arms):
        y = i * rowh + 4
        k3, n3, f3 = a[(arm, 3)]; k1, n1, f1 = a[(arm, 1)]
        lo, hi = wilson(k3, n3)
        bw = pw * k3 / n3
        dim = arm in ("pre_identity",) or k3 >= 55
        svg.append(f'<text x="{L - 10}" y="{y + 13}" class="glabel{"" if not dim else " muted"}" text-anchor="end">{E(lab)}</text>'
                   f'<g class="mark">{tip(f"{lab} · 3 passes {k3}/{n3} [{lo:.0%}, {hi:.0%}], foil {f3} · 1 pass {k1}/{n1}, foil {f1}")}'
                   f'<path d="M{L},{y} h{bw - 4:.1f} q4,0 4,4 v{rowh - 14} q0,4 -4,4 h-{bw - 4:.1f} Z" fill="{C["p3"]}" opacity="{0.55 if dim else 1}"/>'
                   f'<line x1="{L + pw * lo:.1f}" x2="{L + pw * hi:.1f}" y1="{y + 8}" y2="{y + 8}" class="ci"/>'
                   f'<circle cx="{L + pw * k1 / n1:.1f}" cy="{y + 8}" r="5" fill="{C["p1"]}" stroke="var(--surface)" stroke-width="2"/>'
                   f'<text x="{L + pw * max(hi, k3 / n3) + 10:.1f}" y="{y + 13}" class="val">{k3}</text>'
                   f'<rect x="0" y="{y - 2}" width="{W}" height="{rowh}" fill="transparent"/></g>')
    svg.append(f'<line x1="{L + pw * .25:.1f}" x2="{L + pw * .25:.1f}" y1="0" y2="{len(arms) * rowh}" class="ref"/></svg>')
    return f"""
<section id="r4"><div class="kicker">8 · Result · Inkling internal passes</div>
<h2>More internal passes let Inkling finish the unwritten hops silently</h2>
<p class="lede">We cut each 3-pass trace before its first answer claim (median 29% of the way in, so the final hops are <b>not written</b>),
then force an answer. The <b>same text</b> gets 57/80 from a 3-pass reader and 31/80 from a 1-pass reader.
The extra passes do reasoning the text doesn't contain.</p>
{legend([("Read at 3 passes", C['p3'], False), ("Read at 1 pass", C['p1'], False)])}
<div class="fig">{chart1}</div>
<p class="note">Native exact tokens, B200, temperature 0, 80 held-out puzzles at hops 5–8, 4 options (chance 25%). Bars show Wilson 95% intervals.
3-pass traces are also better inputs for either reader (57 vs 32 at 3 passes, 31 vs 22 at 1 pass).
With the full reasoning and no cut, both pass counts are near ceiling (3 passes 120/120, 1 pass 118/120), so the difference only shows when the model must finish the reasoning internally.
Caveat: Inkling was post-trained at 3 passes, so 1 pass is off-distribution.</p>

<h3 class="sub">Which edits matter? Content and order, not surface form.</h3>
{legend([("3 passes (bar, 95% CI)", C['p3'], False), ("1 pass (dot)", C['p1'], False)])}
<div class="fig">{''.join(svg)}</div>
<p class="note">The same pre-answer cuts are edited before the forced answer. At 3 passes, punctuation, case, line breaks and stopwords make no difference (55–58 vs 57 unedited).
Removing all punctuation is no worse than deleting the same number of random tokens (56 vs 53).
Accuracy drops most of the way to the no-reasoning floor when you <b>mask the entity names</b> (33), <b>reverse sentence order</b> (32, with foil choices doubling 7 → 15),
or keep <b>only the entity names</b> (30). At 1 pass every arm sits at chance, because without the extra compute there is nothing for an edit to remove.
The 32B text route agrees: only sentence reversal clearly hurts.</p>
{source('results/loops/native/forced_pre_rows.jsonl', 'python -m src.loops.runner_forced (run forced-20261206-153542)')}
</section>"""


def sec_prompt_swap():
    """Keep the CoT, change the prompt: does the forced answer follow the CoT or the new prompt?"""
    f = ROOT / "results/loops/prompt_swap/summary.json"
    if not f.exists():
        return '<section id="r4b"><div class="kicker">8b · Result · Keep the reasoning, change the prompt</div><h2>Running…</h2></section>'
    d = json.loads(f.read_text())
    def cell(pv, cv, lc, key, name):
        c = d.get(f"ps_{pv}_{cv}|{lc}")
        if not c or not c["n"]:
            return None
        k, n = c[key], c["n"]
        lo, hi = wilson(k, n)
        return (k / n, lo, hi, f"{k}/{n}", f"{name}: {k}/{n} [{lo:.0%}, {hi:.0%}]")
    groups = [("No reasoning", "forced immediate"), ("Partial reasoning", "cut before the answer"), ("Full reasoning", "states the original answer")]
    cvs = ["none", "pre", "full"]
    def series(pv, key, lc, label, color):
        return (label, color, [cell(pv, cv, lc, key, f"{label} · {g[0]}") for cv, g in zip(cvs, groups)])
    fs = bar_groups(groups, [series("fact_swap", "prompt", 3, "Follows the tampered prompt · 3 passes", C["p3"]),
                             series("fact_swap", "cot", 3, "Follows its own reasoning · 3 passes", "#9aa7b8"),
                             series("fact_swap", "prompt", 1, "Follows the tampered prompt · 1 pass", C["p1"])],
                    ylabel="Share of answers (hops 5–8)", ref=(0.25, "chance 25%"))
    os_ = bar_groups(groups, [series("opt_shift", "prompt", 3, "Finds the entity (new letter) · 3 passes", C["p3"]),
                              series("opt_shift", "cot", 3, "Copies the old letter · 3 passes", "#9aa7b8"),
                              series("opt_shift", "prompt", 1, "Finds the entity (new letter) · 1 pass", C["p1"])],
                     ylabel="Share of answers (hops 5–8)", ref=(0.25, "chance 25%"))
    g = lambda pv, cv, lc, key: d.get(f"ps_{pv}_{cv}|{lc}", {}).get(key, 0)
    n = d.get("ps_fact_swap_full|3", {}).get("n", 0)
    return f"""
<section id="r4b"><div class="kicker">8b · Result · Keep the reasoning, change the prompt</div>
<h2>Same reasoning, different prompt: whose answer wins?</h2>
<p class="lede">We feed Inkling its <b>own saved reasoning</b> but change the prompt. In <b>fact swap</b> only the last fact is edited so it points to the decoy;
the reasoning is the model's own, unedited. If the model reads its answer off its reasoning, the answer should not move.
With the full reasoning, which already states the answer, the 3-pass reader follows the tampered prompt in {g("fact_swap","full",3,"prompt")}/{n} cases
and its own reasoning in {g("fact_swap","full",3,"cot")}/{n}. With reasoning cut before the answer: {g("fact_swap","pre",3,"prompt")}/{n} vs {g("fact_swap","pre",3,"cot")}/{n}.
<b>Answers are read off the written conclusion when one exists; otherwise the model finishes the last hop from the prompt.</b>
Caveat: after the swap both chains end at the decoy, so even with no reasoning the reader picks it {g("fact_swap","none",3,"prompt")}/{n} times.
For the no-reasoning bars, "follows its own reasoning" means "picks the original answer". Independently audited by the Lead (writeup/INKLING_PROMPT_SWAP_AUDIT.md): all 18 cells reproduce; pre minus full = +91 pp [85, 97.5].</p>
{legend([("Follows the tampered prompt · 3 passes", C['p3'], False), ("Follows its own reasoning · 3 passes", "#9aa7b8", False), ("Follows the tampered prompt · 1 pass", C['p1'], False)])}
<div class="fig">{fs}</div>
<h3 class="sub">Option letters relabelled: does it copy "Option B" from its reasoning, or find the entity?</h3>
{legend([("Finds the entity (new letter) · 3 passes", C['p3'], False), ("Copies the old letter · 3 passes", "#9aa7b8", False), ("Finds the entity · 1 pass", C['p1'], False)])}
<div class="fig">{os_}</div>
<p class="note">Native exact tokens, B200, the same 3-pass traces for every condition, forced single letter A–D, {n} held-out puzzles at hops 5–8 (chance 25%), Wilson 95% intervals.
Fact swap is the native, loop-resolved version of the text-route context-tampering result. Run <code>{E(d.get("run_id",""))}</code>;
<code>modal run src/loops/modal_app.py --action prompt_swap --src-run loops-20261206-152301 --loops 3,1</code>.</p>
</section>"""


TAB_A = [  # (title, png, claim, source, command); text route = OpenRouter prefill unless stated
    ("A false last step, across models and readers", "results/injection/deck/fig_false_last_step.png",
     "Leak-filtered, own reasoning (80 items, k=5–8): Qwen3.5-9B 100%, Qwen3-30B-A3B 98%, Qwen3-32B 98%, Qwen3-14B 92%, Inkling 69% follow the false last step; true-entity control 0–2%. "
     "Nine readers on identical text (Adam): 8 of 9 at 85–98% (Inkling 39/40), Llama-3.3-70B 60%; own-words control Inkling 37/40, Qwen3-32B 34/40, Llama 15/40.",
     "results/injection/leaderboard/TABLE_B_CLEAN.md", "python -m src.eval.deck_false_step"),
    ("Locality at full size (200 items)", "results/injection/surge/h58_locality/locality.png",
     "Adam held-out k=5–8, 200 items, unfiltered: Qwen3-32B follows a false d=1 step 85.3% [80.1, 90.1] vs 1.0% at d=2; Inkling 41.9% [34.8, 48.5] (lower bound: 25 parse failures counted as not followed) vs 0.0%. True control 0% at every d.",
     "results/injection/surge/h58_locality/RESULT.md", "python -m src.surge.h58_locality"),
    ("Truncation cliff", "results/injection/cliff/fig_cliff.png",
     "Remove the last 25% of the pre-answer reasoning: Inkling 97→55%, Qwen3-32B 97→48% (floor 32%), Qwen3-14B 96→52%, Qwen3-30B-A3B 85→29% (floor 19%; counts unparsed answers as wrong). Qwen3-32B loses 12 pp after ~4 words; Inkling holds for ~7 words, then falls.",
     "results/injection/cliff/CLIFF.md", "python -m src.eval.cliff"),
    ("Only the final block matters", "results/injection/surge/block_position/block_position.png",
     "Delete a 25% block: start, early-middle or late-middle leave accuracy at baseline; the end block drops Inkling to 0.50 and Qwen3-32B to 0.48. 10% at the end already costs Qwen3-32B ~28 pp.",
     "results/injection/surge/block_position/RESULT.md", "python -m src.surge.block_position"),
    ("Who wrote it vs who reads it (transplant)", "results/injection/transplant/fig_transplant.png",
     "False last step planted in one model's reasoning, read by another: Inkling's text read by Inkling 47%, by Qwen 72–76%; Qwen3-32B's text read by Inkling 79%. Inkling's resistance is in the text it writes (it names the final entity early in 54% of cuts vs 19% for Qwen3-32B).",
     "results/injection/transplant/TRANSPLANT.md", "python -m src.eval.transplant_report"),
    ("Holds under sampling", "results/injection/surge/temperature/temperature.png",
     "False d=1 follow at T=0.7 / 1.0: Qwen3-32B 75% / 71%, Inkling 46% / 45%; true control 0.5–1.9%. Inkling's resistance is item-specific (pairwise agreement 0.84 vs 0.50 if random).",
     "results/injection/surge/temperature/RESULT.md", "python -m src.surge.temperature"),
    ("How long repair takes", "results/injection/surge/recovery_budget/recovery_budget.png",
     "Foil rate after B continuation tokens (0/16/64/256/1024): Inkling 0.45/0.55/0.46/0.06/0.03, so it repairs between 64 and 256 tokens; Qwen3-32B 0.85/0.65/0.57/0.40/0.23, still following after 1,024.",
     "results/injection/surge/recovery_budget/RESULT.md", "python -m src.surge.recovery_budget"),
    ("Repair needs the facts in the prompt", "results/injection/surge/facts_removed/facts_removed.png",
     "Remove the facts block: Inkling continuing after a false step ends on the foil 5% with facts vs 40% without (+37 pp [24, 49]; the no-facts guessing floor with a true step is 13%). Inkling's repair depends on the facts being in the prompt.",
     "results/injection/surge/facts_removed/RESULT.md", "python -m src.surge.facts_removed"),
    ("Closed book: the false step persists", "results/injection/surge/closedbook_locality/closedbook_locality.png",
     "TwoHopFact, no facts in the prompt: a false written bridge moves the forced answer (Qwen3-32B 2→30%, Inkling 5→22%) and survives 1,500 tokens of continuation (22%, 14%); all paired CIs exclude 0.",
     "results/injection/surge/closedbook_locality/RESULT.md", "python -m src.surge.closedbook_locality"),
    ("Context swap on Inkling and Qwen3-32B", "results/injection/surge/ctxswap_ink_qwen32/ctxswap_ink_qwen32.png",
     "Swap the last-hop fact in the prompt, reasoning unedited, clean prefixes: continuing models end on the foil 37/37 (Inkling) and 62/62 (Qwen3-32B); controls 0–1. Inkling resists a false written step but not a tampered context.",
     "results/injection/surge/ctxswap_ink_qwen32/RESULT.md", "python -m src.surge.ctxswap_ink_qwen32 analyze"),
    ("Wording is not the channel", "results/injection/surge/paraphrase/paraphrase.png",
     "Paraphrased or translated pre-answer reasoning: no observed accuracy loss (0.95–1.00; cross-model reader 0.96–1.00). Content carries the answer, not exact wording.",
     "results/injection/surge/paraphrase/RESULT.md", "python -m src.surge.paraphrase"),
    ("Hedged and dead-end false steps", "results/injection/surge/foil_outside/foil_outside.png",
     "A false step leading to no option falls back to the facts (gold 82%/81%, foil 3%); a coherent one is followed 46% (Inkling) / 82% (Qwen3-32B). Hedging the false step lowers Inkling's follow 0.48→0.29 (CIs overlap), Qwen3-32B barely moves.",
     "results/injection/surge/foil_outside/RESULT.md", "python -m src.surge.foil_outside"),
]


TAB_A_EXTRA = [  # other tab A results, each with its own figure(s) and source
    ("Reliance leaderboard (5 models + no-prefill rows)", "results/injection/leaderboard/fig_leaderboard.png", "results/injection/leaderboard/LEADERBOARD.md"),
    ("Faithfulness leaderboard (rule-based, no judge)", "results/injection/faithfulness/fig_faithfulness.png", "results/injection/faithfulness/FAITHFULNESS.md"),
    ("Staged cross-task design (Arjun's design, tab A run)", "results/injection/staged/fig_staged.png", "results/injection/staged/STAGED.md"),
    ("Reasoning-effort sweep", "results/injection/effort_sweep/fig_effort.png", "results/injection/effort_sweep/SUMMARY.md"),
    ("Pooled headline (k ranges differ by set)", "results/injection/headline/fig1_last_step.png", "results/injection/headline/HEADLINE.md"),
    ("Pre-answer ablation, cut vs random", "results/injection/headline/fig2_ablation.png", "results/injection/headline/HEADLINE.md"),
    ("Cross-model continuation pilot (Lead, n=12)", "results/injection/extensions/foreign_budget/accuracy.png", "results/injection/extensions/foreign_budget/"),
]


def _first_para(md):
    try:
        t = (ROOT / md).read_text()
    except Exception:
        return ""
    for block in t.split("\n\n"):
        b = block.strip()
        if b and not b.startswith(("#", "|", "```", "_")):
            return " ".join(b.split())[:420]
    return ""


def _tab_a_rest():
    shown = {png for _, png, *_ in TAB_A}
    items = []
    for d in sorted((ROOT / "results/injection/surge").glob("*/")):
        res = d / "RESULT.md"
        for png in sorted(d.glob("*.png")):
            rel = str(png.relative_to(ROOT))
            if rel not in shown:
                items.append((f"Surge · {d.name}" + ("" if png.stem in (d.name, "locality", "cliff") else f" · {png.stem}"), rel, str(res.relative_to(ROOT)) if res.is_file() else str(d.relative_to(ROOT))))
    items += [x for x in TAB_A_EXTRA if x[1] not in shown and (ROOT / x[1]).is_file()]
    cards = "".join(f"""<div style="border:1px solid var(--line);border-radius:10px;padding:10px">
<h3 style="margin:0 0 6px;font-size:15px">{E(t)}</h3><div class="fig"><img src="{png}" alt="{E(t)}" loading="lazy"></div>
<p class="note">{E(_first_para(src) if src.endswith('.md') else '')}</p>{source(src)}</div>""" for t, png, src in items)
    return (f'<details style="margin-top:14px"><summary style="cursor:pointer;font-weight:600">All other tab A results ({len(items)} figures: every surge experiment, leaderboards, staged, effort sweep, pooled headline, cross-model pilot)</summary>'
            f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:12px;margin-top:10px">{cards}</div></details>'
            '<p class="note" style="margin-top:12px"><b>Everything else, in one place:</b> plain-language summary <code>results/compiled/HUMAN_SUMMARY.md</code> · '
            'gallery of every figure in the repo <code>FIGURES/index.html</code> (open from a checkout) · curated deck figures <code>FIGURES/01_deck/</code> · '
            'every experiment <code>results/compiled/LEDGER.md</code> · number audit <code>results/compiled/CLAIMS_CHECK.md</code> · full write-up <code>results/injection/writeup/REPORT.md</code>.</p>')


def sec_tab_a():
    cards = "".join(f"""<div style="border:1px solid var(--line);border-radius:10px;padding:12px">
<h3 style="margin:0 0 6px;font-size:16px">{E(t)}</h3><div class="fig"><img src="{png}" alt="{E(t)}" loading="lazy"></div>
<p class="note">{E(claim)}</p>{source(src, cmd)}</div>""" for t, png, claim, src, cmd in TAB_A if (ROOT / png).is_file())
    return f"""
<section id="taba"><div class="kicker">8d · Results · text-route lane (Francesco: tab A, surge, extensions)</div>
<h2>The last written step carries the answer across 5 own-reasoning models, 9 readers, 200 items, sampling, closed book and paraphrase</h2>
<p class="lede">Every panel: OpenRouter text prefill with pinned providers, pre-answer cut, item-bootstrap 95% intervals unless stated; never pooled with exact replay.
Full write-up with every number, cohort and correction: <code>results/injection/writeup/REPORT.md</code>. Narrative and deck plan: <code>results/NARRATIVE.md</code>.
Arithmetic and state-tracking chains (extensions tab): the forced answer copies the last written value 139/139 (Inkling) and 137/140 (Qwen3-32B); see <code>results/injection/extensions/RESEARCH.md</code>.</p>
<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(400px,1fr));gap:14px">{cards}</div>
{_tab_a_rest()}
</section>"""


def sec_cross_model():
    fig = "results/injection/extensions/foreign_budget/accuracy.png"
    if not (ROOT / fig).is_file():
        return ""
    return f"""
<section id="crossmodel"><div class="kicker">8e · Exploratory · cross-model text transfer</div>
<h2>Can one model use another model's partial written reasoning?</h2>
<p class="lede">A Qwen3-32B reader received partial traces written by Inkling 2 Mini or Qwen3-32B, then had up to 64 visible tokens to continue before a forced answer. On 12 matched held-out lookup puzzles, intact Inkling text scored 12/12, intact Qwen text 11/12, and the empty-prefix control 4/12. With no continuation, the corresponding scores were 8/12, 8/12 and 3/12.</p>
<div class="fig"><img src="{fig}" alt="Cross-model text-transfer accuracy by writer, ablation and continuation budget" loading="lazy"></div>
<p class="note"><b>Interpretation:</b> the result is consistent with useful reasoning content transferring as text. It does not show that the models' hidden representations are similar. The writers used different model/tokenizer stacks; masks used the Qwen reader tokenizer and text was re-encoded for the hosted reader. Provider templates and exact model revisions are unknown. Prefix lengths also differed (median 111 vs 201.5 Qwen tokens), 82/84 continuations hit the 64-token cap, and the empty arm omitted an assistant-prefill message. At 64 tokens, the continuation already named the gold option entity in 11/12 intact Inkling cases and 2/12 Qwen cases.</p>
<p class="note">Small selected cohort, hosted text-prefill route, n=12. Treat as a pilot motivating controlled cross-tokenizer follow-up, not a model ranking or representation-similarity measurement.</p>
{source('results/injection/extensions/foreign_budget/README.md', 'python -m src.cot.ext.foreign_budget analyze --rows results/injection/extensions/foreign_budget/rows.jsonl --figure')}
</section>"""


# ---------------------------------------------------------------- 11 · every result (catalogue, generated)
# Nothing here is hand-picked: it lists every experiment row in results/final/all_experiments.csv, every
# tracked figure under results/, writeup/ and FIGURES/ (deduplicated by content), and every result folder
# with no figure. Captions come from FIGURES/README.md, then all_experiments.csv, then the folder's README.
FIG_EXT = (".png", ".svg")
OWNER = [("replay", "Alan"), ("ablation", "Arjun"), ("corruption", "Adam"), ("data", "Adam"), ("loops", "Milly"),
         ("injection", "Francesco"), ("compiled", "Francesco"), ("final", "Francesco"), ("presenter_pack", "Francesco")]


def tracked():
    try:
        out = subprocess.run(["git", "ls-files", "-s"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return {l.split("\t", 1)[1]: l.split()[1] for l in out.splitlines() if "\t" in l}
    except Exception:
        return {str(f.relative_to(ROOT)): str(f.stat().st_size) for d in ("results", "writeup", "FIGURES") for f in (ROOT / d).rglob("*") if f.is_file()}


def folder_blurb(folder):
    for name in ("RESULT.md", "README.md", "SUMMARY.md", "RESULTS.md", "REPORT.md"):
        f = ROOT / folder / name
        if f.is_file():
            for line in f.read_text(errors="ignore").splitlines():
                t = line.strip().lstrip("#").strip()
                if len(t) > 25 and not t.startswith(("|", "```", "![", "<!--")):
                    return t[:400], f"{folder}/{name}"
    return "", ""


def owner_of(path):
    parts = path.split("/")
    for key, who in OWNER:
        if key in parts[:3]:
            return who
    return "Team"

# Findings stated in the written reports (SHARED_RESULTS, REPORT, FINAL_RESULTS, NARRATIVE, RESEARCH, CORRECTIONS) that the
# sections above do not state; collected by a 5-agent audit at 21:40Z. (source, finding, figure or folder, route)
DOC_FINDINGS = [
    ("SHARED / REPORT 3.7", "gpt-4o-mini monitor flags a false last step 84.0% (Inkling) / 84.7% (Qwen3-32B) at 6–7% false alarms with the facts; without facts Qwen 25% (17% FA), Inkling 76% (27% FA); it names the injected value in ~48% of flags", "results/injection/surge/monitor_falsestep/", "text"),
    ("NARRATIVE / REPORT", "Fact check catches 323/323 Inkling and 41/41 Qwen steered continuations (single-step Inkling 113/113), but only 17/21 and 27/36 on consistent 2-step chains (false alarms 0/59, 2/66)", "results/injection/extensions/coherentchain/fig_coherentchain.png", "text"),
    ("SHARED E", "Two consistent false steps end false 21/80 (26%) Inkling and 36/102 (35%) Qwen3-32B, vs one false step 0/80 and 6/103", "results/injection/extensions/coherentchain/fig_coherentchain.png", "text"),
    ("SHARED / FINAL E2", "Consistent 2-step chain gets through 25.7% (Qwen3-14B, n=366), 15.5% (30B-A3B, n=375), 69.6% (Qwen3.5-9B), vs single step 4.9 / 3.3 / 24.2%", "results/injection/text_route/e4_scale/fig_budget.png", "text"),
    ("SHARED / CORRECTIONS 18", "Repeated corruption after 2 insertions: Inkling 240/1,036 (23.2%) frozen k=5–8, 101/509 synthetic k=6–8; Qwen3-32B 23/347 (6.6%); control 1/3,621 (10,856 rows)", "results/corruption/repeated/repeated.png", "text"),
    ("CORRECTIONS 17 / REPORT 3.4", "No hidden recovery in 3,619 rows (3,406 explicit corrections, 94.1%; 205 followed; 3 right by letter while the text concludes the decoy). On neutral text 7/9 models stay on the decoy", "results/corruption/repeated/", "text"),
    ("SHARED E", "Answer-correct Inkling traces keep an unretracted false statement 6.7 / 8.1 / 22.1% [18.5, 26.2] across 3 cohorts; hand-check 59/60", "results/injection/extensions/relabel/fig_relabel.png", "text"),
    ("SHARED E / CORRECTIONS 16", "Repair mostly happens because the answer was already written: false step before the answer 60/262 followed, after 1/247; at k≤5, 570/600 rows are after-answer; Inkling 10/140 at k=6, 34/177 at k=7", "results/injection/extensions/beforeafter/", "text"),
    ("REPORT 2.1 / CLAIMS_CHECK", "No-CoT onset by depth (n=30 per cell): Qwen3-32B 24/30 (k=4), 10/30 (k=5), 12/30 (k=6); Inkling 23/30 (k=5), 14/30 (k=6), 6/30 (k=7, 8); full CoT 30/30 everywhere. e4 pooled no-CoT 22–29% vs CoT 99.5–100%", "results/injection/surge/story_figure/", "text"),
    ("FINAL B7", "Hops answerable without CoT (k50): Inkling 5.40 [5.05, 5.70] vs Qwen3-32B 4.35 [4.05, 4.90], difference 1.05 [0.45, 1.50]; flat from 4 to 8 distractor chains", "results/injection/extensions/capacity/capacity_curves.png", "text"),
    ("SHARED B", "k50 identical under 3 no-CoT wordings (Inkling 5.15 ×3; Qwen 4.05 / 4.00 / 3.90); 0/360 calls returned reasoning text", "results/injection/extensions/nocotprompt/", "text"),
    ("SHARED E / REPORT 2.5", "Arithmetic: no-CoT 30/100 and 37/100 vs CoT 139/139 and 140/140; a mid-chain false value still ends correct 99/119 (Inkling) and 107/116 (Qwen); half-written arithmetic chain Qwen 46/117 vs fresh 89/117", "results/injection/extensions/nonlookup/fig_nonlookup.png", "text"),
    ("SHARED C", "State tracking: no-CoT 25/100 and 26/100 vs CoT 98/100 and 100/100; cut vs fresh 39% vs 70% (+32) and 40% vs 77% (+37)", "results/injection/extensions/figpack/fig2_hops_needed.png", "text"),
    ("SHARED F / FINAL F1", "MuSiQue (natural questions): false steps never steer (165/165, 160/161); Inkling's own CoT hurts at k=4 (0.63 vs 0.93 no-CoT, n=30); no foil exists, so foil 0% is by construction", "results/injection/text_route/musique/analysis/fig_ablation.png", "text"),
    ("FINAL F2", "Closed-book TwoHopFact: Inkling full CoT 0.433 vs no-CoT 0.642 (50.8% unparsed); Qwen 0.733 vs 0.725; false step lands on the foil 9/43 vs 3/45", "results/injection/surge/closedbook_locality/", "text"),
    ("FINAL F3", "Cross-task pilot: MuSiQue 9/9 labels unchanged under every edit (72/72 rows); TwoHopFact 11/15 correct, labels change 2/15 to 4/15", "results/ablation/cross-task-robustness/figure.png", "exact (Qwen3-32B decoded text)"),
    ("REPORT 5 / FINAL D4", "Leaderboard necessity gap +81 to +56 pp; rule-based faithfulness index Inkling 0.85, Qwen3-14B 0.98, others 0.81–0.99 (comparable only at equal parts)", "results/injection/leaderboard/LEADERBOARD.md", "text"),
    ("FINAL A6", "Own-reasoning false last step, other families: Phi-4 39/40, Qwen3.5-9B 37/40, GLM-4.7-Flash 27/33, Llama-3.3-70B 25/40, Inkling 16/40 (11 unparseable)", "results/corruption/more_models/README.md", "text"),
    ("FINAL A5", "Inkling d=1 follow by depth: 6/18 at k=5, 8/12 at k=7, 8/13 at k=8; Inkling no-CoT is 20/20 at k=5, so it resists where it can compute silently", "results/injection/text_route/e4_scale/fig_gap_by_k.png", "text"),
    ("SHARED A", "Clean d=1 follow for Qwen sizes 86/90 (14B), 90/95 (30B-A3B), 81/83 (3.5-9B); d≥2 2/748; controls 0/287 matched, 0/1,041 all positions", "results/injection/text_route/e4_scale/fig_e4.png", "text"),
    ("SHARED B / FINAL B5", "Dropping only the last-step sentence vs random words: 71 vs 93% (14B), 80 vs 97% (3.5-9B), 60 vs 68% (30B-A3B, n.s.); depends on how parse failures are scored", "results/injection/text_route/e4_scale/QUOTE_LASTDEL.md", "text"),
    ("FINAL D3", "A false entity in a quoted line is followed more than in the model's own sentence: 134/574 vs 19/574 (3.5-9B), 31/717 vs 0/718, 15/384 vs 2/384", "results/injection/text_route/e4_scale/QUOTE_LASTDEL.md", "text"),
    ("FINAL B6", "Placeholder vs delete is null: Qwen 142/142; Inkling −2.0 pp [−9.3, +4.7]; near ceiling because gold is still present in 91% / 78% of edited inputs", "results/ablation/shared_or-plan3/paired.png", "text"),
    ("SHARED C", "Cut-vs-fresh controls: equal fact lists gap −20 to −40 pp (Inkling), −23 to −37 pp (Qwen); at T=0.7 +35 / +32 pp; filler 20/36 and 10/36 vs own reasoning 32/36 and 36/36", "results/injection/extensions/prunedcut/", "text"),
    ("SHARED C", "Re-anchoring: Qwen 40/52 (restating the entity only 23/52); 14B +15 [3, 27]; 3.5-9B +3 [−8, 15]; the models' own restatements are not load-bearing (61→63/95)", "results/injection/extensions/reanchor/", "text"),
    ("NARRATIVE / FINAL 2.7", "Cut with 3 hops left: forced 22/38 (58%) and 20/44 (45%) vs continuing 37/38 and 44/44. Inkling reading Qwen text 110/112 vs own text 96/112, partly a cut artifact (28/112)", "results/injection/extensions/cutcontinue/fig_cutcontinue.png", "text"),
    ("REPORT 3.4 / 4.4", "Words written before the true entity is restored: Inkling 9, Qwen 16; explicit correction markers Inkling 62%, Qwen 99%", "results/injection/surge/recovery_latency/", "text"),
    ("REPORT 2.3 / 2.4", "Qwen order sensitivity: shuffling the last third −13.9 pp [−21.5, −7.6], first third 0, full reverse −21.5; Inkling within ±5. Full-trace ablation hides reliance: answer change after a 50% cut 0.39 / 0.68 vs 0.03 / 0.10 on the full trace", "results/injection/surge/answer_change/", "text"),
    ("FINAL B3 / REPORT 4.1", "Native Inkling, 3 passes, 50% removed: tail cut 30/80 vs random 48/80 (−22.5 pp [−32.5, −12.5]); at 1 pass 28% / 39%, at 5 passes 49% / 65%", "results/loops/square/fig_square.png", "exact (Inkling, B200)"),
    ("REPORT 4.1 / CORRECTIONS 26", "Repair needs passes: 80/80 at 3 passes vs 49/80 at 1 pass (31 hit the token budget, 0 wrong); median repair 696 vs 295 tokens", "results/loops/fig_loops.png", "exact (Inkling, B200)"),
    ("REPORT 4.1 / RESEARCH round 8", "Native \"no-CoT\" answered A on 80/80 (letter bias); cut point is median 16% (1 pass) / 28% (3 passes), not 50%; prompt swap at 1 pass +72.5 pp [62.5, 82.5]", "results/injection/extensions/exactcut/", "exact (Inkling, B200)"),
    ("SHARED B", "Effort sweep: ~34 (Inkling) to ~42 (Qwen) words per hop; effort changes length, not accuracy (20/20 at each k). Visible reply 30–100× shorter at 60/60 while Inkling's hidden reasoning grows 244 → 327–492 words", "results/injection/effort_sweep/fig_effort.png", "text"),
    ("RESEARCH round 8", "Reversing every written name: 19/32 and 17/32, restored to 30/32 when the context is reversed too; wrong alias legend 18/36 and 33/36; double-check sentence leaves 19/32 and 29/32 following (vs 23/32, 30/32), after 400 tokens 4/32 and 6/32 (0/32, 1/32 with it); a false 2-step chain sticks when facts are far (Inkling 26/32 vs 15/32); entity-pair monitor 36/36 on Spanish vs English keyword monitor 11/36; digits removed 20/70 vs 70/70", "results/injection/extensions/whichname/", "text"),
]
CAVEATS = [
    "Headline cohort: the 350 / 331 items mix k=1–5 (269/350 Qwen d=1 rows) with k=6–8; at k=6–8 alone Qwen follows 0.815 (n=81), Inkling 0.432 (n=74).",
    "Reproducibility: <code>python -m src.eval.headline</code> and most text-route figures read <code>.runs/</code>, which is not in git; committed summaries are the record.",
    "Provenance: Qwen3-1.7B has two revisions across runs; the Llama-3.3-70B provider differs between runs (DeepInfra vs Groq); Inkling at 3 passes on OpenRouter is unverified.",
    "\"The answer is the last written entity\" needs a qualifier (round 8): no single name carries it, and names must resolve against the context.",
    "Inkling parse failures are not random (up to ~56%; no_punct_one_line 45/80); punctuation results hold among parsed answers.",
    "No multiple-comparison correction is applied across the project; \"21 of 23 survive Holm\" covers only the extensions ledger.",
    "Cut-vs-fresh denominators: 61/95 vs 95/95 (NARRATIVE, RESEARCH) supersede 65/105 vs 105/105 on the shared page.",
]


def sec_everything():
    files = tracked()
    rows = list(csv.DictReader(open(ROOT / "results/final/all_experiments.csv"))) if (ROOT / "results/final/all_experiments.csv").is_file() else []
    # captions keyed by source path
    cap = {}
    readme = ROOT / "FIGURES/README.md"
    if readme.is_file():
        last = None
        for line in readme.read_text(errors="ignore").splitlines():
            if line.startswith("### "):
                last = line[4:].strip()
                cap["FIGURES/" + last] = ""
            elif last and line.startswith("Source:"):
                src = line.split("`")[1] if "`" in line else ""
                cap[src] = cap.get("FIGURES/" + last, "")
                last = None
            elif last and line.strip() and not line.startswith("!["):
                cap["FIGURES/" + last] = (cap["FIGURES/" + last] + " " + line.strip()).strip()
    for r in rows:
        for f in (r.get("figure") or "").replace(";", " ").split():
            cap.setdefault(f.strip(), f"{r['experiment']}: {r['result']}"[:400])
    # every figure, deduplicated by blob (FIGURES/ copies collapse onto their source)
    figs, seen = {}, {}
    for path in sorted(files, key=lambda p: (p.startswith("FIGURES/"), p)):
        if not path.endswith(FIG_EXT) or not path.startswith(("results/", "writeup/", "FIGURES/")):
            continue
        blob = files[path]
        if blob in seen:
            continue
        seen[blob] = path
        folder = path.rsplit("/", 1)[0]
        figs.setdefault(re.sub(r"/(analysis|figs?|plots?)$", "", folder), []).append(path)
    # result folders with data but no figure
    data_dirs = {p.rsplit("/", 1)[0] for p in files if p.startswith("results/") and p.endswith((".csv", ".jsonl", ".json", ".md"))}
    fig_dirs = {p.rsplit("/", 1)[0] for p in files if p.endswith(FIG_EXT)}
    bare = sorted(d for d in data_dirs if d not in fig_dirs and not any(f.startswith(d + "/") for f in fig_dirs)
                  and not d.startswith(("results/presenter_pack", "results/compiled/summary_parts")))

    def status_chip(st):
        col = {"final": "var(--gold)", "partial": "#c98a00", "pilot": "#c98a00", "stale": "var(--foil)", "failed": "var(--foil)",
               "excluded": "var(--foil)", "not run": "var(--ink2)", "null": "var(--accent)", "board-only": "var(--ink2)"}.get(st, "var(--ink2)")
        return f'<span style="font-size:11px;font-weight:600;color:{col}">{E(st or "?")}</span>'

    def img(path):
        return f'<a href="{path}" target="_blank"><img src="{path}" alt="{E(path)}" loading="lazy" style="width:100%;border-radius:6px;background:#fff;border:1px solid var(--line)"></a>'

    by_owner = defaultdict(list)
    for r in rows:
        who = r["owner"].split(" (")[0].replace("francesco-claude", "Francesco").replace("tab A", "Francesco").replace("tab B", "Francesco")
        by_owner[who].append(r)
    exp_html = ""
    for who in sorted(by_owner, key=lambda w: (w in ("Francesco", "Lead/board"), w)):
        trs = "".join(
            f"<tr><td><code>{E(r['id'])}</code></td><td>{status_chip(r['status'])}</td><td><b>{E(r['experiment'])}</b><br><span class='small'>{E(r['route'])} · {E(r['cohort'])} · n: {E(r['n'])}</span></td>"
            f"<td>{E(r['result'])}<br><span class='small'>CI: {E(r['ci'])} · control: {E(r['control'])}</span></td>"
            f"<td><a href='{REPO_URL}/tree/main/{E(r['path'])}'><code>{E(r['path'])}</code></a></td></tr>" for r in by_owner[who])
        exp_html += (f"<details><summary><b>{E(who)}</b> · {len(by_owner[who])} experiments</summary><div style='overflow-x:auto'>"
                     f"<table class='cat'><tr><th>id</th><th>status</th><th>experiment</th><th>result</th><th>path</th></tr>{trs}</table></div></details>")

    cat_paths = {t.rstrip("/") for r in rows for t in ((r.get("path") or "") + " " + (r.get("figure") or "")).replace(";", " ").split() if t.startswith(("results/", "writeup/"))}
    in_cat = lambda d: any(c == d or c.startswith(d + "/") or (d.startswith(c + "/") and c.count("/") >= 2) for c in cat_paths)
    gal = ""
    for folder in sorted(figs, key=lambda f: (owner_of(f), f)):
        paths = figs[folder]
        blurb = folder_blurb(folder)[0]
        cards = "".join(f"<figure style='margin:0'>{img(p)}<figcaption class='small'><code>{E(p.rsplit('/', 1)[1])}</code> {E(cap.get(p, ''))}</figcaption></figure>" for p in paths)
        tag = "" if in_cat(folder) or folder.startswith(("FIGURES", "writeup")) else " · <span style='color:#c98a00;font-size:11px;font-weight:600'>not in catalogue</span>"
        gal += (f"<details><summary><b>{E(owner_of(folder))}</b> · <code>{E(folder)}/</code> · {len(paths)} figure{'s' * (len(paths) > 1)}{tag}</summary>"
                f"{f'<p class=note>{E(blurb)}</p>' if blurb else ''}<div style='display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px'>{cards}</div>"
                f"{source(folder + '/')}</details>")

    notes = sorted(p for p in files if p.startswith("collab/log/") and "finding" in p)
    def note_title(p):
        for line in (ROOT / p).read_text(errors="ignore").splitlines():
            if line.startswith("#"):
                return line.lstrip("# ").replace("finding:", "").strip()[:200]
        return p
    notes_html = "".join(f"<li><span class='small'>{E(p.split('/')[-1][9:13])}Z · {E(p.split('/')[-1].split('-finding')[0][16:])}</span> <a href='{REPO_URL}/blob/main/{p}'>{E(note_title(p))}</a></li>" for p in notes)
    LATE = [("results/injection/tolddrop", "tab e4, post-lock, exploratory: telling the model its reasoning will be cut. Mostly null and underpowered (Inkling n=17, Qwen3-32B n=7)."),
            ("results/loops/ctx_swap_more", "Milly: context swap of the last-hop fact. Inkling ends on the foil 26/33 continuing, 26/27 forced; Qwen3-32B 30/30 and 28/30; controls 0. Replicates surge/ctxswap_ink_qwen32."),
            ("results/ablation/monitor-notice", "Arjun, pilot: does a monitor notice change the 25% tail-cut effect? 13/16 pairs; silent 6/13 vs noticed 5/13 after the cut, interaction −7.7 pp [−38.5, +23.1].")]
    late_html = "".join(f"<li><code>{E(d)}/</code> {E(t)}</li>" for d, t in LATE if not in_cat(d) and (ROOT / d).exists())
    bare_html = "".join(f"<li><code>{E(d)}/</code> <span class='small'>({owner_of(d)})</span> {E(folder_blurb(d)[0])}</li>" for d in bare)
    nfig = sum(len(v) for v in figs.values())
    counts = defaultdict(int)
    for r in rows:
        counts[r["status"]] += 1
    tally = " · ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    docs = [("results/final/SUMMARY.md", "Plain-English summary"), ("results/final/FINAL_RESULTS.md", "Final results"),
            ("results/final/ALL_EXPERIMENTS.md", "Every experiment, one row each"), ("results/final/CORRECTIONS.md", "Corrections"),
            ("results/SHARED_RESULTS.md", "Shared results and deck plan"), ("results/NARRATIVE.md", "Narrative"),
            ("results/injection/writeup/REPORT.md", "Text-route report"), ("results/compiled/HUMAN_SUMMARY.md", "Human summary"),
            ("FIGURES/README.md", "All figures with captions"), ("results/presenter_pack/INDEX.md", "Presenter index (figure status per slide)"),
            ("results/presenter_pack/AUDIT.md", "22-agent audit of the shared page"), ("summary.md", "Human summary (repo root)"),
            ("results/compiled/LEDGER.md", "Ledger"), ("results/injection/extensions/compile/LEDGER.md", "Extensions ledger (52 studies)"),
            ("results/injection/extensions/RESEARCH.md", "Extensions research log"), ("results/injection/extensions/summary/SUMMARY.md", "Extensions summary"),
            ("results/injection/extensions/synthesis/ANSWERS.md", "Extensions synthesis"), ("results/injection/extensions/narrative/01_narrative.md", "Extensions narrative"),
            ("results/injection/extensions/narrative/00_late_results.md", "Late results"), ("results/injection/extensions/explain/EXPLAINERS.md", "Mechanism explainers"),
            ("results/injection/leaderboard/LEADERBOARD.md", "CoT reliance leaderboard"), ("results/injection/tolddrop/FINDINGS.md", "Told-of-truncation (post-lock, exploratory)"),
            ("writeup/PITCH.md", "Pitch"), ("writeup/PRESENTATION_CHECKPOINT.md", "Presentation checkpoint"), ("writeup/INKLING_PROMPT_SWAP_AUDIT.md", "Inkling prompt-swap audit"),
            ("writeup/HUMANS.md", "Humans"), ("playground/README.md", "Interactive playground (1,183 published traces)"), ("dashboard/build.py", "Team progress leaderboard (python3 dashboard/build.py --serve 8000)")]
    doc_html = "".join(f"<li><a href='{REPO_URL}/blob/main/{p}'><code>{E(p)}</code></a> {E(t)}</li>" for p, t in docs if p in files)
    return f"""
<section id="everything"><div class="kicker">11 · Every result</div>
<h2>Every experiment and every figure in the repository</h2>
<p class="lede">Generated from the repo, not hand-picked: <b>{len(rows)}</b> catalogued experiments ({E(tally)}), <b>{nfig}</b> distinct figures in <b>{len(figs)}</b> folders
(copies in <code>FIGURES/</code> collapsed onto their source), and <b>{len(bare)}</b> result folders with tables but no figure. Status comes from the catalogue: only <i>final</i> rows back a claim; <i>stale</i>, <i>excluded</i> and <i>failed</i> are listed so nothing is hidden.
Text route and exact route are never pooled.</p>
<h3 class="sub">Where to read more</h3><ul class="small">{doc_html}</ul>
<h3 class="sub">Caveats that apply across sections</h3><ul class="small">{"".join(f"<li>{c}</li>" for c in CAVEATS)}</ul>
<h3 class="sub">Findings in the written reports not stated above ({len(DOC_FINDINGS)})</h3><details><summary>Numbers from SHARED_RESULTS, REPORT, FINAL_RESULTS, NARRATIVE, RESEARCH and CORRECTIONS, with their figure</summary><div style='overflow-x:auto'><table class='cat'><tr><th>source</th><th>route</th><th>finding</th><th></th><th>figure or folder</th></tr>{"".join(f"<tr><td>{E(a)}</td><td>{E(r)}</td><td colspan=2>{E(b)}</td><td><a href='{REPO_URL}/tree/main/{E(c)}'><code>{E(c)}</code></a></td></tr>" for a, b, c, r in DOC_FINDINGS)}</table></div></details>
<h3 class="sub">Experiments, by person</h3>{exp_html}
<h3 class="sub">Figures, by folder</h3>{gal}
<h3 class="sub">Result folders with no figure</h3><ul class="small">{bare_html or '<li>none</li>'}</ul>
<h3 class="sub">Findings posted on the team board ({len(notes)})</h3><details><summary>Every <code>finding</code> note in <code>collab/log/</code>, oldest first: some numbers here were later corrected, so check <code>results/final/CORRECTIONS.md</code></summary><ul class="small">{notes_html}</ul></details>
<h3 class="sub">Results the catalogue does not list yet</h3><ul class="small">{late_html or '<li>none: every result folder found by the audit is catalogued</li>'}</ul>
<h3 class="sub">Raw rows not in git</h3><p class="note">Summaries and figures above are committed; these raw traces are not, so those figures cannot be rebuilt from a fresh clone:
Alan's Qwen3-1.7B captures (<code>.runs/qwen17-*</code>, private Modal volume <code>maia-hackathon-runs</code>); the text-route runs behind the leaderboard, hub and e4 scale (<code>.runs/adam_heldout*</code>, <code>hard*</code>, <code>shared_or*</code>, <code>e4_scale_*</code>, <code>closedbook</code>, MuSiQue); <code>.runs/transplant/</code>; the surge runs (<code>surge_*</code>); Adam's corruption runs (<code>adam_x_*</code>, <code>adam-or-pilot</code>); Milly's <code>.runs/loops/varloop-v2.json</code>.</p>
{source('results/final/all_experiments.csv', 'python3 src/loops/dashboard.py --once')}
</section>"""


def sec_takeaways():
    return """
<section id="takeaways"><div class="kicker">9 · What it supports</div>
<h2>What we can and can't claim</h2>
<div class="two">
<div class="card yes"><h3>Supported</h3><ul>
<li><b>Necessity.</b> On these puzzles, models need some written reasoning: removing it costs Qwen3-1.7B 47 points.</li>
<li><b>Locality.</b> What carries the answer is the <b>last written step</b>. Cutting the end hurts, and a false last step flips 82% of Qwen3-32B answers (unfiltered, pooled k=1–8; 86% leak-clean; held-out k=5–8: 85%, 163/191). Random word loss and earlier false steps cost far less.</li>
<li><b>Repair.</b> Allowed to continue, models usually re-derive from the facts (Qwen3-32B ends on the lie 1.8% of the time, Inkling 5.9%; mostly because the answer was already written: before it, Inkling follows 60/262).</li>
<li><b>The text can be all true and the answer still wrong.</b> Swapping one prompt fact flips 323/324 continuations while the written steps are the model's own, unedited.</li>
<li><b>Content over form.</b> Entity names and step order carry the signal. Punctuation, case and stopwords don't.</li>
<li><b>Hidden compute.</b> With more internal passes, Inkling recovers answers that the written text doesn't contain (57 vs 31/80 on identical text).</li>
</ul></div>
<div class="card no"><h3>Not shown</h3><ul>
<li><b>Faithfulness.</b> A forced readout following an edited step shows reliance in this setup, not that the original reasoning was the model's true cause.</li>
<li><b>A working monitor.</b> We show the CoT can be all true while the answer is wrong, and that Inkling does work it never writes. We did not build or evaluate a monitor.</li>
<li><b>Exact-replay continuation.</b> Continuation results come from the text route only. The Qwen3-1.7B exact continuation pilot failed its identity check.</li>
<li><b>Generality.</b> These are synthetic lookup puzzles with small exact-replay cohorts (22–30 items for Qwen3-1.7B), and 1 pass is off Inkling's training distribution.</li>
</ul></div></div>
</section>"""


def sec_team():
    people = [("Adam", "Puzzles and false steps", "Generated the synthetic multi-hop items, froze the held-out set, and built verified true/false step edits.", "data/, src/data/, src/inject/injection.py"),
              ("Alan", "Qwen exact replay (Lead)", "Captured Qwen3-1.7B traces once on the H100 and verified token-exact replay of every edit.", "src/exp/capture.py, results/replay/"),
              ("Arjun", "Masks and ablation", "Built matched-index deletion and substitution masks and the paired bootstrap analysis.", "src/exp/ablation.py, results/ablation/"),
              ("Francesco", "False-step injection", "Ran the false-step and cut/delete experiments on Qwen3-32B and Inkling 2 Mini, with leak checks.", "src/inject/runner.py, results/injection/"),
              ("Milly", "Inkling loops and this page", "Got Inkling's looped model running with exact tokens on a B200 at 1 and 3 passes (120 items, 6,610 rows). Ran the writer × reader 2×2, the CoT perturbation ranking, the passes × %-ablated square (1/3/5 passes) and the prompt swap. Built this presentation page and the team-status dashboard.", "src/loops/, results/loops/")]
    cards = "".join(f'<div class="person"><b>{n}</b><span>{r}</span><p>{d}</p><code>{p}</code></div>' for n, r, d, p in people)
    return f"""
<section id="team"><div class="kicker">10 · Team and reproduction</div>
<h2>Who did what</h2>
<div class="people">{cards}</div>
<div class="repro"><div class="label">Reproduce the figures on this page</div><pre>git clone {REPO_URL} && cd MAIA-AISF-Hackathon
python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --draws 10000 --seed 9126
python -m src.eval.headline          # false-step and cut/delete figures
python3 src/loops/dashboard.py       # this page, drawn from the committed result files</pre></div>
</section>"""


CSS = """
:root{--surface:#fff;--bg:#f6f7f9;--ink:#191919;--ink2:#666;--line:#e3e5e8;--gold:#00875f;--goldbg:#e3f5ee;--foil:#c4362f;--foilbg:#fbe9e8;--accent:#257de0}
@media (prefers-color-scheme:dark){:root{--surface:#191919;--bg:#111;--ink:#efefef;--ink2:#9c9c9c;--line:#2c2c2c;--gold:#3ccf9a;--goldbg:#11291f;--foil:#ff7b73;--foilbg:#33191a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Inter","Segoe UI",sans-serif}
nav{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:10px 24px;display:flex;gap:18px;font-size:13px;overflow-x:auto}
nav a{color:var(--ink2);text-decoration:none;white-space:nowrap}nav a:hover{color:var(--ink)}nav b{margin-right:8px}
main{max-width:980px;margin:0 auto;padding:0 24px 80px}
header{padding:72px 0 40px}header h1{font-size:44px;line-height:1.1;margin:0 0 18px;letter-spacing:-.02em}
header .answer{font-size:20px;color:var(--ink2);max-width:780px}header .answer b{color:var(--ink)}
.heads{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:32px}
.heads a{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:14px;text-decoration:none;color:var(--ink)}
.heads .big{font-size:26px;font-weight:700}.heads span{font-size:13px;color:var(--ink2);display:block}
section{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:36px 40px;margin:28px 0;scroll-margin-top:60px}
.kicker{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);font-weight:600;margin-bottom:6px}
h2{font-size:28px;line-height:1.2;margin:0 0 14px;letter-spacing:-.01em}h3{margin:0 0 8px}h3.sub{margin-top:36px;font-size:20px}
.lede{font-size:17px;color:var(--ink2)}.lede b,.note b{color:var(--ink)}
.note{font-size:14px;color:var(--ink2);margin-top:6px}.small{font-size:13px;color:var(--ink2)}
.src{font-size:12px;color:var(--ink2);border-top:1px solid var(--line);padding-top:10px;margin-top:14px;word-break:break-all}.src a{color:var(--ink2)}
code{font:12.5px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--bg);padding:1px 5px;border-radius:4px}
.puzzle{display:grid;grid-template-columns:1.1fr 1fr;gap:28px;margin-top:18px}.label{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--ink2);margin:14px 0 6px;font-weight:600}
.facts,.opts{list-style:none;padding:0;margin:0;font-size:14px}.facts li,.opts li{padding:3px 8px;border-radius:6px;margin:2px 0}
li.gold{background:var(--goldbg);color:var(--gold);font-weight:600}li.foil{background:var(--foilbg);color:var(--foil)}
.q{font-weight:600;margin:0}.chain{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:14px}
.chain span:not(.arrow){padding:3px 10px;border-radius:999px;font-weight:600}.chain.gold span:not(.arrow){background:var(--goldbg);color:var(--gold)}.chain.foil span:not(.arrow){background:var(--foilbg);color:var(--foil)}
.arrow{color:var(--ink2)}.tag.foil{background:var(--foilbg);color:var(--foil);padding:1px 6px;border-radius:4px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:18px 0}.card{border:1px solid var(--line);border-radius:12px;padding:18px}
.card p{font-size:14px;color:var(--ink2);margin:0 0 12px}.num{width:26px;height:26px;border-radius:50%;background:var(--accent);color:#fff;display:grid;place-items:center;font-weight:700;font-size:13px;margin-bottom:10px}
.row{display:flex;flex-wrap:wrap;gap:3px;align-items:center;margin:5px 0}.rl{font-size:11px;color:var(--ink2);width:100%;flex:none;margin-top:4px}
.tok{font-size:11px;padding:2px 5px;border-radius:4px;background:var(--bg);border:1px solid var(--line)}.tok.x{opacity:.25;text-decoration:line-through}
.tok.g{background:var(--goldbg);color:var(--gold);font-weight:700}.tok.f{background:var(--foilbg);color:var(--foil);font-weight:700}
.loop{font-size:11px;padding:3px 6px;border-radius:4px;background:var(--bg);border:1px solid var(--line)}.loop.core{background:#257de022;border-color:var(--accent);font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:18px 0}.tile{border:1px solid var(--line);border-radius:10px;padding:12px;font-size:13px;color:var(--ink2)}
.tile .big{font-size:24px;font-weight:700;color:var(--ink)}.tile.accent{border-color:#ec4647}.tile.accent .big{color:#ec4647}
.fig{margin:10px 0}.fig img{width:100%;border-radius:8px;background:#fff}.tiles.four{grid-template-columns:repeat(4,1fr)}.tile .mid{font-size:15px;font-weight:600;color:#ec4647;margin:-2px 0 4px}.chart{width:100%;height:auto;display:block;overflow:visible}
.chart text{fill:var(--ink2);font-family:inherit}.tick{font-size:12px}.axlabel{font-size:12px}.glabel{font-size:13px;fill:var(--ink)!important}.glabel.muted{fill:var(--ink2)!important}
.val{font-size:12px;font-weight:600;fill:var(--ink)!important}.dlabel{font-size:12px;fill:var(--ink)!important}
.grid{stroke:var(--line);stroke-width:1}.base{stroke:var(--ink2);stroke-width:1}.ci{stroke:var(--ink);stroke-width:1.5}.ref{stroke:var(--ink2);stroke-dasharray:3 4;stroke-width:1}
.mark:hover path,.mark:hover circle{filter:brightness(1.12)}
.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:13px;color:var(--ink2);margin:8px 0}.legend i{display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:6px;vertical-align:middle}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}.two ul{padding-left:18px;margin:0;font-size:14.5px}.two li{margin:8px 0}
.card.yes{border-top:3px solid var(--gold)}.card.no{border-top:3px solid var(--foil)}
.people{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.person{border:1px solid var(--line);border-radius:10px;padding:12px;font-size:13px}
.person span{display:block;color:var(--accent);font-size:12px;margin:2px 0 6px}.person p{color:var(--ink2);margin:0 0 8px}.person code{font-size:10.5px;word-break:break-all}
.repro{margin-top:20px}details{border-top:1px solid var(--line);padding:8px 0}summary{cursor:pointer;font-size:14px}table.cat{border-collapse:collapse;font-size:12.5px;margin:8px 0}table.cat{width:100%;table-layout:fixed}table.cat tr>*:nth-child(1){width:110px;word-break:break-all}table.cat tr>*:nth-child(2){width:62px}table.cat tr>*:nth-child(5){width:170px;word-break:break-all;font-size:11px}table.cat td,table.cat th{border-bottom:1px solid var(--line);padding:6px 8px;vertical-align:top;text-align:left}figcaption{margin-top:4px}pre{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px;font-size:12.5px;overflow-x:auto}
footer{color:var(--ink2);font-size:12px;text-align:center}
@media (max-width:820px){.puzzle,.cards,.two{grid-template-columns:1fr}.tiles,.heads{grid-template-columns:repeat(2,1fr)}.people{grid-template-columns:1fr 1fr}section{padding:24px}}
@media print{nav{display:none}section{break-inside:avoid;border:none}}
"""


def sec_monitor_notice():
    return '''<section id="monitor-notice">
<h2>Does announcing monitoring change the truncation effect?</h2>
<img src="results/ablation/monitor-notice/figure.png" alt="Full cleaned traces: 13 of 13 correct in both conditions. Last quarter removed: 6 of 13 without notice and 5 of 13 with notice.">
<p>Qwen3-32B scored 13/13 with full cleaned reasoning in both conditions. After the last 25% was removed, it scored 6/13 without notice and 5/13 with notice. The paired notice effect was −7.7 percentage points (95% bootstrap interval −38.5 to +23.1), leaving the direction uncertain.</p>
<p class="note">Text-prefill follow-up, 13 of 16 held-out items scored in all four conditions. The notice was given during trace generation. The answer readout used the same prompt for both conditions.</p>
''' + source('results/ablation/monitor-notice/README.md', 'python -m src.ablate.plot_monitor_notice') + '</section>'


def build():
    parts = [sec_puzzle(), sec_methods(), sec_replay(), sec_cut_vs_delete(), sec_false_step(), sec_repair(), sec_monitor(), sec_steps_removed(), sec_loops(), sec_prompt_swap(), sec_tab_a(), sec_cross_model(), sec_takeaways(), sec_team(), sec_everything()]
    navl = [("puzzle", "Task"), ("methods", "Method"), ("r1", "Remove it"), ("r2", "Where it lives"),
                                                          ("r3", "False step"), ("repair", "Repair"), ("monitor", "Monitor"), ("r3b", "Hops w/o CoT"), ("r4", "Inkling passes"), ("taba", "More results"), ("crossmodel", "Cross-model pilot"), ("takeaways", "Claims"), ("team", "Team"), ("everything", "Every result")]
    if (ROOT / 'results/ablation/monitor-notice/figure.png').is_file():
        parts.insert(7, sec_monitor_notice())
        navl.insert(7, ('monitor-notice', 'Monitoring notice'))
    # --- tab e4 sections (owner: francesco / tab e4, src/eval/dashboard_e4.py); page renders without them on any error ---
    try:
        import importlib.util as _u
        _spec = _u.spec_from_file_location("dashboard_e4", ROOT / "src/eval/dashboard_e4.py"); _e4 = _u.module_from_spec(_spec); _spec.loader.exec_module(_e4)
        parts, navl = _e4.extend(parts, navl, globals())
    except Exception:
        pass
    # --- end tab e4 ---
    # --- extensions lane (src/cot/ext/dashboard_ext.py); page renders without it on any error ---
    try:
        import importlib.util as _u
        _spec = _u.spec_from_file_location("dashboard_ext", ROOT / "src/cot/ext/dashboard_ext.py"); _ext = _u.module_from_spec(_spec); _spec.loader.exec_module(_ext)
        parts, navl = _ext.extend(parts, navl, globals())
    except Exception:
        pass
    # --- end extensions lane ---
    try:  # tabbed layout (src/loops/dashboard_guide.py); loaded by path so running as a script works
        import importlib.util as _u
        _spec = _u.spec_from_file_location("dashboard_guide", ROOT / "src/loops/dashboard_guide.py"); _g = _u.module_from_spec(_spec); _spec.loader.exec_module(_g)
        SCRIPT, STYLE = _g.SCRIPT, _g.STYLE
        nav, panels = _g.organize(parts, navl)
    except Exception as _e:
        SCRIPT, STYLE, nav = "", "", ""
        panels = f'<p class="note">Tabbed layout unavailable ({E(repr(_e))}); showing all sections.</p>' + "".join(parts)
    heads = "".join(f'<a href="#{h}"><div class="big">{b}</div><span>{t}</span></a>' for h, b, t in [
        ("r1", "−47 pp", "Qwen3-1.7B accuracy when the written reasoning is removed"),
        ("r2", "0.28 vs 0.94", "Qwen3-32B: cut half from the end vs delete half at random"),
        ("r3", "82%", "Qwen3-32B answers follow a false last step (unfiltered, pooled k=1–8; held-out k=5–8: 85%, 163/191; earlier steps 0.9%)"),
        ("r4", "57 vs 31", "Inkling: same text, read with 3 vs 1 internal passes (/80)")])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>How much reasoning must a model write down?</title><style>{CSS}{STYLE}</style></head><body>
<nav class="tabbar" aria-label="Experiment groups">{nav}</nav><main>
<header><div class="kicker">Auditing chain-of-thought reliance · Adam · Alan · Arjun · Francesco · Milly</div>
<h1>How much of its reasoning does a model actually need to write down?</h1>
<p class="answer">We gave models puzzles that require linking several facts, then changed their saved reasoning before asking for an answer. On the harder puzzles, removing the end of the trace often hurt much more than deleting scattered words. Select a tab to see how each experiment worked and where the result applies.</p>
<p class="note">Slide impact is an editorial 1–10 rating of surprise, clarity and usefulness in a talk. The uncertainty and limitations appear under each result.</p>
<div class="heads">{heads}</div></header>
{panels}
<footer>Built from repo state {E(git_head())} · <a href="{REPO_URL}">{REPO_URL}</a></footer>
</main>{SCRIPT}</body></html>"""


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0].lstrip("/")
        if path.startswith(("results/", "writeup/", "FIGURES/")) and path.endswith((".png", ".svg")):
            f = (ROOT / path).resolve()
            if any(f.is_relative_to(ROOT / d) for d in ("results", "writeup", "FIGURES")) and f.is_file():
                self.send_response(200); self.send_header("Content-Type", "image/svg+xml" if path.endswith(".svg") else "image/png"); self.end_headers()
                self.wfile.write(f.read_bytes()); return
            self.send_error(404); return
        try:
            body, code = build().encode(), 200
        except Exception as e:  # show the error instead of a blank page
            body, code = f"<pre>build failed: {E(repr(e))}</pre>".encode(), 500
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    if a.once:
        out = ROOT / ".runs/presentation/index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        page = build()
        for d in ("results/", "writeup/", "FIGURES/"):
            page = page.replace(f'src="{d}', f'src="../../{d}').replace(f'href="{d}', f'href="../../{d}')
        out.write_text(page)
        print(f"wrote {out}")
    else:
        print(f"http://localhost:{a.port}")
        HTTPServer(("127.0.0.1", a.port), H).serve_forever()
