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
ROUND9 = re.compile(r"^(sb_|k78$|control$)")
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


if __name__ == "__main__":
    main()
