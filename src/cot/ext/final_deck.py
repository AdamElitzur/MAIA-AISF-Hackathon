"""Build the local highlights deck (30-40 slides) from the shared slide specs, in the team deck's pixel style.

    python -m src.cot.ext.final_deck      # -> final_deck/MAIA_highlights.pptx (local, not committed)
"""
import json, pathlib
from pptx.util import Inches
from . import deckpack as D

ROOT = D.ROOT
SL = ROOT / "results/compiled/slides"
AS = ROOT / "results/compiled/deck_assets"
OUT = ROOT / "final_deck/MAIA_highlights.pptx"
ACC = {"q": "6FD6F5", "end": "C9F25A", "false": "FF7A59", "repair": "7BE08A", "loops": "FFD84D", "mon": "FF9EC4",
       "ctl": "FF5A4F", "b4": "6FD6F5", "close": "C9F25A"}

# (kind, ...) : ("T") title, ("S", sec, kicker, title, body, robot, bg), ("X", file, idx, sec, robot), ("C") custom
PLAN = [
 ("T",),
 ("C", "question"),
 ("S", "q", "Part 1", "Is the reasoning needed?", "Every fact is in the prompt. We count how far a model gets when it may not write.", "thinking", 0),
 ("X", "10", 4, "q", "thinking"),
 ("X", "10", 6, "q", "surprised"),
 ("S", "end", "Part 2", "The answer lives at the end", "Cutting, deleting and reordering the written reasoning shows which part the answer reads.", "detective", 1),
 ("X", "20", 1, "end", "alert"),
 ("X", "05", 6, "end", "surprised"),
 ("X", "10", 9, "end", "cool"),
 ("S", "false", "Part 3", "A false last step steers it", "We replace one written step with a false one and watch the answer.", "sneaky", 0),
 ("X", "05", 1, "false", "alert"),
 ("X", "30", 3, "false", "sad"),
 ("X", "05", 2, "false", "wink"),
 ("X", "05", 4, "false", "surprised"),
 ("X", "60", 3, "false", "detective"),
 ("S", "repair", "Part 4", "Can it repair itself?", "Let the model keep writing after the false step, and see when it recovers.", "happy", 1),
 ("X", "40", 1, "repair", "joy"),
 ("X", "40", 4, "repair", "detective"),
 ("X", "40", 12, "repair", "happy"),
 ("X", "05", 9, "repair", "sad"),
 ("S", "loops", "Part 5", "Inkling's silent passes", "Inkling can run its layers several times before each token. More passes means more unwritten work.", "sleepy", 0),
 ("X", "05", 5, "loops", "surprised"),
 ("X", "55", 5, "loops", "thinking"),
 ("S", "mon", "Part 6", "What a monitor can catch", "A monitor is a second model or rule that reads the reasoning to catch a bad plan.", "detective", 1),
 ("X", "50", 3, "mon", "detective"),
 ("X", "50", 5, "mon", "joy"),
 ("X", "50", 8, "mon", "error"),
 ("S", "ctl", "Part 7 · new", "Control levers: sandbagging", "A hidden rule tells the model to answer wrongly on purpose, only when a multi-step condition holds.", "sneaky", 0),
 ("X", "06", 3, "ctl", "sneaky"),
 ("X", "06", 4, "ctl", "sleepy"),
 ("X", "06", 11, "ctl", "detective"),
 ("X", "06", 5, "ctl", "alert"),
 ("X", "06", 6, "ctl", "surprised"),
 ("X", "06", 7, "ctl", "error"),
 ("X", "06", 8, "ctl", "joy"),
 ("X", "65", 69, "ctl", "cool"),
 ("X", "64", 1, "b4", "thinking"),
 ("X", "80", 2, "close", "sad"),
 ("C", "close"),
 ("C", "thanks"),
]


def load():
    out = {}
    for f in SL.glob("*.json"):
        out[f.name[:2]] = json.loads(f.read_text())
    return out


def blank(prs):
    s = prs.slides.add_slide(prs.slide_layouts[10] if len(prs.slide_layouts) > 10 else prs.slide_layouts[-1])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    return s


def robot(s, name, x, y, h):
    p = AS / "robots" / f"robot_{name}.png"
    s.shapes.add_picture(str(p), Inches(x), Inches(y), height=Inches(h))


def chip(s, x, y, label, col):
    w = 0.14 + 0.105 * len(label)
    D.card(s, x, y, w, 0.24, col)
    D.text(s, x + 0.07, y + 0.045, w, 0.16, label, 8.5, D.HEAD, D.INK, True, wrap=False)
    return w


def night(prs, bg, kicker, title, body, rb, col, big=False):
    s = blank(prs)
    s.shapes.add_picture(str(AS / ("city_night_title_bg.png" if bg == 0 else "city_night_end_bg.png")), 0, 0, Inches(10), Inches(5.625))
    chip(s, 0.8, 1.05, kicker.upper(), col)
    D.card(s, 0.8, 1.45, 6.9, 0.8 if not big else 1.25)
    if big:
        D.text(s, 1.0, 1.58, 6.6, 1.0, title, 24, D.HEAD, D.INK, True)
    else:
        D.text(s, 1.0, 1.62, 6.6, 0.5, title, D.fit(title, 6.5, 26), D.HEAD, D.INK, True, wrap=False)
    D.text(s, 0.8, 2.5 if not big else 2.95, 6.3, 1.0, body, 13, D.BODY, "FFFFFF")
    robot(s, rb, 7.75, 2.2, 2.3)
    return s


def content(prs, sp, sec, rb, n, strip, flip, src):
    s = blank(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = D.rgb("BCC1F2" if n % 3 else "C9CDE8")
    s.shapes.add_picture(str(strip), 0, Inches(5.38), Inches(10), Inches(0.25))
    col = ACC[sec]
    w = chip(s, 0.67, 0.36, f"{n:02d}", col)
    D.text(s, 0.67 + w + 0.15, 0.40, 7.4, 0.18, (sp.get("kicker") or "").upper()[:62], 9.5, D.HEAD, D.MUTE)
    t = sp["title"]
    D.card(s, 0.68, 0.74, 7.85, 0.5)
    D.text(s, 0.84, 0.83, 7.6, 0.33, t, D.fit(t, 7.5, 19.5), D.HEAD, D.INK, True, wrap=False)
    robot(s, rb, 8.72, 0.32, 1.0)
    lede = sp.get("lede") or ""
    if lede:
        D.text(s, 0.68, 1.36, 8.0, 0.4, lede, 10.5)
    top = 1.78
    stats = [{"label": x.get("label", ""), "value": x.get("big", ""), "note": x.get("sub", ""), "tone": "red" if x.get("accent") else "dark"}
             for x in (sp.get("stats") or [])]
    bullets = sp.get("bullets") or []
    fig = sp.get("figure")
    if fig:
        side = stats[:3] or [{"label": f"point {i + 1}", "value": "", "note": b} for i, b in enumerate(bullets[:3])]
        if side:
            fx, sx = (3.55, 0.68) if flip else (0.68, 6.62)
            D.picture(s, fig, fx, top, 5.75, 4.82 - top)
            k = len(side)
            h = min(1.0, (4.82 - top - 0.1 * (k - 1)) / k)
            for i, st in enumerate(side):
                if st["value"]:
                    D.stat(s, sx, top + i * (h + 0.1), 2.68, h, st)
                else:
                    D.card(s, sx, top + i * (h + 0.1), 2.68, h)
                    D.text(s, sx + 0.14, top + i * (h + 0.1) + 0.1, 2.42, h - 0.15, st["note"], 9.5)
        else:
            D.picture(s, fig, 0.68, top, 8.65, 4.82 - top)
    else:
        k = min(4, len(stats))
        if k:
            w = (8.6 - 0.15 * (k - 1)) / k
            for i, st in enumerate(stats[:4]):
                D.stat(s, 0.68 + i * (w + 0.15), top, w, 1.45, st)
        y = top + (1.65 if k else 0)
        for i, b in enumerate(bullets[:4]):
            D.card(s, 0.68, y, 0.34, 0.34, col)
            D.text(s, 0.78, y + 0.07, 0.3, 0.2, str(i + 1), 10, D.HEAD, D.INK, True)
            D.text(s, 1.15, y + 0.05, 8.1, 0.45, b, 11)
            y += 0.52 if k else 0.68
    foot = (sp.get("footer") or "")[:200]
    D.text(s, 0.67, 4.95, 8.9, 0.36, foot + ("  ·  " if foot else "") + "source: " + src, 7.5, D.MONO, D.MUTE)
    notes = sp.get("notes") or ""
    if fig and stats and bullets:
        notes = "Points: " + " | ".join(bullets) + "\n" + notes
    s.notes_slide.notes_text_frame.text = notes


def custom(prs, kind, n, strip):
    if kind == "thanks":
        s = blank(prs)
        s.shapes.add_picture(str(AS / "city_night_end_bg.png"), 0, 0, Inches(10), Inches(5.625))
        D.card(s, 2.6, 1.3, 4.8, 0.9)
        D.text(s, 2.95, 1.5, 4.4, 0.5, "Thank you", 30, D.HEAD, D.INK, True, wrap=False)
        D.text(s, 1.5, 2.45, 7.0, 0.6, "Five lanes, one question: Alan (capture and replay), Arjun (ablation), Adam (puzzles and false steps), "
               "Francesco (continuations, control levers), Milly (Inkling loops).", 12, D.BODY, "FFFFFF")
        for i, r in enumerate(("wave", "love", "joy", "wink", "cool")):
            robot(s, r, 2.2 + i * 1.15, 3.75, 1.3)
        return
    s = blank(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = D.rgb("BCC1F2")
    s.shapes.add_picture(str(strip), 0, Inches(5.38), Inches(10), Inches(0.25))
    if kind == "question":
        w = chip(s, 0.67, 0.36, f"{n:02d}", ACC["q"])
        D.text(s, 0.67 + w + 0.15, 0.40, 7, 0.18, "THE QUESTION", 9.5, D.HEAD, D.MUTE)
        D.card(s, 0.68, 0.74, 8.6, 0.5)
        D.text(s, 0.84, 0.83, 8.3, 0.33, "Does the answer depend on what it wrote?", 17.5, D.HEAD, D.INK, True, wrap=False)
        D.text(s, 0.68, 1.4, 8.6, 0.4, "Chain of thought (CoT) is the reasoning a model writes before it answers. Safety monitors read it. "
               "That only works if the answer really depends on the text.", 11)
        robot(s, "happy", 1.0, 2.25, 1.9)
        D.text(s, 0.75, 4.25, 2.3, 0.2, "WITH WRITTEN REASONING", 8.5, D.HEAD, D.MUTE)
        robot(s, "sleepy", 7.45, 2.25, 1.9)
        D.text(s, 7.35, 4.25, 2.3, 0.2, "WITHOUT (ANSWER AT ONCE)", 8.5, D.HEAD, D.MUTE)
        for i, (a, b) in enumerate((("Cut it", "remove the end, the middle, or random words"), ("Corrupt it", "write one false step into the reasoning"),
                                    ("Let it continue", "see whether the model repairs the error"), ("Watch it", "ask what a monitor can catch"))):
            D.card(s, 3.2, 2.1 + i * 0.6, 3.9, 0.48)
            D.text(s, 3.32, 2.17 + i * 0.6, 1.5, 0.2, a.upper(), 9, D.HEAD, D.INK, True)
            D.text(s, 3.32, 2.35 + i * 0.6, 3.7, 0.2, b, 9.5)
        D.text(s, 0.67, 4.95, 8.9, 0.3, "Models: Inkling 2 Mini (looped) and Qwen3 family. Tasks: look-up chains of k hops with every fact in the prompt, "
               "plus arithmetic and state tracking.", 7.5, D.MONO, D.MUTE)
    else:
        w = chip(s, 0.67, 0.36, f"{n:02d}", ACC["close"])
        D.text(s, 0.67 + w + 0.15, 0.40, 7, 0.18, "CLOSING THE LOOP", 9.5, D.HEAD, D.MUTE)
        D.card(s, 0.68, 0.74, 7.85, 0.5)
        D.text(s, 0.84, 0.83, 7.6, 0.33, "Yes: the answer reads the last thing written", 16.5, D.HEAD, D.INK, True, wrap=False)
        robot(s, "love", 8.72, 0.32, 1.0)
        rows = (("The question", "Does the answer depend on the written reasoning?"),
                ("What we found", "Past about 5 hops it must write, and the answer follows the end of the text, true or false."),
                ("Why it helps safety", "A decision that needs many steps shows up in the reasoning, where the hidden-reasoning monitor flagged it in every run we tested."),
                ("Where it breaks", "Short conditions run silently, two agreeing false steps beat a last-step check, visible-only monitors can be evaded."),
                ("What to do", "Read the hidden reasoning, check the last two steps against the facts, and make triggers long."))
        for i, (a, b) in enumerate(rows):
            y = 1.45 + i * 0.68
            D.card(s, 0.68, y, 2.3, 0.55, list(ACC.values())[i])
            D.text(s, 0.8, y + 0.18, 2.1, 0.2, a.upper(), 9, D.HEAD, D.INK, True)
            D.card(s, 3.1, y, 6.2, 0.55)
            D.text(s, 3.24, y + 0.1, 5.95, 0.4, b, 10.5)
        D.text(s, 0.67, 4.95, 8.9, 0.3, "Pilot evidence: text-prefill route for most runs, small n per cell, two model families. Details and counts in the notes "
               "of each slide and in the full results library.", 7.5, D.MONO, D.MUTE)


def main():
    specs = load()
    prs, strip = D.new_deck()
    strip = AS / "footer_strip.png"
    n = flip = 0
    for item in PLAN:
        n += 1
        if item[0] == "T":
            night(prs, 0, "MAIA x AISF hackathon · highlights", "Does the answer depend on its written reasoning?",
                  "Cutting, corrupting and monitoring the chain of thought of a looped model and the Qwen3 family.", "wave", "C9F25A", big=True)
        elif item[0] == "S":
            _, sec, k, t, b, rb, bg = item
            night(prs, bg, k, t, b, rb, ACC[sec])
        elif item[0] == "C":
            custom(prs, item[1], n, strip)
        else:
            _, f, i, sec, rb = item
            sp = specs[f]["slides"][i]
            flip += 1
            content(prs, sp, sec, rb, n, strip, flip % 2 == 0, f"results/compiled/slides/{f}_* #{i}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(n, "slides ->", OUT)


if __name__ == "__main__":
    main()
