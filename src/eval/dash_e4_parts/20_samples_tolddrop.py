"""Dashboard parts: sample figures (README-parsed) and the post-lock told-drop experiment. Standard library only."""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SAMPLES = "results/final/figs/samples"
TD = "results/injection/tolddrop"


def _readme_entries():
    """{png basename stem: dict(title, caption, source, rebuild)} parsed from README_F*.md."""
    out = {}
    for f in sorted((ROOT / SAMPLES).glob("README_F*.md")):
        txt = f.read_text()
        m = re.search(r"Rebuild all three[^:]*:\s*`([^`]+)`", txt)
        rebuild = m.group(1) if m else ""
        if not m:
            m = re.search(r"Rebuild all three from committed rows[^:]*:\s*`([^`]+)`", txt)
            rebuild = m.group(1) if m else ""
        for sec in re.split(r"^## ", txt, flags=re.M)[1:]:
            title = sec.splitlines()[0].strip()
            pm = re.search(r"Path:\**\s*`([^`]+?\.png)`", sec) or re.search(r"\*\*Path:\*\*\s*`([^`]+?\.png)`", sec)
            if not pm:
                continue
            stem = Path(pm.group(1)).stem
            cap = re.search(r"Caption:\**\s*(.+)", sec)
            src = re.search(r"(?:Source|Data):\**\s*(.+)", sec)
            out[stem] = dict(title=title, caption=cap.group(1).strip() if cap else "",
                             source=src.group(1).strip() if src else "", rebuild=rebuild)
    return out


def _md(E, s):
    """Escape, then render `code` spans."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", E(s))


def sec_samples(h):
    E = h["E"]
    try:
        info = _readme_entries()
        pngs = sorted((ROOT / SAMPLES).glob("*.png"))
        figs = []
        for p in pngs:
            d = info.get(p.stem, {})
            pilot = ""
            if p.stem.startswith("f2a"):
                pilot = '<p class="note"><b>Pilot (n=12).</b> Twelve items at k=6–8, one run; read as a pilot, not a result.</p>'
            figs.append(
                f'<h3>{E(d.get("title", p.stem))}</h3>'
                f'<div class="fig"><img loading="lazy" src="{E(SAMPLES + "/" + p.name)}" alt="{E(d.get("title", p.stem))}"></div>'
                f'<p class="note">{_md(E, d.get("caption", ""))}</p>{pilot}'
                f'<div class="src">Source: {_md(E, d.get("source", "see README"))}'
                + (f' · Rebuild: <code>{E(d["rebuild"])}</code>' if d.get("rebuild") else "") + "</div>")
        body = "\n".join(figs) or '<p class="note">No sample figures found.</p>'
    except Exception as e:
        body = f'<p class="note">sample figures unavailable: {E(repr(e))}</p>'
    return f'''
<section id="e4-samples"><div class="kicker">Sample figures · one idea each</div>
<h2>Sample figures</h2>
<p class="lede">Six single-idea figures built from committed rows: the answer is the last written entity, looked up in the current context.</p>
<p class="note">With no chain of thought, both models reach chance by 7 hops (CORRECTIONS row 9).</p>
{body}
{h["source"](SAMPLES + "/", "python3 -m src.eval.plot_sample_f1 && git fetch origin && python3 -m src.eval.plot_sample_f2")}
</section>'''


def _pct(x):
    return "" if x in (None, "") else f"{100 * float(x):.0f}%"


def _pp(r):
    return f'{100 * float(r["est"]):+.1f} [{100 * float(r["lo"]):+.1f}, {100 * float(r["hi"]):+.1f}] (n={r["n"]})'


def sec_tolddrop(h):
    E = h["E"]
    head = ('<section id="e4-tolddrop"><div class="kicker">Post-lock · exploratory</div>'
            '<h2>Told: last n% dropped</h2>'
            '<p class="note"><b>Post-lock, exploratory; not part of the locked results.</b></p>'
            '<p class="lede">The model is told in its prompt that the last 25% or 50% of its reasoning will be deleted before the answer is read. '
            'Its reasoning is then truncated and the answer forced. Inkling 2 Mini and Qwen3-32B, text route, 80 held-out items at k5–8.</p>')
    tail = "\n" + h["source"](TD + "/", "python -m src.cot.ext.tolddrop") + "</section>"
    try:
        fp, sp = ROOT / TD / "FINDINGS.md", ROOT / TD / "summary.csv"
        if not (fp.exists() and sp.exists()):
            return head + (f'<p class="note"><b>Run in progress.</b> FINDINGS.md and summary.csv are not written yet. '
                           f'Output will appear in <code>{TD}/</code>.</p>') + tail
        rows = list(csv.DictReader(open(sp)))
        models = list(dict.fromkeys(r["model"] for r in rows))
        out = [head]
        conds = ["U", "T0", "T25", "T50"]
        label = {"U": "U (no note)", "T0": "T0 (kept in full)", "T25": "T25 (told 25% dropped)", "T50": "T50 (told 50% dropped)"}
        for m in models:
            acc = [r for r in rows if r["section"] == "accuracy" and r["model"] == m]
            if not acc:
                continue
            ps = sorted({float(r["p"]) for r in acc})
            t = [f"<h3>{E(m)}</h3><table><tr><th>condition</th>" + "".join(f"<th>{int(p * 100)}% dropped</th>" for p in ps) + "</tr>"]
            for c in conds:
                cells = []
                for p in ps:
                    r = next((r for r in acc if r["cond"] == c and float(r["p"]) == p), None)
                    cells.append(f'<td>{r["k"]}/{r["n"]} = {_pct(r["est"])} [{_pct(r["lo"])}, {_pct(r["hi"])}]</td>' if r else "<td>–</td>")
                t.append(f"<tr><td>{E(label[c])}</td>" + "".join(cells) + "</tr>")
            t.append("</table>")
            out.append("".join(t))
        con = [r for r in rows if r["section"] == "contrast"]
        keep = [r for r in con if r["cond"].startswith("told protects") or r["cond"].startswith("own cliff")]
        names = list(dict.fromkeys(r["cond"] for r in keep))
        if names:
            t = ["<h3>Headline paired contrasts (pp, item bootstrap 95% CI)</h3><table><tr><th>contrast</th>"
                 + "".join(f"<th>{E(m)}</th>" for m in models) + "</tr>"]
            for n in names:
                cells = []
                for m in models:
                    r = next((r for r in keep if r["cond"] == n and r["model"] == m), None)
                    cells.append(f"<td>{E(_pp(r))}</td>" if r else "<td>–</td>")
                t.append(f"<tr><td>{E(n)}</td>" + "".join(cells) + "</tr>")
            t.append("</table>")
            out.append("".join(t))
        png = TD + "/fig_tolddrop.png"
        if (ROOT / png).exists():
            out.append(f'<div class="fig"><img loading="lazy" src="{png}" alt="Told-drop: forced accuracy by condition and percent dropped"></div>')
        mech = [r for r in rows if r["section"] == "mechanism"]
        if mech:
            t = ["<h3>Mechanism: front-loading and trace length</h3><table><tr><th>model</th><th>cond</th><th>mean words (median)</th>"
                 "<th>first gold position</th><th>first final claim</th><th>kept 50% has gold</th><th>deletion talk</th></tr>"]
            for r in mech:
                t.append(f'<tr><td>{E(r["model"])}</td><td>{E(r["cond"])}</td><td>{float(r["words"]):.0f} ({E(r["words_med"])})</td>'
                         f'<td>{float(r["first_gold"]):.2f}</td><td>{float(r["first_claim"]):.2f}</td>'
                         f'<td>{_pct(r["kept50_has_gold"])}</td><td>{E(r["mentions_deletion"])}/{E(r["n"])}</td></tr>')
            t.append("</table>")
            out.append("".join(t))
        ns = sorted({r["n"] for r in rows if r["section"] == "accuracy"}, key=int)
        out.append(f'<p class="note">n per cell: {E(", ".join(ns))} items (target 80; the run may be incomplete). Single seed, T=0, one note wording. '
                   'The cut is on the full reasoning, so 0% dropped includes the model\'s own conclusion. Full caveats in '
                   f'<a href="{TD}/FINDINGS.md">FINDINGS.md</a>.</p>')
        return "".join(out[:1]) + "\n".join(out[1:]) + tail
    except Exception as e:
        return head + f'<p class="note">told-drop section unavailable: {E(repr(e))}</p>' + tail


PARTS = [("e4-loopsabl", "e4-samples", "Sample figures", sec_samples),
         ("e4-samples", "e4-tolddrop", "Told: last n% dropped", sec_tolddrop)]
