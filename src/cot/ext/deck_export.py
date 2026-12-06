"""Export our slide specs to the team slide bank and check coverage.

    python -m src.cot.ext.deck_export

Reads results/injection/extensions/deck/specs/*.json (schema in deckpack.py) and writes
  results/presenter_pack/slide_bank_parts/tab_b.json   (UI tab schema, plus table_header / table_rows / footer)
  results/injection/extensions/deck/COVERAGE.md        (every study directory and PNG -> slide ids; gaps listed)
Exit code 1 if any study directory or PNG under results/injection/extensions has no slide.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
EXT = ROOT / "results/injection/extensions"
SPECS = EXT / "deck/specs"
OUT = ROOT / "results/presenter_pack/slide_bank_parts/tab_b.json"
SKIP = {"figures", "deck", "compile", "summary", "synthesis", "figpack", "explain", "narrative", "vision"}   # not study directories
ROUND9 = re.compile(r"^(sb_|k78$|control$|cotcontrol$)")
ROUND8 = {"punct", "lang", "loopsurface", "whichname", "alias", "arithsym", "langmonitor", "exactcut", "dcreal",
          "crossrepair", "closedchain", "twohop", "cotinstr", "cotinstr2"}


def studies_of(sp):
    blob = " ".join(str(sp.get(k, "")) for k in ("image", "footer", "notes", "kicker"))
    found = set(re.findall(r"extensions/([a-z0-9_]+)", blob))
    k = sp.get("kicker", "").lower()
    for d in EXT.iterdir():
        if d.is_dir() and re.search(r"(?<![a-z0-9_])" + re.escape(d.name) + r"(?![a-z0-9_])", k):
            found.add(d.name)
    return {s for s in found if (EXT / s).is_dir()}


def main():
    slides, cover_dir, cover_png = [], {}, {}
    for f in sorted(SPECS.glob("*.json")):
        try:
            specs = json.loads(f.read_text())
        except Exception as e:
            print("BAD SPEC", f.name, e)
            continue
        area = "Extensions"
        for i, sp in enumerate(specs):
            if sp.get("type") == "section":
                area = sp.get("title", area)
                continue
            sid = f"B-{f.stem}-{i:02d}"
            st = studies_of(sp)
            for s in st:
                cover_dir.setdefault(s, []).append(sid)
            if sp.get("image"):
                cover_png.setdefault(sp["image"], []).append(sid)
            control = f.stem[:2] in ("01", "02", "03", "04")
            post = "post-lock appendix run (round 9)" if any(ROUND9.match(s) for s in st) or control else (
                "post-lock appendix run (round 8)" if st & ROUND8 else "")
            stats = sp.get("stats") or []
            body = sp.get("body") or (sp.get("notes", "").split(". ")[0] + "." if sp.get("notes") else "")
            src = sorted(st)[0] if st else None
            slides.append({
                "id": sid,
                "area": ("Control levers: " if control else "Extensions: ") + area.split("·")[-1].strip(),
                "kicker": sp.get("kicker", "")[:60],
                "title": sp.get("title", ""),
                "takeaway": body,
                "stats": [{"value": s.get("value", ""), "label": s.get("label", "")} for s in stats[:3]],
                "bullets": [(s.get("label", "") + ": " + s.get("value", "") + ". " + s.get("note", "")).strip()
                            for s in stats[:3] if s.get("note")],
                "figure": sp.get("image") if sp.get("image") and (ROOT / sp["image"]).exists() else None,
                "route": "n/a" if "sb_loops" in st or "loopsurface" in st else "text",
                "models": "Inkling 2 Mini, Qwen3-32B",
                "cohort": "",
                "status": "final",
                "owner": "Milly (data), Francesco (analysis)" if st & {"sb_loops", "loopsurface"} else "Francesco",
                "source": f"results/injection/extensions/{src}/FINDINGS.md" if src else "results/injection/extensions/RESEARCH.md",
                "catalogue_ids": [],
                "caveat": post,
                "notes": sp.get("notes", ""),
                "table_header": sp.get("header"),
                "table_rows": sp.get("rows"),
                "footer": sp.get("footer", ""),
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(slides, indent=1, ensure_ascii=False))
    dirs = sorted(d.name for d in EXT.iterdir() if d.is_dir() and d.name not in SKIP)
    pngs = sorted(str(p.relative_to(ROOT)) for p in EXT.rglob("*.png")
                  if p.relative_to(EXT).parts[0] not in ("figures", "deck"))
    miss_d = [d for d in dirs if d not in cover_dir]
    miss_p = [p for p in pngs if p not in cover_png]
    lines = ["# Slide coverage of the extensions lane", "",
             f"{len(slides)} slides. Study directories {len(dirs) - len(miss_d)}/{len(dirs)} covered. "
             f"Figures {len(pngs) - len(miss_p)}/{len(pngs)} placed.", "",
             "## Missing study directories", *(["- " + d for d in miss_d] or ["none"]), "",
             "## Missing figures", *(["- " + p for p in miss_p] or ["none"]), "",
             "## Study directory -> slide ids", *[f"- {d}: {', '.join(cover_dir.get(d, [])) or 'NONE'}" for d in dirs], "",
             "## Figure -> slide ids", *[f"- {p}: {', '.join(cover_png.get(p, [])) or 'NONE'}" for p in pngs]]
    (EXT / "deck/COVERAGE.md").write_text("\n".join(lines) + "\n")
    print(lines[2])
    print("missing dirs:", miss_d)
    print("missing figures:", len(miss_p), miss_p[:40])
    sys.exit(1 if miss_d or miss_p else 0)


# ---- second export: the lead tab's schema (results/compiled/slides/README.md on main) ----
LEAD = ROOT / "results/compiled/slides"
GROUPS = [("06_extensions_most_surprising", 6, "Most surprising results (extensions and control levers)", ["00"]),
          ("64_cot_control", 64, "Prompt control of reasoning (Jozdien B4, post-lock)", ["06"]),
          ("65_extensions_control_levers", 65, "Control levers (round 9, post-lock)", ["01", "02", "03", "04", "05"]),
          ("66_extensions_summary", 66, "Extensions: the six findings", ["10"]),
          ("67_extensions_reads", 67, "Extensions: what the answer reads", ["11", "12"]),
          ("68_extensions_false_chain_monitor", 68, "Extensions: false steps, chain, monitoring, instructions", ["13", "14"]),
          ("69_extensions_halfwritten_audits", 69, "Extensions: half-written chain, audits, index", ["15", "16"])]
ALSO_IN_LEAD = {"nonlookup", "arithlocal", "arithsym", "statetrack", "twohop", "remaining_hops", "mechanism", "chaindose",
                "beforeafter", "k7", "dcreal", "closedchain", "quotecheck", "coherentchain", "compmonitor", "langmonitor",
                "conflict", "cotinstr", "whichname", "alias"}


TABLES = EXT / "deck/tables"


def table_png(header, rows, out, wide=True):
    """Draw a table as a PNG in the deck's colours (the lead builder has no table slide type)."""
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
    try:
        fb = ImageFont.truetype("DejaVuSans-Bold.ttf", 30)
        fr = ImageFont.truetype("DejaVuSans.ttf", 30)
    except Exception:
        fb = fr = ImageFont.load_default()
    rows = [[str(c) for c in r] for r in rows]
    m = max(len(header), max((len(r) for r in rows), default=1))
    grid = [list(map(str, header)) + [""] * (m - len(header))] + [r + [""] * (m - len(r)) for r in rows]
    W = 2400 if wide else 1700
    need = [max(min(len(g[j]), 46) for g in grid) + 2 for j in range(m)]
    tot = sum(need)
    cw = [int(W * n / tot) for n in need]
    cells, heights = [], []
    for g in grid:
        wr = [textwrap.wrap(c, max(6, int(cw[j] / 17.5))) or [""] for j, c in enumerate(g)]
        cells.append(wr)
        heights.append(max(len(w) for w in wr) * 38 + 22)
    im = Image.new("RGB", (sum(cw) + 6, sum(heights) + 6), "#1f2247")
    d = ImageDraw.Draw(im)
    y = 3
    for i, wr in enumerate(cells):
        x = 3
        for j, lines in enumerate(wr):
            d.rectangle([x + 1, y + 1, x + cw[j] - 2, y + heights[i] - 2], fill="#1f2247" if i == 0 else ("#eceeff" if i % 2 else "#dfe2fb"))
            for k, ln in enumerate(lines):
                d.text((x + 12, y + 10 + k * 38), ln, font=fb if i == 0 or j == 0 else fr, fill="#ffffff" if i == 0 else "#1f2247")
            x += cw[j]
        y += heights[i]
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, optimize=True)


def lead_export():
    LEAD.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, order, section, prefixes in GROUPS:
        out = []
        for f in sorted(SPECS.glob("*.json")):
            if f.stem[:2] not in prefixes:
                continue
            try:
                specs = json.loads(f.read_text())
            except Exception:
                continue
            for si, sp in enumerate(specs):
                st = studies_of(sp)
                control = f.stem[:2] in ("01", "02", "03", "04", "05")
                status = "post-lock" if control or st & ROUND8 or any(ROUND9.match(s) for s in st) else (
                    "backup" if st & ALSO_IN_LEAD else "appendix")
                kind = sp.get("type", "figure")
                stats = [{"label": s.get("label", "").upper()[:30], "big": str(s.get("value", ""))[:9],
                          "sub": s.get("note", "")[:60], "accent": s.get("tone") == "red"} for s in (sp.get("stats") or [])]
                d = {"type": "section" if kind == "section" else ("figure" if kind == "figure" else ("stats" if stats else "bullets")),
                     "kicker": sp.get("kicker", "").upper()[:60], "title": sp.get("title", ""),
                     "lede": sp.get("body", ""), "stats": stats[:3 if kind == "figure" else 4],
                     "footer": sp.get("footer", "")[:230], "notes": sp.get("notes", "") + (" Footer in full: " + sp["footer"] if len(sp.get("footer", "")) > 230 else ""), "status": status,
                     "studies": sorted(st)}
                if kind == "figure" and sp.get("image"):
                    d["figure"] = sp["image"]
                if sp.get("rows"):
                    h = sp.get("header") or []
                    d["table_header"], d["table_rows"] = h, sp["rows"]
                    if not d.get("figure"):
                        png = TABLES / f"{f.stem}_{si:02d}.png"
                        table_png(h, sp["rows"], png, wide=not stats)
                        d["type"], d["figure"], d["stats"] = "figure", str(png.relative_to(ROOT)), stats[:3]
                out.append(d)
        if out:
            (LEAD / f"{name}.json").write_text(json.dumps(
                {"section": section, "order": order, "owner": "tab B (extensions)", "slides": out}, indent=1, ensure_ascii=False))
            total += len(out)
    print("lead export:", total, "slides ->", LEAD)


_main = main


def main():  # noqa: F811
    lead_export()
    _main()


if __name__ == "__main__":
    main()
