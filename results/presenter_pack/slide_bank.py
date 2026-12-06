#!/usr/bin/env python3
"""Build results/presenter_pack/slide_bank.pptx: every finding, figure and experiment as importable slides.

Styled after the team deck (lavender BCC1F2, navy 1F2247 cards with an offset shadow, Pixelify Sans titles,
Silkscreen labels, JetBrains Mono footers). Slides use only the template's BLANK layout plus drawn shapes, so
they survive PowerPoint "Reuse slides" / copy-paste into the final deck unchanged.

    python3 results/presenter_pack/slide_bank.py --template path/to/MAIA_AISF_Hackathon_Slides.pptx

Inputs (all on main):
  results/presenter_pack/slide_bank_parts/*.json   finding slides, schema in SCHEMA.md (tab files win over ui_* drafts)
  results/final/all_experiments.csv                catalogue appendix
  src/loops/dashboard.py                           figure list, captions, DOC_FINDINGS, CAVEATS (section 11)
  collab/log/*finding*                             board findings appendix
"""
import argparse, copy, csv, importlib.util, io, json, re, sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
PARTS = ROOT / "results/presenter_pack/slide_bank_parts"
OUT = ROOT / "results/presenter_pack/slide_bank.pptx"
BG, NAVY, MUTED, CARD, CORAL, PINK, CYAN = "BCC1F2", "1F2247", "3D4275", "ECEEFF", "D9472A", "FFE0D6", "5BC8E8"
TITLE_F, LABEL_F, MONO_F, BODY_F = "Pixelify Sans", "Silkscreen", "JetBrains Mono", "Calibri"
AREAS = ["Control levers", "Necessity: is the written chain needed?", "Headline: a false last step is followed",
         "Where the answer lives in the text", "Repair: letting the model keep going",
         "Monitorability: what a CoT monitor would see", "Inkling loop passes and writer vs reader",
         "Scope: where it holds and where it does not", "Methods, data, rigor and what did not work"]


# Shown first, most surprising first (exact slide titles from the parts; each is moved here, not duplicated).
SURPRISE = ["Same text, nine readers, most follow", "Swap the context, the answer moves", "A half-written chain is harder than a fresh question",
            "Asked to write less, both stay at 100% for k=5-8", "Same partial text: 57/80 vs 31/80", "Three passes double the silent look-up capacity",
            "One swapped fact flips the sandbag decision", "Four evasion tricks leave hidden reasoning readable", "Names are pointers, not meaning",
            "The k=7 spike is about where the false step lands", "Fact swap: written conclusion wins", "The cliff starts within a few words",
            "A keyword monitor breaks in Spanish", "Right answer, false line unretracted", "Text is the pointer, context the value",
            "MuSiQue: no foil; CoT hurts at k=4"]


def rgb(h):
    return RGBColor.from_string(h)


def dash():
    spec = importlib.util.spec_from_file_location("dashboard", ROOT / "src/loops/dashboard.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- drawing primitives
class Deck:
    def __init__(self, template):
        self.p = Presentation(template)
        lst = self.p.slides._sldIdLst
        for sid in list(lst):  # drop the template's own slides; keep its masters, layouts and theme
            self.p.part.drop_rel(sid.rId)
            lst.remove(sid)
        self.blank = next(l for l in self.p.slide_layouts if l.name == "BLANK")
        self.strip = None
        t = Presentation(template)
        for sh in t.slides[3].shapes:  # the pixel ground strip along the bottom of content slides
            if sh.shape_type == 13 and sh.top > Inches(5.2):
                self.strip = sh.image.blob
        import zipfile
        z = zipfile.ZipFile(template)
        media = lambda n: z.read(f"ppt/media/{n}") if f"ppt/media/{n}" in z.namelist() else None
        self.city, self.city2 = media("image1.png"), media("image7.png")       # pixel night cityscapes
        self.robot, self.robot_b, self.robot_sad = media("image2.png"), media("image4.png"), media("image6.png")
        self.robot_s = media("image8.png")
        self.n = 0

    def img(self, s, blob, x, y, h):
        if blob:
            s.shapes.add_picture(io.BytesIO(blob), Inches(x), Inches(y), height=Inches(h))

    def robot_for(self, s, status):
        sad = (status or "").lower() in ("null", "failed", "excluded", "stale", "not run")
        self.img(s, self.robot_sad if sad else self.robot_b, 9.38, 4.66, 0.62)

    def slide(self, dark=False, notes=""):
        s = self.p.slides.add_slide(self.blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(NAVY if dark else BG)
        if dark and (self.city2 or self.city):
            s.shapes.add_picture(io.BytesIO(self.city2 or self.city), 0, 0, Inches(10), Inches(5.625))
        if self.strip and not dark:
            s.shapes.add_picture(io.BytesIO(self.strip), 0, Inches(5.38), Inches(10), Inches(0.25))
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        self.n += 1
        return s

    @staticmethod
    def text(s, x, y, w, h, runs, size=10.5, font=BODY_F, color=NAVY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, wrap=True):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = wrap
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        paras = runs if isinstance(runs, list) else [runs]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            if i:
                p.space_before = Pt(4)
            r = p.add_run()
            r.text = str(para)
            f = r.font
            f.size, f.name, f.bold = Pt(size), font, bold
            f.color.rgb = rgb(color)
        return tb

    @staticmethod
    def card(s, x, y, w, h, fill=CARD):
        sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.04), Inches(y + 0.04), Inches(w + 0.03), Inches(h + 0.03))
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(NAVY); sh.line.fill.background(); sh.shadow.inherit = False
        c = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        c.fill.solid(); c.fill.fore_color.rgb = rgb(fill); c.line.color.rgb = rgb(NAVY); c.line.width = Pt(2.25); c.shadow.inherit = False
        return c

    def header(self, s, kicker, title):
        self.text(s, 0.67, 0.46, 8.7, 0.2, kicker.upper()[:70], size=9, font=LABEL_F, color=MUTED)
        w = min(8.66, 0.45 + 0.155 * len(title))
        self.card(s, 0.68, 0.80, w, 0.45)
        self.text(s, 0.84, 0.86, w - 0.25, 0.33, title, size=18 if len(title) < 52 else 15, font=TITLE_F, anchor=MSO_ANCHOR.MIDDLE)

    def footer(self, s, line):
        self.text(s, 0.67, 4.96, 8.55, 0.34, line[:300], size=8, font=MONO_F, color=MUTED)

    @staticmethod
    def fit(path, bw, bh):
        with Image.open(path) as im:
            w, h = im.size
        r = min(bw / w, bh / h)
        return w * r, h * r

    def picture(self, s, path, x, y, bw, bh, frame=True):
        p = ROOT / path
        w, h = self.fit(p, bw, bh)
        ox, oy = x + (bw - w) / 2, y + (bh - h) / 2
        if frame:
            self.card(s, ox - 0.06, oy - 0.06, w + 0.12, h + 0.12, fill="FFFFFF")
        s.shapes.add_picture(self.shrink(p), Inches(ox), Inches(oy), Inches(w), Inches(h))

    _cache = {}

    def shrink(self, p):  # cap figures at 1800 px wide to keep the deck small; same bytes reused across slides
        if p not in self._cache:
            data = p.read_bytes()
            if p.suffix.lower() == ".png":
                with Image.open(p) as im:
                    if im.width > 1800:
                        im = im.convert("RGBA") if im.mode in ("P", "LA") else im
                        im.thumbnail((1800, 1800))
                        buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); data = buf.getvalue()
            self._cache[p] = data
        return io.BytesIO(self._cache[p])


# ---------------------------------------------------------------- slide types
def finding(d, f, idx, total):
    s = d.slide(notes=f.get("notes", ""))
    d.robot_for(s, f.get("status"))
    d.header(s, f"{(f.get('kicker') or f.get('area', ''))[:52]} · {idx}/{total}", f["title"])
    if f.get("table_header") and f.get("table_rows"):
        d.text(s, 0.68, 1.40, 8.64, 0.45, f["takeaway"], size=10.5)
        hdr, rows_ = f["table_header"][:6], [r[:6] for r in f["table_rows"][:9]]
        t = s.shapes.add_table(len(rows_) + 1, len(hdr), Inches(0.68), Inches(1.92), Inches(8.64), Inches(0.25 * (len(rows_) + 1))).table
        for r, vals in enumerate([hdr] + rows_):
            for c, v in enumerate(vals):
                cell = t.cell(r, c); cell.fill.solid(); cell.fill.fore_color.rgb = rgb(NAVY if r == 0 else (CARD if r % 2 else "FFFFFF"))
                cell.margin_top = cell.margin_bottom = Inches(0.02)
                run = cell.text_frame.paragraphs[0].add_run(); run.text = str(v)
                run.font.size = Pt(9); run.font.name = LABEL_F if r == 0 else BODY_F; run.font.color.rgb = rgb("FFFFFF" if r == 0 else NAVY)
        d.footer(s, f.get("footer_line") or f" · ".join(x for x in [f"route: {f.get('route', '?')}", f"status: {f.get('status', '?')}", f"source: {f.get('source', '')}"] if x))
        return
    stats = [x for x in (f.get("stats") or []) if x.get("value")][:3]
    fig = f.get("figure")
    fig = fig if fig and (ROOT / fig).is_file() and fig.lower().endswith((".png", ".jpg", ".jpeg")) else None
    if fig:
        d.picture(s, fig, 0.74, 1.46, 5.1, 2.62)
        y = 1.42
        for st in stats:
            d.card(s, 6.14, y, 3.18, 0.90)
            d.text(s, 6.30, y + 0.09, 2.9, 0.18, st.get("label", "").upper()[:40], size=8, font=LABEL_F, color=MUTED)
            d.text(s, 6.30, y + 0.28, 2.9, 0.4, st["value"], size=21 if len(st["value"]) < 12 else 14, font=TITLE_F, color=CORAL)
            if st.get("sub"):
                d.text(s, 6.30, y + 0.66, 2.9, 0.2, st["sub"][:52], size=8, color=MUTED)
            y += 1.06
        body_y, body_w = (y + 0.02, 3.18) if len(stats) < 3 else (4.2, 8.6)
        if len(stats) < 3:
            d.text(s, 6.16, body_y, body_w, 4.75 - body_y, [f["takeaway"]] + [f"· {b}" for b in (f.get("bullets") or [])[:2]], size=10)
        else:
            d.text(s, 0.68, 4.22, 5.25, 0.55, f["takeaway"], size=9.5)
    else:
        n = max(len(stats), 1)
        w = (8.64 - 0.3 * (n - 1)) / n
        for i, st in enumerate(stats):
            x = 0.68 + i * (w + 0.3)
            d.card(s, x, 1.42, w, 1.15)
            d.text(s, x + 0.16, 1.54, w - 0.3, 0.2, st.get("label", "").upper()[:48], size=8.5, font=LABEL_F, color=MUTED)
            d.text(s, x + 0.16, 1.82, w - 0.3, 0.6, st["value"], size=28 if len(st["value"]) < 10 else 18, font=TITLE_F, color=CORAL)
        y = 2.80 if stats else 1.42
        d.card(s, 0.68, y, 8.64, 4.70 - y, fill=PINK if f.get("status") in ("null", "failed", "excluded", "stale") else CARD)
        d.text(s, 0.86, y + 0.16, 8.3, 4.40 - y, [f["takeaway"]] + [f"· {b}" for b in (f.get("bullets") or [])[:4]], size=13 if y > 2 else 14)
    if f.get("caveat"):
        d.text(s, 0.68, 4.72, 8.64, 0.2, f"Caveat: {f['caveat']}", size=8, color=CORAL)
    d.footer(s, f.get("footer_line") or " · ".join(x for x in [f"route: {f.get('route', '?')}", f.get("models", ""), f.get("cohort", ""), f"status: {f.get('status', '?')}",
                                       f"owner: {f.get('owner', '?')}", f"source: {f.get('source', '')}"] if x))


def divider(d, num, title, items):
    s = d.slide(dark=True)
    d.img(s, d.robot_s, 8.85, 4.45, 0.85)
    d.text(s, 0.67, 0.6, 8.6, 0.25, f"SECTION {num}", size=10, font=LABEL_F, color="BCC1F2")
    d.card(s, 0.68, 0.98, 8.64, 0.8)
    d.text(s, 0.86, 1.08, 8.3, 0.6, title, size=24 if len(title) < 45 else 19, font=TITLE_F, anchor=MSO_ANCHOR.MIDDLE)
    cols = [items[i::2] for i in range(2)] if len(items) > 8 else [items]
    for c, col in enumerate(cols):
        d.text(s, 0.70 + c * 4.35, 2.05, 4.2, 2.1, [f"{t}"[:58] for t in col[:8]] + ([f"+ {len(col) - 8} more"] if len(col) > 8 else []),
               size=9.5, color="ECEEFF")


def figure_slide(d, path, caption, owner, folder, idx, total):
    s = d.slide(notes=caption)
    d.robot_for(s, "final")
    d.header(s, f"Figure {idx}/{total} · {owner} · {folder.replace('results/', '')}", fig_title(path, caption))
    d.picture(s, path, 0.74, 1.44, 8.52, 2.85)
    d.text(s, 0.68, 4.42, 8.64, 0.5, caption[:320] or "(no caption on file; see the folder README)", size=9.5)
    d.footer(s, f"source: {path}")


def fig_title(path, caption):
    c = re.sub(r"^(Extensions|Surge|Slide \w+|Headline|[\w ]{1,25}):\s*", "", caption or "").strip()
    c = re.split(r"(?<=[a-z0-9%)])[.;(]\s", c)[0].strip(" .")
    if 12 <= len(c) <= 62:
        return c[0].upper() + c[1:]
    parts = [x for x in path.split("/")[:-1] if x not in ("results", "injection", "analysis", "figs", "extensions", "text_route", "surge")]
    stem = re.sub(r"^fig_?|^\d+_", "", Path(path).stem).replace("_", " ")
    return (" · ".join(parts[-1:] + [stem]))[:62].capitalize()


def table_slides(d, kicker, title, header, rows, widths, per=7, size=7.5):
    for i in range(0, len(rows), per):
        chunk = rows[i:i + per]
        s = d.slide()
        d.header(s, f"{kicker} · {i // per + 1}/{(len(rows) + per - 1) // per}", title)
        t = s.shapes.add_table(len(chunk) + 1, len(header), Inches(0.68), Inches(1.42), Inches(8.64), Inches(0.3)).table
        for j, w in enumerate(widths):
            t.columns[j].width = Inches(w)
        for r, vals in enumerate([header] + chunk):
            for c, v in enumerate(vals):
                cell = t.cell(r, c)
                cell.fill.solid(); cell.fill.fore_color.rgb = rgb(NAVY if r == 0 else (CARD if r % 2 else "FFFFFF"))
                cell.margin_left = cell.margin_right = Inches(0.05); cell.margin_top = cell.margin_bottom = Inches(0.02)
                tf = cell.text_frame; tf.word_wrap = True
                p = tf.paragraphs[0]; run = p.add_run(); run.text = str(v)[:260]
                run.font.size = Pt(size); run.font.name = LABEL_F if r == 0 else BODY_F
                run.font.color.rgb = rgb("FFFFFF" if r == 0 else NAVY)


# ---------------------------------------------------------------- build
SPEC_DIRS = [ROOT / "results/compiled/slides", ROOT / "results/deck/specs"]


def adapt(x, area=None, owner=None):
    """Map the tab A / tab e4 spec schema (lede, stats.big/sub, footer, type) onto this builder's fields."""
    y = dict(x)
    y["takeaway"] = x.get("takeaway") or x.get("lede") or ""
    y["stats"] = [{"value": st.get("value") or st.get("big") or "", "label": st.get("label", ""), "sub": st.get("sub", "")} for st in x.get("stats") or []]
    y["area"] = x.get("area") or area or ""
    y["owner"] = x.get("owner") or owner or ""
    if x.get("footer") and not x.get("source"):
        y["footer_line"] = x["footer"]
        m = re.search(r"(results/[\w./-]+|writeup/[\w./-]+)", x["footer"])
        y["source"] = m.group(1) if m else ""
    return y


def load_parts():
    """Tab files (tab_*.json in slide_bank_parts, results/compiled/slides, results/deck/specs) win; ui_* drafts fill gaps."""
    tab, ui = [], []
    files = sorted(PARTS.glob("*.json")) + [f for d in SPEC_DIRS if d.is_dir() for f in sorted(d.glob("*.json")) if "_ui_" not in f.name]
    for f in files:
        try:
            data = json.loads(f.read_text())
        except Exception as e:
            print(f"skip {f}: {e}", file=sys.stderr); continue
        area, owner = (data.get("section"), data.get("owner")) if isinstance(data, dict) else (None, None)
        for x in data if isinstance(data, list) else data.get("slides", []):
            if not x.get("title") or x.get("type") == "section":
                continue
            x = adapt(x, area, owner)
            x["_file"] = str(f.relative_to(ROOT))
            (ui if f.name.startswith("ui_") else tab).append(x)
    seen, uniq = set(), []
    for x in tab:  # same slide copied into several tabs' specs: keep the first (tab_b, then compiled/slides, then deck/specs)
        key = re.sub(r"\W+", " ", x["title"].lower()).strip()
        if key not in seen:
            seen.add(key); uniq.append(x)
    tab = uniq
    taken_ids = {i for x in tab for i in x.get("catalogue_ids") or []}
    taken_paths = {p for x in tab for p in (x.get("figure"), x.get("source")) if p}
    def dup(x):
        ids = set(x.get("catalogue_ids") or [])
        return (ids and ids <= taken_ids) or (x.get("figure") and x["figure"] in taken_paths)
    kept = [x for x in ui if not dup(x)]
    print(f"parts: {len(tab)} tab slides, {len(kept)}/{len(ui)} draft slides kept", file=sys.stderr)
    return tab + kept


def area_of(x):
    a = (x.get("area") or "").lower()
    for i, name in enumerate(AREAS):
        if a and (name.split(":")[0].lower() in a or a in name.lower()):
            return i
    keys = ["control|lever|round 9|sb_", "necess", "headline|last step|locality", "where|cliff|text", "repair|continu", "monitor", "loop|inkling|writer",
            "scope|musique|closed|arith", "method|data|rigor|did not"]
    for i, k in enumerate(keys):
        if re.search(k, a):
            return i
    return len(AREAS) - 1


def build(template):
    m = dash()
    d = Deck(template)
    parts = load_parts()
    files = m.tracked()
    rows = list(csv.DictReader(open(ROOT / "results/final/all_experiments.csv")))

    # cover
    s = d.slide(dark=True)
    d.text(s, 0.67, 0.55, 8.6, 0.25, "MAIA × AISF HACKATHON · SLIDE BANK", size=10, font=LABEL_F, color="BCC1F2")
    d.card(s, 0.68, 0.95, 6.2, 1.45)
    d.text(s, 0.86, 1.05, 5.9, 1.25, ["Every finding, figure", "and experiment"], size=26, font=TITLE_F, anchor=MSO_ANCHOR.MIDDLE)
    d.img(s, d.robot, 7.6, 0.9, 1.6)
    covered = {i for x in parts for i in x.get("catalogue_ids") or []}
    d.text(s, 0.70, 2.7, 8.6, 1.6, [f"{len(parts)} finding slides · {len(rows)} catalogued experiments ({len(covered & {r['id'] for r in rows})} with their own slide) · every distinct figure on main",
                                   "Copy any slide into the final deck: each uses only the BLANK layout and drawn shapes.",
                                   "Text route = OpenRouter prefill; exact = native token replay. Routes are never pooled. Numbers follow results/final/CORRECTIONS.md.",
                                   "Adam · Alan · Arjun · Francesco · Milly"], size=11, color="ECEEFF")

    # every catalogue row without its own slide gets one built from the catalogue entry
    covered_ids = {i for x in parts for i in x.get("catalogue_ids") or []}
    extra = [row_slide(r) for r in rows if r["id"] not in covered_ids]
    # most surprising first
    top = [next(x for x in parts if x["title"] == t) for t in SURPRISE if any(x["title"] == t for x in parts)]
    rest = [x for x in parts if x not in top]
    total = len(parts) + len(extra)
    k = 0
    divider(d, "★", "The most surprising results", [x["title"] for x in top])
    for x in top:
        k += 1
        finding(d, dict(x, kicker="SURPRISE " + str(k) + " · " + (x.get("kicker") or "")), k, total)
    parts = rest
    # findings, by area
    by = {}
    for x in parts:
        by.setdefault(area_of(x), []).append(x)
    for ai, name in enumerate(AREAS):
        items = by.get(ai, [])
        if not items:
            continue
        divider(d, ai + 1, name, [x["title"] for x in items])
        for x in items:
            k += 1
            finding(d, x, k, total)

    if extra:
        divider(d, len(AREAS) + 1, "More catalogued experiments", [x["title"] for x in extra])
        for x in extra:
            k += 1
            finding(d, x, k, total)

    # caveats and doc-only findings (dashboard section 11)
    divider(d, len(AREAS) + 1, "Caveats and findings stated only in the write-ups", [c[:90] for c in m.CAVEATS])
    s = d.slide()
    d.header(s, "Caveats that apply across slides", "Read these before quoting a number")
    d.card(s, 0.68, 1.42, 8.64, 3.3)
    d.text(s, 0.86, 1.55, 8.3, 3.1, [re.sub("<[^>]+>", "", c) for c in m.CAVEATS], size=10)
    d.footer(s, "source: results/final/CORRECTIONS.md · src/loops/dashboard.py section 11")
    table_slides(d, "Write-up findings", "Findings stated in the written reports", ["source", "route", "finding", "figure or folder"],
                 [[a, r, b, c] for a, b, c, r in m.DOC_FINDINGS], [1.25, 0.9, 4.6, 1.89], per=4, size=9)

    # every figure
    figs, seen = [], set()
    for path in sorted(files, key=lambda p: (p.startswith("FIGURES/"), p)):
        if not path.endswith(".png") or not path.startswith(("results/", "writeup/", "FIGURES/")) or "/pixel_deck/" in path:
            continue
        if files[path] in seen:
            continue
        seen.add(files[path]); figs.append(path)
    cap = caption_index(m, rows)
    folders = {}
    for p in figs:
        folders.setdefault(re.sub(r"/(analysis|figs?|plots?)$", "", p.rsplit("/", 1)[0]), []).append(p)
    order = sorted(folders, key=lambda f: (m.owner_of(f), f))
    divider(d, len(AREAS) + 2, f"Every figure ({len(figs)})", [f"{m.owner_of(f)} · {f} ({len(folders[f])})" for f in order])
    i = 0
    for f in order:
        blurb = m.folder_blurb(f)[0]
        for p in folders[f]:
            i += 1
            figure_slide(d, p, cap.get(p) or blurb, m.owner_of(f), f, i, len(figs))

    # catalogue appendix
    divider(d, len(AREAS) + 3, f"Experiment catalogue ({len(rows)})", ["One row per experiment from results/final/all_experiments.csv",
            "Status: final backs a claim; partial, pilot, null, stale, excluded, failed are listed so nothing is hidden"])
    table_slides(d, "Catalogue", "Every experiment", ["id", "status", "owner", "experiment", "result", "n"],
                 [[r["id"], r["status"], r["owner"].split(" (")[0], r["experiment"], r["result"], r["n"]] for r in rows],
                 [0.95, 0.6, 0.8, 2.0, 3.39, 0.9], per=5, size=8)

    # board findings appendix
    notes = sorted(p for p in files if p.startswith("collab/log/") and "finding" in p)
    nt = []
    for p in notes:
        title = next((l.lstrip("# ").replace("finding:", "").strip() for l in (ROOT / p).read_text(errors="ignore").splitlines() if l.startswith("#")), p)
        name = p.split("/")[-1]
        nt.append([f"{name[9:11]}:{name[11:13]}Z", name.split("-finding")[0][16:], title])
    table_slides(d, "Board findings", f"Every finding posted on the team board ({len(nt)})", ["time", "who", "finding (some later corrected)"],
                 nt, [0.7, 1.4, 6.54], per=10, size=9)

    d.p.save(OUT)
    print(f"{OUT.relative_to(ROOT)}: {d.n} slides ({len(parts)} findings, {len(figs)} figures, {len(rows)} catalogue rows, {len(nt)} board findings)")


def row_slide(r):
    figs = [f for f in (r.get("figure") or "").replace(";", " ").split() if (ROOT / f).is_file() and f.endswith(".png")]
    title = re.sub(r"^[\w./ -]+?:\s*", "", r["experiment"]).strip() or r["experiment"]
    if len(title) < 14 and r.get("question"):
        title = r["question"].rstrip("?")
    title = title[0].upper() + title[1:]
    return {"id": r["id"], "kicker": f"CATALOGUE · {r['id']}", "title": title[:70], "takeaway": r["result"][:400],
            "bullets": [b for b in [r.get("question"), f"control: {r['control']}" if r.get("control") else "", f"CI: {r['ci']}" if r.get("ci") else ""] if b],
            "figure": figs[0] if figs else None, "route": r.get("route"), "models": r.get("models"), "cohort": f"{r.get('cohort')}; n: {r.get('n')}",
            "status": r.get("status"), "owner": r.get("owner", "").split(" (")[0], "source": r.get("path"), "catalogue_ids": [r["id"]],
            "notes": f"{r['experiment']}. {r['result']} Notes: {r.get('notes', '')}"}


def caption_index(m, rows):
    cap = {}
    readme = ROOT / "FIGURES/README.md"
    if readme.is_file():
        cur, buf = None, []
        for line in readme.read_text(errors="ignore").splitlines() + ["### end"]:
            if line.startswith("### "):
                cur, buf = line, []
            elif cur and line.startswith("Source:") and "`" in line:
                cap[line.split("`")[1]] = " ".join(buf).strip()
            elif cur and line.strip() and not line.startswith("!["):
                buf.append(line.strip())
    for r in rows:
        for f in (r.get("figure") or "").replace(";", " ").split():
            cap.setdefault(f, f"{r['experiment']}: {r['result']}")
    return cap


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default=str(ROOT / "results/presenter_pack/template.pptx"))
    build(ap.parse_args().template)
