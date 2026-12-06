"""Build the findings slide pack in the team deck's style from JSON slide specs.

    python -m src.cot.ext.deckpack            # all specs -> results/injection/extensions/deck/ALL_FINDINGS.pptx
    python -m src.cot.ext.deckpack 03_reads   # one spec file -> deck/parts/03_reads.pptx (for checking)

Specs: results/injection/extensions/deck/specs/*.json and results/compiled/deck_parts/*.json, each a JSON
list of slides, built in file-name order. Slide fields (all text plain, no markdown):
  type    "section" | "figure" | "stats" | "table"
  kicker  short upper-case label above the title (<= 60 chars)
  title   the finding as a sentence fragment, no full stop (<= 60 chars)
  body    one sentence under the title (<= 150 chars), optional
  image   repo-relative PNG path (type figure)
  stats   list of {label, value, note, tone}; tone "red" or "dark"; max 3 beside a figure, max 4 on a stats slide
  header, rows   table header and rows (max 6 columns, max 9 rows; keep cells short, counts as x/n)
  footer  route, model, n, source directory and the main caveat (<= 230 chars)
  notes   speaker notes: what was done, counts, limits (any length)
"""
import copy, json, pathlib, sys
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[3]
DECK = ROOT / "results/injection/extensions/deck"
TEMPLATE = DECK / "template.pptx"
SPEC_DIRS = [DECK / "specs", ROOT / "results/compiled/deck_parts"]
INK, MUTE, CARD, RED, BLUE = "1F2247", "3D4275", "ECEEFF", "D9472A", "6FD6F5"
HEAD, BODY, MONO = "Silkscreen", "Pixelify Sans", "JetBrains Mono"


def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, s, size, font=BODY, color=INK, bold=False, wrap=True):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    for i, line in enumerate(str(s).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(size), font, bold, rgb(color)
    return tb


def card(slide, x, y, w, h, fill=CARD):
    for dx, col in ((0.04, INK), (0, fill)):
        s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + dx), Inches(y + dx), Inches(w), Inches(h))
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(col)
        s.line.color.rgb = rgb(INK)
        s.line.width = Pt(1.5)
        s.shadow.inherit = False


def fit(s, width_in, cap, em=0.82):
    """Largest font size (pt) at which s fits on one line of width_in inches (Silkscreen is wide)."""
    return max(8, min(cap, 72 * width_in / (em * max(1, len(s)))))


def frame(prs, spec, strip):
    s = prs.slides.add_slide(prs.slide_layouts[10] if len(prs.slide_layouts) > 10 else prs.slide_layouts[-1])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb("BCC1F2")
    if strip:
        s.shapes.add_picture(str(strip), 0, Inches(5.38), Inches(10), Inches(0.25))
    text(s, 0.67, 0.46, 9.0, 0.18, spec.get("kicker", "").upper()[:70], 9.8, HEAD, MUTE)
    t = spec.get("title", "")
    card(s, 0.68, 0.80, 8.6, 0.45)
    text(s, 0.84, 0.87, 8.3, 0.31, t, fit(t, 8.2, 19.5), HEAD, INK, True, wrap=False)
    if spec.get("body"):
        text(s, 0.68, 1.36, 8.7, 0.22, spec["body"], 10.5)
    if spec.get("footer"):
        text(s, 0.67, 4.93, 8.9, 0.36, spec["footer"], 8, MONO, MUTE)
    if spec.get("notes"):
        s.notes_slide.notes_text_frame.text = spec["notes"]
    return s


def stat(s, x, y, w, h, st):
    card(s, x, y, w, h)
    text(s, x + 0.14, y + 0.10, w - 0.25, 0.18, st.get("label", "").upper(), 8.5, HEAD, MUTE)
    v = str(st.get("value", ""))
    text(s, x + 0.14, y + 0.30, w - 0.25, 0.42, v, fit(v, w - 0.3, 26), HEAD,
         RED if st.get("tone") == "red" else INK, True, wrap=False)
    text(s, x + 0.14, y + 0.74, w - 0.25, h - 0.80, st.get("note", ""), 9)


def picture(s, path, x, y, w, h):
    p = ROOT / path
    if not p.exists():
        text(s, x, y, w, 0.3, f"MISSING IMAGE: {path}", 12, MONO, RED)
        return
    iw, ih = Image.open(p).size
    sc = min((w - 0.16) / iw, (h - 0.16) / ih)
    pw, ph = iw * sc, ih * sc
    card(s, x, y, pw + 0.16, ph + 0.16, "FFFFFF")
    s.shapes.add_picture(str(p), Inches(x + 0.08), Inches(y + 0.08), Inches(pw), Inches(ph))


def table(s, header, rows, x, y, w, h):
    rows = [[str(c) for c in r] for r in rows][:9]
    n, m = len(rows) + 1, len(header)
    rh = min(0.34, h / n)
    t = s.shapes.add_table(n, m, Inches(x), Inches(y), Inches(w), Inches(rh * n)).table
    first = max(len(r[0]) for r in rows + [header]) if rows else 10
    fw = min(0.5, max(0.28, first / 110)) * w
    for j in range(m):
        t.columns[j].width = Inches(fw if j == 0 else (w - fw) / max(1, m - 1))
    for i, r in enumerate([header] + rows):
        t.rows[i].height = Inches(rh)
        for j in range(m):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(INK if i == 0 else CARD)
            for mm in ("margin_top", "margin_bottom"):
                setattr(c, mm, Inches(0.03))
            tf = c.text_frame
            tf.text = ""
            run = tf.paragraphs[0].add_run()
            run.text = str(r[j]) if j < len(r) else ""
            run.font.size = Pt(8.5 if i == 0 else 9)
            run.font.name = HEAD if i == 0 else BODY
            run.font.color.rgb = rgb("FFFFFF" if i == 0 else INK)


def build_slide(prs, spec, strip):
    kind = spec.get("type", "figure")
    if kind == "section":
        s = prs.slides.add_slide(prs.slide_layouts[10] if len(prs.slide_layouts) > 10 else prs.slide_layouts[-1])
        for ph in list(s.placeholders):
            ph._element.getparent().remove(ph._element)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb("1B1F45")
        text(s, 0.8, 1.6, 8.4, 0.2, spec.get("kicker", "").upper(), 10.5, HEAD, BLUE)
        t = spec.get("title", "")
        card(s, 0.8, 2.0, 8.2, 0.75)
        text(s, 1.0, 2.14, 7.9, 0.5, t, fit(t, 7.8, 28), HEAD, INK, True, wrap=False)
        if spec.get("body"):
            text(s, 0.8, 3.0, 8.3, 0.8, spec["body"], 12, BODY, "FFFFFF")
        if spec.get("notes"):
            s.notes_slide.notes_text_frame.text = spec["notes"]
        return
    s = frame(prs, spec, strip)
    top = 1.68 if spec.get("body") else 1.45
    stats = spec.get("stats") or []
    if kind == "figure":
        if stats:
            picture(s, spec.get("image", ""), 0.68, top, 5.75, 4.85 - top)
            n = min(3, len(stats))
            h = min(1.12, (4.85 - top - 0.1 * (n - 1)) / n)
            for i, st in enumerate(stats[:3]):
                stat(s, 6.62, top + i * (h + 0.1), 2.68, h, st)
        else:
            picture(s, spec.get("image", ""), 0.68, top, 8.65, 4.85 - top)
    elif kind == "stats":
        n = min(4, len(stats)) or 1
        w = (8.6 - 0.15 * (n - 1)) / n
        for i, st in enumerate(stats[:4]):
            stat(s, 0.68 + i * (w + 0.15), top + 0.1, w, 1.55, st)
        if spec.get("rows"):
            table(s, spec["header"], spec["rows"], 0.68, top + 1.9, 8.6, 4.8 - top - 1.9)
    elif kind == "table":
        if stats:
            table(s, spec["header"], spec["rows"], 0.68, top, 5.75, 4.8 - top)
            n = min(3, len(stats))
            h = min(1.12, (4.85 - top - 0.1 * (n - 1)) / n)
            for i, st in enumerate(stats[:3]):
                stat(s, 6.62, top + i * (h + 0.1), 2.68, h, st)
        else:
            table(s, spec["header"], spec["rows"], 0.68, top, 8.6, 4.8 - top)


def new_deck():
    prs = Presentation(str(TEMPLATE))
    strip = DECK / "strip.png"
    if not strip.exists():
        for sh in prs.slides[2].shapes:
            if sh.shape_type == 13 and sh.width > Inches(9):
                strip.write_bytes(sh.image.blob)
                break
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    return prs, (strip if strip.exists() else None)


def spec_files():
    out = []
    for d in SPEC_DIRS:
        out += sorted(d.glob("*.json")) if d.exists() else []
    return sorted(out, key=lambda p: p.name)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    prs, strip = new_deck()
    n = 0
    for f in spec_files():
        if only and f.stem != only:
            continue
        try:
            slides = json.loads(f.read_text())
        except Exception as e:
            print("BAD SPEC", f, e)
            continue
        for sp in slides:
            try:
                build_slide(prs, sp, strip)
                n += 1
            except Exception as e:
                print("BAD SLIDE", f.name, sp.get("title"), repr(e))
    out = DECK / ("parts/" + only + ".pptx" if only else "ALL_FINDINGS.pptx")
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(n, "slides ->", out)


if __name__ == "__main__":
    main()
