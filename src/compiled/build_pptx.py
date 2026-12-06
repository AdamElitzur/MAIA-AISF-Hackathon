"""Build ONE PowerPoint in the team deck's style from results/compiled/slides/*.json, with every curated figure appended.
    python -m src.compiled.build_pptx            -> results/compiled/deck/MAIA_results_library.pptx
    python -m src.compiled.build_pptx --check    -> only list spec problems
Template: results/compiled/deck/_template/team_deck.pptx (the team's own deck; its slides are removed, its theme, fonts and art are reused).
"""
import glob, io, json, re, sys
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "results/compiled/slides"
OUT = ROOT / "results/compiled/deck/MAIA_results_library.pptx"
TPL = ROOT / "results/compiled/deck/_template/team_deck.pptx"
ART = ROOT / "results/compiled/deck/_template/assets"
INK, CARD, MUTED, BG, CORAL, RED, CYAN, LIME, PEACH, WHITE = "1F2247", "ECEEFF", "3D4275", "BCC1F2", "FF7A59", "D9472A", "6FD6F5", "C9F25A", "FFE0D6", "FFFFFF"
HEAD, BODY, MONO = "Silkscreen", "Pixelify Sans", "JetBrains Mono"
TAG = {"headline": LIME, "backup": CYAN, "appendix": CARD, "null": PEACH, "pilot": PEACH, "failed": CORAL, "post-lock": PEACH, "figure": CARD}
LIM = {"kicker": 60, "title": 40, "lede": 150, "bullet": 115, "footer": 230}
problems = []


def rgb(h):
    return RGBColor.from_string(h)


def rect(sl, x, y, w, h, fill, line=None):
    s = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Emu(28575)
    else:
        s.line.fill.background()
    return s


def card(sl, x, y, w, h, fill=CARD):
    rect(sl, x + .04, y + .035, w, h, INK)
    return rect(sl, x, y, w, h, fill, INK)


def text(sl, x, y, w, h, paras, font=BODY, size=10.5, color=INK, bold=False, anchor="t", gap=0):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[anchor]
    if isinstance(paras, str):
        paras = [paras]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = PP_ALIGN.LEFT
        if gap and i:
            para.space_before = Pt(gap)
        r = para.add_run(); r.text = p
        r.font.name = font; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = rgb(color)
    return tb


def clip(s, n, where, field):
    s = (s or "").strip()
    if len(s) > n:
        problems.append(f"{where}: {field} {len(s)}>{n} chars")
    return s


_img_cache = {}


def fit_picture(sl, path, x, y, w, h, frame=True):
    f = ROOT / path
    if f not in _img_cache:
        im = Image.open(f)
        if im.width > 1700:  # keep the file importable: cap very large PNGs
            im = im.convert("RGB") if im.mode in ("P", "LA") else im
            im = im.resize((1700, round(im.height * 1700 / im.width)))
            b = io.BytesIO(); im.save(b, "PNG", optimize=True); _img_cache[f] = (b.getvalue(), im.width, im.height)
        else:
            _img_cache[f] = (f.read_bytes(), im.width, im.height)
    blob, iw, ih = _img_cache[f]
    pad = .06 if frame else 0
    s = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
    pw, ph = iw * s, ih * s
    if frame:
        card(sl, x, y, pw + 2 * pad, ph + 2 * pad, WHITE)
    sl.shapes.add_picture(io.BytesIO(blob), Inches(x + pad), Inches(y + pad), Inches(pw), Inches(ph))
    return pw + 2 * pad, ph + 2 * pad


class Deck:
    def __init__(self):
        self.prs = Presentation(str(TPL))
        s1, s2 = self.prs.slides[0], self.prs.slides[1]
        self.night = max((sh for sh in s1.shapes if sh.shape_type == 13), key=lambda sh: sh.width).image.blob
        self.strip = next(sh for sh in s2.shapes if sh.shape_type == 13 and sh.top > Inches(5)).image.blob
        ids = self.prs.slides._sldIdLst
        for sid in list(ids):
            self.prs.part.drop_rel(sid.rId); ids.remove(sid)
        self.blank = next(l for l in self.prs.slide_layouts if l.name == "BLANK")
        self.n = 0

    def base(self, kicker, title, status=None, dark=False):
        sl = self.prs.slides.add_slide(self.blank); self.n += 1
        if dark:
            sl.shapes.add_picture(io.BytesIO(self.night), 0, 0, self.prs.slide_width, self.prs.slide_height)
        else:
            sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(BG)
            sl.shapes.add_picture(io.BytesIO(self.strip), 0, Inches(5.38), Inches(10), Inches(.25))
        text(sl, .67, .46, 7.6, .18, kicker.upper(), HEAD, 9.8, LIME if dark else MUTED)
        size = 19.5 if len(title) <= 42 else max(13, 19.5 * 42 / len(title))
        w = min(9.2, .34 + len(title) * .205 * size / 19.5)
        card(sl, .68, .80, w, .45)
        text(sl, .84, .80, w - .2, .45, title, HEAD, size, INK, True, "m")
        if dark:  # big robot standing on the skyline, as on the team's title slide
            sl.shapes.add_picture(str(ART / "robot_big.png"), Inches(7.55), Inches(2.42), Inches(1.5), Inches(1.875))
        else:     # small mascot on the city strip; the red-faced one marks nulls and failures
            bot = "robot_sad.png" if status in ("null", "failed") else "robot_happy.png"
            sl.shapes.add_picture(str(ART / bot), Inches(9.46), Inches(4.83), Inches(.44), Inches(.55))
        if status and status in TAG:
            tw = .16 + .085 * len(status)
            rect(sl, 9.37 - tw, .42, tw, .22, TAG[status], INK)
            text(sl, 9.37 - tw + .07, .42, tw - .1, .22, status.upper(), HEAD, 7.5, INK, False, "m")
        return sl

    def stat_card(self, sl, x, y, w, st, h=1.06, big=22.5):
        card(sl, x, y, w, h, PEACH if st.get("accent") else CARD)
        bigtxt = str(st.get("big", ""))
        cap = (w - .3) * 72 / (.74 * max(len(bigtxt), 1))  # Silkscreen is wide: shrink long numbers to fit the card
        big = max(12, min(big, cap))
        text(sl, x + .16, y + .10, w - .3, .18, str(st.get("label", "")).upper(), HEAD, 9 if w < 3.2 else 10.5, MUTED)
        text(sl, x + .16, y + .29, w - .3, big / 72 + .04, bigtxt, HEAD, big, RED if st.get("accent") else INK, True)
        if st.get("sub"):
            sy = y + .29 + big * 1.18 / 72 + .03
            text(sl, x + .16, sy, w - .3, max(.15, y + h - sy - .05), str(st["sub"]), BODY, 9 if h < 1.2 else 10, INK)

    def bullets_card(self, sl, x, y, w, h, bullets, size=10.5, floor=8.5):
        def need(bs, sz):
            per = max(18, int((w - .3) * 72 / (sz * .56)))
            return sum(-(-(len(b) + 2) // per) for b in bs) * sz * 1.22 / 72 + (len(bs) - 1) * 5 / 72 + .26
        while size > floor and need(bullets, size) > h:
            size -= .5
        spill = []
        while len(bullets) > 1 and need(bullets, size) > h:
            spill.insert(0, bullets.pop())
        card(sl, x, y, w, h)
        text(sl, x + .16, y + .12, w - .3, h - .2, ["▪ " + b for b in bullets], BODY, size, INK, gap=5)
        return spill

    def add(self, sp, where):
        t = sp.get("type", "figure")
        kicker = clip(sp.get("kicker") or "", LIM["kicker"], where, "kicker")
        title = clip(sp.get("title") or "", LIM["title"], where, "title").rstrip(".")
        lede = clip(sp.get("lede") or "", LIM["lede"], where, "lede")
        bullets = [clip(str(b), LIM["bullet"], where, "bullet") for b in (sp.get("bullets") or []) if b][:5]
        stats = [st for st in (sp.get("stats") or []) if isinstance(st, dict)]
        footer = clip(sp.get("footer") or "", LIM["footer"], where, "footer")
        fig = sp.get("figure"); spill = []
        if fig and not (ROOT / fig).is_file():
            problems.append(f"{where}: missing figure {fig}"); fig = None
        if t == "section":
            sl = self.base(kicker or "SECTION", title, dark=True)
            if lede:
                text(sl, .68, 1.55, 6.6, 1.2, lede, BODY, 14, CARD)
            if bullets:
                text(sl, .68, 2.5, 6.6, 2.2, ["▪ " + b for b in bullets], BODY, 11, CARD, gap=5)
        else:
            sl = self.base(kicker, title, sp.get("status"))
            top = 1.42
            if lede:
                text(sl, .68, 1.37, 8.7, .36, lede, BODY, 10.5, INK); top = 1.80 if len(lede) > 105 else 1.66
            bot = 4.84
            if footer:
                text(sl, .67, 4.95, 8.75, .36, footer, MONO, 8, MUTED)
            if t == "figure" and fig:
                side = bool(stats or bullets)
                fw, fh = fit_picture(sl, fig, .68, top, 5.62 if side else 8.7, bot - top)
                if side:
                    x = 6.46; w = 9.38 - x; y = top
                    stats = stats[: (2 if bullets else 3)]
                    sh = (1.06 if len(stats) < 3 else .98) if not bullets else .9
                    for st in stats:
                        self.stat_card(sl, x, y, w, st, sh, 22.5 if not bullets else 19); y += sh + .11
                    if bullets and bot - y > .5:
                        spill = self.bullets_card(sl, x, y, w, bot - y, bullets, 9.5, 8)
            else:
                y = top
                if stats:
                    stats = stats[:4]; n = len(stats); gap = .2
                    w = (8.7 - gap * (n - 1)) / n
                    for i, st in enumerate(stats):
                        self.stat_card(sl, .68 + i * (w + gap), y, w, st, 1.28, {1: 33, 2: 33, 3: 26, 4: 20}[n])
                    y += 1.28 + .2
                if bullets and bot - y > .6:
                    spill = self.bullets_card(sl, .68, y, 8.7, min(bot - y, .35 + .42 * len(bullets) + .2 * sum(len(b) > 95 for b in bullets)), bullets, 12, 9.5)
        notes = (sp.get("notes") or "") + ((" More: " + " ".join(spill)) if spill else "")
        if notes.strip():
            sl.notes_slide.notes_text_frame.text = notes.strip()
        return sl


def load_specs():
    out = []
    for f in sorted(glob.glob(str(SPECS / "*.json"))):
        try:
            d = json.load(open(f))
        except Exception as e:
            problems.append(f"{Path(f).name}: invalid JSON ({e})"); continue
        out.append((d.get("order", 999), Path(f).name, d))
    return sorted(out, key=lambda x: (x[0], x[1]))


def figure_library():
    """Every curated figure (FIGURES/README.md manifest) as one slide each: section, caption, source."""
    from src.compiled import collect_figures as cf
    used, seen = set(), set()
    for _, _, d in load_specs():
        used |= {s.get("figure") for s in (d.get("slides") or []) if isinstance(s, dict) and s.get("figure")}
    rows = []
    for sec, src, cap in cf.M:
        if src in seen or not (ROOT / src).is_file():
            continue
        seen.add(src); rows.append((sec, src, cap, src in used))
    return rows


def main():
    check = "--check" in sys.argv
    deck = Deck()
    specs = load_specs()
    total = 0
    deck.add({"type": "section", "kicker": "MAIA × AISF HACKATHON · RESULTS LIBRARY", "title": "Every experiment, finding, figure",
              "lede": "Import any slide into the final deck. Most surprising results first, then every experiment by theme, then every figure.",
              "bullets": ["Tag at top right: headline, backup, appendix, null, pilot, failed, post-lock.", "Footer: route, cohort, n and source file for every number.", "Speaker notes on every result slide."],
              "notes": "Built by python -m src.compiled.build_pptx from results/compiled/slides/*.json. Sources are in each slide's footer."}, "cover")
    for _, name, d in specs:
        for i, sp in enumerate(d.get("slides") or [], 1):
            try:
                deck.add(sp, f"{name}#{i}"); total += 1
            except Exception as e:
                problems.append(f"{name}#{i}: build error {e!r}")
    lib = figure_library()
    extra = [r for r in lib if not r[3]]
    deck.add({"type": "section", "kicker": "FIGURE LIBRARY", "title": "Every other figure",
              "lede": f"{len(extra)} figures not already used on a slide above, one per slide, with caption and source path. All {len(lib)} curated figures are in FIGURES/."}, "figlib")
    from src.compiled import collect_figures as cf
    for sec, src, cap, _ in extra:
        stem = re.sub(r"^(fig\d*[a-z]?_|f\d[a-z]_|\d+_)", "", Path(src).stem).replace("_", " ").strip().capitalize()
        folder = Path(src).parent.name
        title = (stem if stem.lower() not in ("fig", "figure", "paired", "accuracy") else folder.replace("_", " ").capitalize())[:40]
        deck.add({"type": "figure", "kicker": cf.TITLES.get(sec, sec)[:60], "title": title, "figure": src,
                  "footer": (cap + " Source: " + src)[:230], "status": "figure"}, f"figlib:{src}")
    for p in problems:
        print("PROBLEM", p)
    print(f"{len(specs)} spec files, {total} result slides, {len(extra)} figure-library slides, {deck.n} slides in all, {len(problems)} problems")
    if not check:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        deck.prs.save(str(OUT)); print("wrote", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
