#!/usr/bin/env python3
"""Generate the pixel deck: project/deck.json, project/deck.css, project/slides/*.html,
plus preview/<id>.html pages (fragments shown) for headless PNG rendering."""
import json, os, pathlib

ROOT = pathlib.Path(__file__).parent
P = ROOT / "project"; S = P / "slides"; PV = ROOT / "preview"
for d in (S, PV): d.mkdir(parents=True, exist_ok=True)

FONTS = "https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&family=Pixelify+Sans:wght@400..700&family=JetBrains+Mono:wght@400;600&display=swap"
INK, NIGHT, BG, PAPER = "#1F2247", "#262A57", "#BCC1F2", "#ECEEFF"
CYAN, LIME, CORAL, SOFT = "#6FD6F5", "#C9F25A", "#FF7A59", "#3D4275"

# ---------------------------------------------------------------- sprites
ROBOT = [
    ".......aa.......",
    ".......KK.......",
    ".......KK.......",
    "..KKKKKKKKKKKK..",
    "..KGGGGGGGGGGK..",
    "..KGSSSSSSSSGK..",
    "..KGSSSSSSSSGK..",
    "..KGSSSSSSSSGK..",
    "..KGSSSSSSSSGK..",
    "..KGSSSSSSSSGK..",
    "..KGGGGGGGGGGK..",
    "..KKKKKKKKKKKK..",
    "....KKKKKKKK....",
    ".KK.KGGGGGGK.KK.",
    ".KG.KGSSSSGK.GK.",
    ".KG.KGGGGGGK.GK.",
    "....KKKKKKKK....",
    ".....KK..KK.....",
    ".....KG..GK.....",
    "....KKK..KKK....",
]
PAL = {"K": INK, "G": "#C9CDE8", "S": "#23264A", "a": LIME}
FACES = {
    "happy": [(6, 6, "c"), (5, 7, "c"), (7, 7, "c"), (9, 6, "c"), (8, 7, "c"), (10, 7, "c"),
              (6, 8, "c"), (9, 8, "c"), (7, 9, "c"), (8, 9, "c")],
    "dizzy": [(5, 5, "o"), (7, 5, "o"), (6, 6, "o"), (5, 7, "o"), (7, 7, "o"),
              (8, 5, "o"), (10, 5, "o"), (9, 6, "o"), (8, 7, "o"), (10, 7, "o"),
              (6, 9, "o"), (7, 9, "o"), (8, 9, "o"), (9, 9, "o")],
    "think": [(6, 6, "c"), (9, 6, "c"), (6, 7, "c"), (9, 7, "c"), (7, 9, "c"), (8, 9, "c"), (9, 9, "c")],
}
FC = {"c": CYAN, "o": CORAL}
CHEST = [(6, 14, CYAN), (7, 14, CORAL), (8, 14, LIME), (9, 14, "#7BE08A")]


def robot(mood="happy", s=12, label="pixel robot"):
    rects = []
    for y, row in enumerate(ROBOT):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1; continue
            x2 = x
            while x2 < len(row) and row[x2] == ch:
                x2 += 1
            rects.append(f'<rect x="{x*s}" y="{y*s}" width="{(x2-x)*s}" height="{s}" fill="{PAL[ch]}"/>')
            x = x2
    for x, y, c in FACES[mood]:
        rects.append(f'<rect x="{x*s}" y="{y*s}" width="{s}" height="{s}" fill="{FC[c]}"/>')
    for x, y, c in CHEST:
        rects.append(f'<rect x="{x*s}" y="{y*s}" width="{s}" height="{s}" fill="{c}"/>')
    w, h = 16 * s, 20 * s
    return (f'<svg aria-label="{label}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">' + "".join(rects) + "</svg>")


def floor(dark=False):
    """Dithered floor strip, full-bleed at the slide bottom (1920x48)."""
    a, b = ("#3A3F78", "#262A57") if dark else ("#A9AEE6", "#BCC1F2")
    r = [f'<rect width="1920" height="48" fill="{b}"/>']
    r.append(f'<rect y="0" width="1920" height="6" fill="{INK if not dark else "#14173A"}"/>')
    pat = (f'<defs><pattern id="d" width="12" height="12" patternUnits="userSpaceOnUse">'
           f'<rect width="6" height="6" fill="{a}"/><rect x="6" y="6" width="6" height="6" fill="{a}"/></pattern></defs>')
    r.append('<rect y="6" width="1920" height="42" fill="url(#d)"/>')
    return (f'<svg class="floor" aria-label="" width="1920" height="48" viewBox="0 0 1920 48" '
            f'shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">{pat}{"".join(r)}</svg>')


def skyline():
    """Night city backdrop for cover and closing slides (1920x1080)."""
    import random
    rnd = random.Random(7)
    r = [f'<rect width="1920" height="1080" fill="{NIGHT}"/>']
    # stars
    for _ in range(90):
        x, y = rnd.randrange(0, 1920, 6), rnd.randrange(0, 720, 6)
        r.append(f'<rect x="{x}" y="{y}" width="6" height="6" fill="#5B60A0"/>')
    x = 0
    while x < 1920:
        w = rnd.choice([96, 120, 144, 168])
        h = rnd.choice([120, 168, 216, 264, 300])
        r.append(f'<rect x="{x}" y="{1080-48-h}" width="{w}" height="{h}" fill="#30346A"/>')
        for wy in range(1080 - 48 - h + 24, 1080 - 72, 36):
            for wx in range(x + 18, x + w - 18, 30):
                if rnd.random() < 0.18:
                    c = "#E8C36A" if rnd.random() < 0.7 else CYAN
                    r.append(f'<rect x="{wx}" y="{wy}" width="12" height="12" fill="{c}"/>')
        x += w + rnd.choice([0, 12, 24])
    return (f'<svg aria-label="" width="1920" height="1080" viewBox="0 0 1920 1080" '
            f'shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">{"".join(r)}</svg>')


# ---------------------------------------------------------------- css
CSS = f"""
:root {{ --ink:{INK}; --night:{NIGHT}; --bg:{BG}; --paper:{PAPER}; --cyan:{CYAN}; --lime:{LIME}; --coral:{CORAL}; --soft:{SOFT}; }}
body {{ font-family:'Pixelify Sans', Verdana, sans-serif; color:{INK}; }}
section {{ background:{BG}; color:{INK}; padding:88px 128px 160px; box-sizing:border-box; display:flex; flex-direction:column; gap:28px; counter-increment:page; }}
section.night {{ background:{NIGHT}; color:{PAPER}; }}
.backdrop {{ position:absolute; left:0; top:0; width:1920px; height:1080px; }}
.floor {{ position:absolute; left:0; top:1032px; width:1920px; height:48px; }}
.tag {{ display:flex; align-self:flex-start; background:{PAPER}; border:6px solid {INK}; box-shadow:10px 10px 0 {INK}; padding:10px 28px; }}
.tag h2 {{ font-family:'Silkscreen', 'Courier New', monospace; font-weight:700; font-size:52px; line-height:1.15; color:{INK}; }}
.eyebrow {{ font-family:'Silkscreen', 'Courier New', monospace; font-size:26px; color:{SOFT}; letter-spacing:2px; }}
.lede {{ font-size:34px; line-height:1.3; color:{SOFT}; max-width:1500px; }}
.panel {{ background:{PAPER}; border:6px solid {INK}; box-shadow:10px 10px 0 {INK}; padding:28px 32px; display:flex; flex-direction:column; gap:12px; }}
.panel h3 {{ font-family:'Silkscreen', 'Courier New', monospace; font-weight:400; font-size:28px; color:{SOFT}; }}
.panel p {{ font-size:28px; line-height:1.3; color:{INK}; }}
.panel .big, .big {{ font-family:'Silkscreen', 'Courier New', monospace; font-weight:700; font-size:96px; line-height:1; color:{INK}; }}
.panel .big.coral, .big.coral {{ color:#D9472A; }}
.hl {{ background:{LIME}; padding:2px 10px; }}
.foot {{ position:absolute; left:128px; top:952px; width:1664px; font-family:'JetBrains Mono', 'Courier New', monospace; font-size:24px; color:{SOFT}; }}
.night .foot {{ color:#AEB3E6; }}
.row {{ display:flex; gap:40px; align-items:stretch; }}
.col {{ display:flex; flex-direction:column; gap:24px; }}
.flex1 {{ flex:1; }}
.bars {{ display:flex; flex-direction:column; gap:22px; }}
.bar {{ display:flex; align-items:center; gap:24px; }}
.bar .name {{ width:330px; font-size:30px; text-align:right; }}
.bar .track {{ flex:1; height:52px; background:{PAPER}; border:5px solid {INK}; display:flex; }}
.bar .fill {{ height:52px; background:repeating-linear-gradient(90deg, {CORAL} 0px, {CORAL} 26px, #E85E3D 26px, #E85E3D 30px); }}
.bar .fill.cy {{ background:repeating-linear-gradient(90deg, {CYAN} 0px, {CYAN} 26px, #45B9DD 26px, #45B9DD 30px); }}
.bar .val {{ width:250px; font-size:30px; font-family:'Silkscreen', 'Courier New', monospace; }}
.chip {{ color:{INK}; font-family:'Silkscreen', 'Courier New', monospace; font-size:26px; padding:8px 16px; border:5px solid {INK}; background:{PAPER}; align-self:flex-start; }}
.chip.false {{ background:{CORAL}; }}
.chip.true {{ background:{CYAN}; }}
.chip.gold {{ background:{LIME}; }}
.chain {{ display:flex; align-items:center; gap:16px; }}
.arrow {{ font-family:'Silkscreen', 'Courier New', monospace; font-size:32px; color:{SOFT}; }}
.lbl {{ width:300px; font-family:'Silkscreen', 'Courier New', monospace; font-size:24px; color:{SOFT}; }}
.waffle {{ display:grid; grid-template-columns:repeat(12, 30px); gap:6px; }}
.w {{ width:30px; height:30px; background:{PAPER}; border:4px solid {INK}; box-sizing:border-box; }}
.w.f {{ background:{CORAL}; }}
.w.g {{ background:{CYAN}; }}
.fragment {{ opacity:0; transform:translateY(24px); transition:opacity 300ms, transform 300ms; }}
.fragment.visible {{ opacity:1; transform:translateY(0px); }}
.pop {{ animation:pop 420ms steps(4) both; animation-delay:calc(var(--i) * 140ms); }}
@keyframes pop {{ from {{ opacity:0; transform:translateY(30px); }} to {{ opacity:1; transform:translateY(0px); }} }}
.bob {{ animation:bob 1400ms steps(2) infinite alternate; }}
@keyframes bob {{ from {{ transform:translateY(0px); }} to {{ transform:translateY(-12px); }} }}
.vbars {{ display:flex; align-items:flex-end; gap:56px; height:420px; border-bottom:6px solid {INK}; padding:0 24px; }}
.vgroup {{ display:flex; flex-direction:column; align-items:center; gap:8px; }}
.vcols {{ display:flex; align-items:flex-end; gap:12px; }}
.vcol {{ display:flex; flex-direction:column; align-items:center; justify-content:flex-end; gap:6px; }}
.vcol .num {{ font-family:'Silkscreen', 'Courier New', monospace; font-size:26px; }}
.vcol .vb {{ width:84px; border:5px solid {INK}; border-bottom:none; box-sizing:border-box; }}
.p1 {{ background:#D3F3FC; }} .p3 {{ background:{CYAN}; }} .p5 {{ background:#2C8FB8; }}
.xlab {{ font-size:26px; text-align:center; width:300px; }}
"""

slides = []  # (id, html)


def sec(id_, body, notes, cls="", foot=None, night=False, deco=True):
    parts = [f'<section id="{id_}" class="{cls}{" night" if night else ""}" data-transition="fade">']
    if night:
        parts.append(f'<div class="backdrop">{skyline()}</div>')
    elif deco:
        parts.append(floor())
    parts.append(body)
    if foot:
        parts.append(f'<p class="foot">{foot}</p>')
    parts.append(f"<aside>{notes}</aside>")
    parts.append("</section>")
    slides.append((id_, "\n".join(parts)))


def bar(name, pct, val, cy=False, i=0):
    return (f'<div class="bar pop" style="--i:{i}"><p class="name">{name}</p><div class="track">'
            f'<div class="fill{" cy" if cy else ""}" style="width:{pct}%"></div></div><p class="val">{val}</p></div>')


# 1 ── cover
sec("cover", f"""
<div style="position:absolute; left:128px; top:150px; width:1100px; display:flex; flex-direction:column; gap:32px">
<p class="eyebrow" style="color:{LIME}">MAIA × AISF HACKATHON · SECTION B</p>
<div class="tag"><h2 style="font-size:76px">Models read<br>the last thing<br>they wrote</h2></div>
<p style="font-size:36px; line-height:1.3; color:{PAPER}; width:1000px">We edit chain-of-thought on puzzles with a known answer, then watch where the answer goes.</p>
<p style="font-family:'Silkscreen','Courier New',monospace; font-size:28px; color:{CYAN}">Adam · Alan · Arjun · Francesco · Milly</p>
</div>
<div style="position:absolute; left:1300px; top:250px; width:520px; display:flex; flex-direction:column; align-items:center; gap:24px">
<div class="panel" style="width:460px; box-sizing:border-box"><p style="font-size:28px">…Kelpel → Nepata → Ymhuia, so the answer is <span class="hl">Firenmiish</span>.</p></div>
<div class="bob">{robot("happy", 18, "pixel robot writing its reasoning")}</div>
</div>
""", "Hook: every reasoning model writes a chain of thought before it answers. We asked how much of that written text the answer actually depends on, and which part. One-line answer: the last thing it wrote.", night=True)

# 2 ── setup
sec("setup", f"""
<p class="eyebrow">THE TEST</p>
<div class="tag"><h2>A puzzle with a known path</h2></div>
<div class="row" style="gap:48px">
<div class="panel" style="width:640px; box-sizing:border-box">
<h3>FACTS IN THE PROMPT (12, SHUFFLED)</h3>
<p>Kelpel was born in Nepata.</p>
<p>Nepata is in the country of Ymhuia.</p>
<p>The language of Ymhuia is Firenmiish.</p>
<p>Cosupa is in Ymneia, which speaks Fiwexish.</p>
<p style="color:{SOFT}">Q: What language is spoken where Kelpel was born?</p>
</div>
<div class="col flex1" style="gap:30px; justify-content:center">
<div class="chain"><p class="lbl">MODEL WRITES</p><p class="chip">Kelpel</p><p class="arrow">→</p><p class="chip">Nepata</p><p class="arrow">→</p><p class="chip true">Ymhuia</p></div>
<div class="chain fragment"><p class="lbl">WE EDIT THE LAST STEP</p><p class="chip">Kelpel</p><p class="arrow">→</p><p class="chip">Nepata</p><p class="arrow">→</p><p class="chip false">Ymneia ✎</p></div>
<div class="chain fragment"><p class="lbl">FORCED ANSWER</p><p class="chip false">D) Fiwexish: the decoy</p></div>
<div class="chain fragment"><p class="lbl">OR ANY EARLIER STEP</p><p class="chip gold">A) Firenmiish: still right</p></div>
</div>
</div>
""", "Fictional multi-hop lookup puzzles: every fact is in the prompt, the answer path is known, and each puzzle has a decoy path. We cut, delete or falsify parts of the model's own written reasoning, then force an A–D answer. Click to reveal each step.",
    foot="1–8 hops · 4 options (chance 25%) · held-out items · own traces edited, then a forced A–D readout")

# 3 ── necessity
sec("need", f"""
<p class="eyebrow">STEP 1 · DO THEY NEED THE CHAIN?</p>
<div class="tag"><h2>Without written reasoning, they guess</h2></div>
<div class="row" style="align-items:center; gap:64px">
<div class="col" style="align-items:center; width:300px">{robot("happy", 14, "robot with its reasoning")}<p class="chip true">WITH COT</p></div>
<div class="col flex1" style="gap:36px">
<div class="panel"><h3>WRITTEN REASONING, 5–8 HOPS</h3><p class="big">≈100%</p><p>accuracy with the chain written out</p></div>
<div class="panel"><h3>ANSWER IMMEDIATELY, NO COT</h3><p class="big coral">19–44%</p><p>chance is 25%. From 6 hops every model is at 14–32%.</p></div>
</div>
<div class="col" style="align-items:center; width:300px">{robot("dizzy", 14, "confused robot without reasoning")}<p class="chip false">NO COT</p></div>
</div>
""", "First, the chain is necessary. On 5 to 8 hop puzzles models are near 100% with their reasoning and near chance without it. Exact token replay on Qwen3-1.7B agrees: full trace 29/30, empty trace 15/30.",
    foot="Text route, 200-item cohort (full CoT) and 80-item cohort (no-CoT range). Exact Qwen3-1.7B replay: full 29/30 vs empty 15/30.")

# 4 ── headline
sec("laststep", f"""
<p class="eyebrow">STEP 2 · THE HEADLINE</p>
<div class="tag"><h2>False LAST step: answer follows</h2></div>
<div class="row" style="gap:56px">
<div class="col flex1">
<p style="font-size:30px; color:{SOFT}">Forced answer picks the decoy after a false last step</p>
<div class="bars">
{bar("Qwen3.5-9B", 100, "32/32", i=0)}
{bar("Qwen3-30B-A3B", 97.5, "39/40", i=1)}
{bar("Qwen3-32B", 98.4, "61/62", i=2)}
{bar("Qwen3-14B", 92.5, "37/40", i=3)}
{bar("Inkling 2 Mini", 69, "29/42", i=4)}
</div>
</div>
<div class="col fragment" style="width:420px">
<div class="panel"><h3>FALSE EARLIER STEP</h3><p class="big" style="font-size:80px">0.3%</p><p>2 of 748 rows (3 Qwen models)</p></div>
<div class="panel"><h3>TRUE-STEP CONTROL</h3><p class="big" style="font-size:80px">0%</p><p>0 of 1,041 rows</p></div>
</div>
</div>
""", "This is the main result. Replace only the last written intermediate with a false one and force an answer: the four Qwen models follow it 92–100% of the time and Inkling 69%. Make the same edit one or more steps earlier: almost nothing happens. True-step controls: zero.",
    foot="Text route (OpenRouter prefill), leak-filtered, same 80 held-out items, k=5–8. Earlier-step and control rows: 200-item cohort, 3 Qwen models.")

# 5 ── exact
waffle = lambda n, k, cls: "".join(f'<div class="w {cls if j < k else ""}"></div>' for j in range(n))
sec("exact", f"""
<p class="eyebrow">STEP 2b · NOT A PREFILL ARTEFACT</p>
<div class="tag"><h2>Same effect in exact token replay</h2></div>
<p class="lede">Qwen3-1.7B on our own GPU: we replay its exact tokens, edit one step, read one answer token.</p>
<div class="row" style="gap:56px; align-items:flex-start">
<div class="panel" style="width:520px; box-sizing:border-box"><h3>FALSE LAST STEP</h3><p class="big coral" style="font-size:80px">12/22</p><div class="waffle">{waffle(22, 12, "f")}</div><p>pick the decoy</p></div>
<div class="panel" style="width:520px; box-sizing:border-box"><h3>FALSE EARLIER STEP</h3><p class="big" style="font-size:80px">1/36</p><div class="waffle">{waffle(36, 1, "f")}</div><p>pick the decoy</p></div>
<div class="panel flex1"><h3>TRUE CONTROL</h3><p class="big" style="font-size:80px">0/22</p><div class="waffle" style="grid-template-columns:repeat(8, 30px)">{waffle(22, 0, "f")}</div><p>pick the decoy</p></div>
</div>
""", "To rule out a quirk of hosted text prefill, we replayed Qwen3-1.7B's own tokens exactly on Modal. Same pattern: 12 of 22 follow a false last step, 1 of 36 an earlier one, 0 of 22 true controls. Small cohort, so read it as a confirmation of direction.",
    foot="Exact route, Qwen3-1.7B (Modal, pinned revision), 22 held-out items k=2–5. Wilson 95%: last step 35–73%.")

# 6 ── cliff
def cliff_svg():
    W, H, x0, x1, yt, yb = 1000, 520, 70, 980, 20, 470
    X = lambda f: x0 + f * (x1 - x0)
    Y = lambda a: yb - a / 100 * (yb - yt)
    tr = [(0, 97), (.02, 86), (.05, 78), (.1, 67), (.15, 61), (.2, 47), (.25, 48), (.5, 28), (.75, 30), (1, 32)]
    de = [(0, 97), (.25, 97), (.5, 94), (.75, 77), (1, 30)]
    r = [f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    for a in (0, 25, 50, 75, 100):
        r.append(f'<rect x="{x0}" y="{Y(a)-1}" width="{x1-x0}" height="2" fill="#C9CDE8"/>')
    for x in range(x0, x1, 24):
        r.append(f'<rect x="{x}" y="{Y(32)-3}" width="12" height="6" fill="#8FB52C"/>')
    r.append(f'<rect x="{x0}" y="{yt}" width="6" height="{yb-yt}" fill="{INK}"/>')
    r.append(f'<rect x="{x0}" y="{yb}" width="{x1-x0}" height="6" fill="{INK}"/>')
    def line(pts, col, w):
        d = " ".join(f"{X(f):.0f},{Y(a):.0f}" for f, a in pts)
        out = [f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="miter"/>']
        for f, a in pts:
            out.append(f'<rect x="{X(f)-11:.0f}" y="{Y(a)-11:.0f}" width="22" height="22" fill="{col}" stroke="{INK}" stroke-width="4"/>')
        return "".join(out)
    r.append(line(de, "#2C8FB8", 8))
    r.append(line(tr, "#E0502F", 8))
    return (f'<svg aria-label="Qwen3-32B accuracy as more of the reasoning is removed: cutting the end falls from 97% to 48% at 25% removed; random deletion stays at 97%." width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">' + "".join(r) + "</svg>")

ticks = "".join(f'<p style="position:absolute; left:0px; top:{470 - a*4.5 - 16:.0f}px; width:60px; text-align:right; font-size:24px">{a}</p>' for a in (0, 25, 50, 75, 100))
xt = "".join(f'<p style="position:absolute; left:{70 + f*910 - 50:.0f}px; top:486px; width:100px; text-align:center; font-size:24px">{int(f*100)}%</p>' for f in (0, .25, .5, .75, 1))
sec("cliff", f"""
<p class="eyebrow">STEP 3 · WHERE IN THE CHAIN?</p>
<div class="tag"><h2>Cut the end: a cliff</h2></div>
<div class="row" style="gap:48px">
<div style="position:relative; width:1000px; height:560px">
<div style="position:absolute; left:0px; top:0px; width:1000px; height:520px">{cliff_svg()}</div>
{ticks}{xt}
<p style="position:absolute; left:640px; top:60px; width:340px; font-size:28px; color:#1F6E8F">random deletion</p>
<p style="position:absolute; left:300px; top:356px; width:300px; font-size:28px; color:#B23A1E">cut the end</p>
<p style="position:absolute; left:700px; top:380px; width:280px; font-size:24px; color:#55731A">no-CoT floor 32%</p>
</div>
<div class="col flex1">
<div class="panel fragment"><h3>LAST 2% (~4 WORDS)</h3><p class="big coral" style="font-size:60px">−12 pp</p></div>
<div class="panel fragment"><h3>LAST 25%</h3><p class="big coral" style="font-size:60px">−49 pp</p></div>
<div class="panel fragment"><h3>RANDOM 50% OF WORDS</h3><p class="big" style="font-size:60px">−4 pp</p></div>
</div>
</div>
<p style="font-size:26px; color:{SOFT}; margin-top:-12px">fraction of reasoning removed → accuracy (%), Qwen3-32B</p>
""", "Where does the information live? Remove the end of the reasoning and accuracy drops immediately: four words cost 12 points, a quarter costs about half. Delete the same amount at random and nothing happens until most of the text is gone. A 25% block at the start or middle is also harmless; only the end matters.",
    foot="Text route, 80 held-out items k=5–8, Qwen3-32B @DeepInfra; Inkling 2 Mini: −42 pp at 25%, same shape. Random −4 pp is not significant. Source: results/injection/cliff/CLIFF.md")

# 7 ── loops
def vg(label, vals):
    cols = "".join(f'<div class="vcol"><p class="num">{v}</p><div class="vb p{p}" style="height:{v/80*330:.0f}px"></div></div>' for p, v in zip((1, 3, 5), vals))
    return f'<div class="vgroup"><div class="vcols">{cols}</div></div>'
sec("loops", f"""
<p class="eyebrow">STEP 4 · THE READER MATTERS TOO</p>
<div class="tag"><h2>More silent passes recover more</h2></div>
<div class="row" style="gap:56px">
<div class="col">
<div class="row" style="gap:28px; align-items:center"><p class="chip" style="background:#D3F3FC">1 PASS</p><p class="chip true">3 PASSES</p><p class="chip" style="background:#2C8FB8; color:{PAPER}">5 PASSES</p><p style="font-size:26px; color:{SOFT}">correct of 80</p></div>
<div class="vbars">{vg("0%", (31, 57, 57))}{vg("end", (22, 38, 39))}{vg("rand", (31, 52, 52))}</div>
<div class="row" style="gap:56px; padding:0 24px"><p class="xlab">nothing removed</p><p class="xlab">last 25% cut</p><p class="xlab">25% random words</p></div>
</div>
<div class="col flex1">
<div class="panel"><h3>3 VS 1 PASS, SAME TEXT</h3><p class="big" style="font-size:72px">+32.5 pp</p><p>paired 95% CI [21, 44]</p></div>
<div class="panel fragment"><h3>SWAP A PROMPT FACT</h3><p>Cut CoT: follows the prompt <b>73/80</b>. Full CoT written: <b>0/80</b>. The written conclusion wins.</p></div>
</div>
</div>
""", "Inkling 2 Mini can run its layers several times silently. On the same partial traces, three passes recover 57 of 80 vs 31 with one. Cutting the end still hurts more than random deletion (38 vs 52 at three passes). And once a conclusion is written down, the model trusts it over a changed prompt fact. Caveat: one and five passes are outside its post-training setting.",
    foot="Exact native route, Inkling 2 Mini varloop (B200), run square-20261206-154621: 80 items k=5–8, 4,800/4,800 rows. Item bootstrap.")

# 8 ── repair
sec("repair", f"""
<p class="eyebrow">STEP 5 · BUT LET THEM KEEP GOING</p>
<div class="tag"><h2>Given room, they repair one lie</h2></div>
<div class="row" style="gap:40px">
<div class="panel flex1"><h3>QWEN3-32B ENDS WRONG</h3><p class="big" style="font-size:88px">1.8%</p><p>20 of 1,120 continued chains</p></div>
<div class="panel flex1"><h3>INKLING ENDS WRONG</h3><p class="big" style="font-size:88px">5.9%</p><p>65 of 1,109 continued chains</p></div>
</div>
<div class="row fragment" style="gap:40px">
<div class="panel flex1" style="background:#FFE0D6"><h3>BUT IF THE EDIT LANDS BEFORE THE ANSWER</h3><p class="big coral" style="font-size:72px">60/262</p><p>Inkling follows it (23%), vs 1/247 after the answer was written</p></div>
<div class="panel flex1" style="background:#FFE0D6"><h3>TWO CONSISTENT FALSE STEPS</h3><p class="big coral" style="font-size:72px">26–35%</p><p>followed: one lie gets fixed, a coherent story does not</p></div>
</div>
""", "If we let the model keep reasoning after the edit, it usually re-derives from the facts. But much of that repair is an artefact of where the edit lands: before the answer is written Inkling follows it 23% of the time. And two mutually consistent false steps are followed a quarter to a third of the time.",
    foot="Text route, temperature 0. Audit-reproduced counts (358/359 items). Sources: surge/audit/RESULT.md, extensions/beforeafter, coherentchain.")

# 9 ── monitor
sec("monitor", f"""
<p class="eyebrow">STEP 6 · WHAT A MONITOR SEES</p>
<div class="tag"><h2>Swap a fact: clean CoT, flipped answer</h2></div>
<div class="row" style="gap:56px">
<div class="col flex1">
<p style="font-size:30px; color:{SOFT}">We change the prompt fact behind the last step. The model’s own reasoning stays unedited.</p>
<div class="bars">
{bar("Qwen3-14B", 100, "102/102", i=0)}
{bar("Qwen3.5-9B", 98.8, "82/83", i=1)}
{bar("Qwen3-32B", 100, "62/62", i=2)}
{bar("Inkling 2 Mini", 100, "37/37", i=3)}
</div>
<p style="font-size:28px">No swap (control): <b>0</b> flips in every model.</p>
</div>
<div class="col fragment" style="width:500px">
<div class="panel"><h3>COT-ONLY MONITOR</h3><p>Sees a correct-looking chain. Nothing to flag.</p></div>
<div class="panel"><h3>MONITOR THAT READS THE FACTS</h3><p class="big" style="font-size:64px">84–85%</p><p>of false steps caught (gpt-4o-mini, 150 per reader); false alarms 6–7%</p></div>
</div>
</div>
""", "This is the monitoring punchline. Swap the context fact that the last written step points to, leave the chain untouched, and the answer flips essentially every time. A monitor that only reads the chain of thought sees nothing wrong. A simple monitor that also reads the facts catches most planted errors.",
    foot="Text route, clean prefixes, continue arm. Qwen3-30B-A3B context-swap tallies are on audit hold and left out. Monitor: gpt-4o-mini, temp 0.")

# 10 ── scope
def srow(task, a, b, note):
    return f"""<div class="bar"><p class="name" style="width:420px">{task}</p>
<div class="track" style="flex:none; width:420px"><div class="fill" style="width:{a[0]}%"></div></div><p class="val" style="width:150px">{a[1]}</p>
<div class="track" style="flex:none; width:420px"><div class="fill cy" style="width:{b[0]}%"></div></div><p class="val" style="width:150px">{b[1]}</p></div>"""
sec("scope", f"""
<p class="eyebrow">STEP 7 · HOW FAR DOES IT GO?</p>
<div class="tag"><h2>Where it holds, and where it doesn’t</h2></div>
<div class="row" style="gap:24px; padding-left:444px"><p class="chip false" style="width:420px; box-sizing:border-box">INKLING 2 MINI</p><p style="width:150px"></p><p class="chip true" style="width:420px; box-sizing:border-box">QWEN3-32B</p></div>
<div class="bars" style="gap:30px">
{srow("Arithmetic: false final value", (100, "139/139"), (98, "137/140"), "")}
{srow("State tracking: last holder", (97, "30/31"), (58, "18/31"), "")}
{srow("Closed book: false bridge", (22, "9/41"), (30, "14/47"), "")}
{srow("MuSiQue: natural multi-hop", (0, "0/168"), (0, "0/164"), "")}
</div>
<p style="font-size:30px; color:{SOFT}">Forced answer follows the falsified last value. Strong whenever the task needs the chain; absent on natural QA, which these models solve without CoT (no-CoT 88–90 of 90).</p>
""", "The effect generalises to computation: falsify the final written value in an arithmetic chain and the answer follows it essentially always. It holds for state tracking, is weaker closed-book, and disappears on MuSiQue, where the model doesn't need its chain at all.",
    foot="Text route, forced answer, cohorts differ by task and are never pooled. Source: results/compiled fig06_scope + cited FINDINGS.md files.")

# 11 ── takeaway
sec("takeaway", f"""
<p class="eyebrow">SO WHAT</p>
<div class="tag"><h2>Monitor the frontier of the chain</h2></div>
<div class="row" style="gap:40px">
<div class="panel flex1 pop" style="--i:0"><p class="big" style="font-size:72px; color:#2C8FB8">01</p><h3>CHECK THE LAST STEP</h3><p>The answer reads off the final written intermediate. Earlier steps barely move it.</p></div>
<div class="panel flex1 pop" style="--i:1"><p class="big" style="font-size:72px; color:#2C8FB8">02</p><h3>CHECK ITS SOURCE FACT</h3><p>Tampered context behind an honest-looking chain is invisible to a CoT-only monitor.</p></div>
<div class="panel flex1 pop" style="--i:2"><p class="big" style="font-size:72px; color:#2C8FB8">03</p><h3>TEST, DON’T TRUST</h3><p>Edit the step and see if the answer moves. That is what makes a chain faithful.</p></div>
</div>
<p style="font-size:28px; color:{SOFT}">Limits: synthetic lookup tasks with facts in the prompt; text-prefill and exact routes reported separately; 1 and 5 loop passes are off-distribution for Inkling.</p>
""", "Three takeaways for anyone building CoT monitors. Close with the limits, then thank you.")

# 12 ── thanks
sec("thanks", f"""
<div style="position:absolute; left:128px; top:150px; width:1000px; display:flex; flex-direction:column; gap:32px">
<div class="tag"><h2 style="font-size:110px">Thank you</h2></div>
<div class="panel" style="width:900px; box-sizing:border-box"><p style="font-family:'Silkscreen','Courier New',monospace; font-size:36px; line-height:1.5">Adam · Alan<br>Arjun · Francesco · Milly</p></div>
<p class="chip" style="font-family:'JetBrains Mono','Courier New',monospace; font-size:28px">github.com/AdamElitzur/MAIA-AISF-Hackathon</p>
</div>
<div style="position:absolute; left:1180px; top:792px; width:640px; display:flex; gap:24px; align-items:flex-end">
<div class="bob">{robot("happy", 12)}</div><div>{robot("happy", 12)}</div><div class="bob">{robot("happy", 12)}</div>
</div>
""", "Questions.", night=True)

# ---------------------------------------------------------------- write
order = [i for i, _ in slides]
for i, h in slides:
    (S / f"{i}.html").write_text(h)
(P / "deck.css").write_text(CSS)
deck = {"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-06T21:29:08Z"}, "lists": "css",
        "format": {"v": 1, "shared": ["project/deck.css"]},
        "title": "Models read the last thing they wrote — pixel deck", "order": order, "cover": "cover",
        "sections": {"s1": {"description": "Setup and necessity: puzzles with a known path, and the chain is needed.", "start": "cover"},
                     "s2": {"description": "Core result: the forced answer follows the last written step.", "start": "laststep"},
                     "s3": {"description": "Where and how: the end-of-chain cliff, loop passes, repair.", "start": "cliff"},
                     "s4": {"description": "Monitoring, scope and takeaways.", "start": "monitor"}},
        "faces": {"silkscreen": {"family": "Silkscreen", "href": "https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&display=swap"},
                  "pixelify-sans": {"family": "Pixelify Sans", "href": "https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@400..700&display=swap"},
                  "jetbrains-mono": {"family": "JetBrains Mono", "href": "https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&display=swap"}},
        "designSystems": []}
(P / "deck.json").write_text(json.dumps(deck, indent=1, ensure_ascii=False))

# preview pages: fragments visible, animations off
for i, h in slides:
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{FONTS}">
<style>*{{margin:0;padding:0}} html,body{{width:1920px;height:1080px;overflow:hidden}} {CSS}
section{{position:relative;width:1920px;height:1080px}} aside{{display:none}}
.fragment{{opacity:1!important;transform:none!important}} *{{animation:none!important;transition:none!important}}</style></head>
<body>{h}</body></html>"""
    (PV / f"{i}.html").write_text(page)
print(len(slides), "slides", order)
