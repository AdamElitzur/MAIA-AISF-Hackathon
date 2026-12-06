#!/usr/bin/env python3
"""Export the UI tab's slide content into Tab A's one-deck spec folder (results/compiled/slides/9x_ui_*.json).

The one deck is Tab A's results/compiled/deck/MAIA_results_library.pptx (src/compiled/build_pptx.py). This writes only
content no other tab's spec already has: verified finding drafts, catalogue rows with no slide, write-up-only findings,
caveats, and one slide per distinct figure. Schema and limits: results/compiled/slides/README.md.

    python3 results/presenter_pack/export_specs.py
"""
import csv, importlib.util, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/compiled/slides"


def mod(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cut(text, n):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= n:
        return text
    t = text[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:·-—(")
    return t if len(t) >= n * 0.5 else text[:n].rstrip()


STATUS = {"final": "backup", "partial": "pilot", "pilot": "pilot", "null": "null", "failed": "failed", "excluded": "failed",
          "stale": "failed", "not run": "failed", "board-only": "appendix"}


def spec_slide(f, kicker):
    stats, extra = [], []
    for st in (f.get("stats") or [])[:3]:
        v, lab = str(st.get("value", "")).strip(), str(st.get("label", "")).strip()
        if v and len(v) <= 9:
            stats.append({"label": cut(lab.upper(), 30), "big": v, "sub": cut(st.get("sub", ""), 60)})
        elif v:
            extra.append(f"{lab}: {v}")
    bullets = [cut(b, 115) for b in extra + list(f.get("bullets") or [])]
    title = f["title"]
    lede = f.get("takeaway", "")
    if len(title) > 40:
        lede = f"{title}. {lede}" if lede else title
        title = cut(title, 40)
    fig = f.get("figure") if f.get("figure") and (ROOT / f["figure"]).is_file() else None
    max_b = 4 if not fig else (2 if stats else 4)
    if fig and stats and bullets:
        stats = stats[:2]
    foot = " · ".join(x for x in [f"Route: {f.get('route')}" if f.get("route") else "", f.get("models", ""), f.get("cohort", ""),
                                   f"Source: {f.get('source')}" if f.get("source") else ""] if x)
    return {"type": "figure" if fig else ("stats" if stats and not bullets else "bullets"), "kicker": cut(kicker.upper(), 60),
            "title": title, "lede": cut(lede, 150), "figure": fig, "stats": stats, "bullets": bullets[:max_b],
            "footer": cut((f"Caveat: {f['caveat']}. " if f.get("caveat") else "") + foot, 230),
            "notes": f.get("notes") or lede, "status": STATUS.get((f.get("status") or "").lower(), "appendix"),
            "catalogue_ids": f.get("catalogue_ids") or []}


# Tab B's number corrections (board, 2026-12-06): state the cohort a quoted count comes from.
FIXES = [("102/102", "102/102 (leak-filtered; unfiltered 154/184)"), ("85% vs 1%", "85% vs 1% (Qwen3-32B, 163/191 vs 2/191)"),
         ("/341", "/291")]
LIMITS = {"lede": 150, "footer": 230}


def fix(sl):
    for k in ("lede", "footer", "notes"):
        if sl.get(k):
            for a, b in FIXES:
                if a in sl[k] and b not in sl[k]:
                    sl[k] = sl[k].replace(a, b)
            if k in LIMITS:
                sl[k] = cut(sl[k], LIMITS[k])
    sl["bullets"] = [cut(next((x.replace(a, b) for a, b in FIXES if a in x and b not in x), x), 115) for x in sl.get("bullets") or []]
    return sl


def write(name, section, order, slides):
    slides = [fix(x) for x in slides]
    (OUT / name).write_text(json.dumps({"section": section, "order": order, "owner": "UI tab (francesco-claude)", "slides": slides},
                                       indent=1, ensure_ascii=False) + "\n")
    print(f"{name}: {len(slides)} slides")


def main():
    sb = mod("results/presenter_pack/slide_bank.py", "slide_bank")
    dash = sb.dash()
    parts = sb.load_parts()  # tab specs first, then UI drafts not duplicated by them (by catalogue id, figure or title)
    tab = [x for x in parts if not x["_file"].split("/")[-1].startswith("ui_")]
    tab_titles = {re.sub(r"\W+", " ", x["title"].lower()).strip() for x in tab}
    tab_figs = {x.get("figure") for x in tab if x.get("figure")}
    ui = [x for x in parts if x["_file"].split("/")[-1].startswith("ui_")
          and re.sub(r"\W+", " ", x["title"].lower()).strip() not in tab_titles]
    write("90_ui_findings.json", "More verified findings (UI tab agents)", 90,
          [spec_slide(x, x.get("kicker") or x.get("area", "")) for x in ui])

    rows = list(csv.DictReader(open(ROOT / "results/final/all_experiments.csv")))
    covered = {i for x in parts for i in x.get("catalogue_ids") or []}
    tabtxt = "".join(f.read_text() for f in OUT.glob("*.json") if "_ui_" not in f.name)
    covered |= {r["id"] for r in rows if r["id"] in tabtxt or (r["path"] or "").rstrip("/") and r["path"].rstrip("/") in tabtxt}
    write("91_ui_catalogue_rows.json", "Every remaining catalogued experiment", 91,
          [spec_slide(sb.row_slide(r), f"CATALOGUE · {r['id']} · {r['status']}") for r in rows if r["id"] not in covered])

    # Who did what: one slide per person, from their catalogue lane (rows owned by their own Codex/Claude handle included).
    people = [("Adam", "Shared puzzles and false-step construction", ("Adam",)),
              ("Alan", "Qwen capture, exact replay, Lead and integration", ("Alan", "alan-")),
              ("Arjun", "Masks and ablation analysis", ("Arjun", "arjun-")),
              ("Milly", "Inkling loop runner and comparison", ("Milly", "milly-")),
              ("Francesco", "Continuations, outcomes, text-route injection studies", ("injection", "francesco", "Francesco", "tab "))]
    team = []
    for name, role, keys in people:
        mine = [r for r in rows if any(r["lane"].startswith(k) or r["owner"].startswith(k) for k in keys)
                and not (name == "Francesco" and r["lane"].startswith(("Adam", "Alan", "Arjun", "Milly")))]
        if name == "Francesco":
            mine = [r for r in mine if not any(r["owner"].startswith(k) for k in ("alan-", "arjun-", "milly-", "Lead"))]
        done = [r for r in mine if r["status"].lower() == "final" and r["result"].strip()]
        pick = (done or mine)[:4] if name != "Francesco" else [r for r in done if (r["figure"] or "").strip() and ".md" not in r["experiment"]][:4]
        fig = next((f for r in done + mine for f in re.split(r"[;, ]+", r["figure"] or "") if f.endswith(".png") and (ROOT / f).is_file()), None)
        team.append({"type": "figure" if fig else "stats", "kicker": cut(f"WHO DID WHAT · {name.upper()} · {role.upper()}", 60),
                     "title": cut(f"{name}: {role}", 40), "lede": cut(f"{len(mine)} catalogued experiments, {len(done)} final. "
                     "Every one has its own slide in this deck (search the kicker for its ID).", 150), "figure": fig,
                     "stats": [{"label": "EXPERIMENTS", "big": str(len(mine)), "sub": "rows in results/final/all_experiments.csv"},
                               {"label": "FINAL", "big": str(len(done)), "sub": "status final in the catalogue"}],
                     "bullets": [cut(f"{r['experiment']}: {r['result']}", 115) for r in pick],
                     "footer": cut("IDs: " + ", ".join(r["id"] for r in mine), 230),
                     "notes": "\n".join(f"{r['id']} {r['experiment']}: {r['result']} ({r['route']}; {r['cohort']}; n={r['n']})" for r in mine),
                     "status": "backup"})
    write("07_ui_team.json", "Who did what (one slide per person)", 7, team)

    doc = []
    for src, finding, fig, route in dash.DOC_FINDINGS:
        f = {"title": cut(re.split(r"[:;(]", finding)[0], 40), "takeaway": finding, "figure": fig if fig.endswith(".png") else None,
             "route": route, "source": f"{src}; {fig}", "status": "final", "notes": f"From {src}. {finding}"}
        doc.append(spec_slide(f, f"WRITE-UP · {src}"))
    write("92_ui_writeup_findings.json", "Findings stated in the write-ups", 92, doc)

    cav = [re.sub("<[^>]+>", "", c) for c in dash.CAVEATS]
    write("93_ui_caveats.json", "Caveats before quoting a number", 93,
          [{"type": "bullets", "kicker": "CAVEATS · READ BEFORE QUOTING", "title": f"Caveats across slides ({i // 4 + 1} of {(len(cav) + 3) // 4})",
            "lede": "Apply these to every number in the deck.", "bullets": [cut(c, 115) for c in cav[i:i + 4]],
            "footer": "Source: results/final/CORRECTIONS.md; src/loops/dashboard.py section 11", "notes": " ".join(cav[i:i + 4]),
            "status": "appendix"} for i in range(0, len(cav), 4)])

    files = dash.tracked()
    cap = sb.caption_index(dash, rows)
    figs, seen = [], set()
    for p in sorted(files, key=lambda p: (p.startswith("FIGURES/"), p)):
        if p.endswith(".png") and p.startswith(("results/", "writeup/", "FIGURES/")) and "/pixel_deck/" not in p and files[p] not in seen:
            seen.add(files[p]); figs.append(p)
    import sys; sys.path.insert(0, str(ROOT))
    from src.compiled import collect_figures as cf  # Tab A's builder adds these as its figure library already
    blob = lambda q: files.get(q) or q
    have = {blob(q) for q in tab_figs | {src for _, src, _ in cf.M}}
    figs = [p for p in figs if blob(p) not in have]
    lib = []
    for p in sorted(figs, key=lambda p: (dash.owner_of(p), p)):
        folder = re.sub(r"/(analysis|figs?|plots?)$", "", p.rsplit("/", 1)[0])
        c = cap.get(p) or dash.folder_blurb(folder)[0]
        lib.append({"type": "figure", "kicker": cut(f"FIGURE · {dash.owner_of(p)} · {folder.replace('results/', '')}".upper(), 60),
                    "title": cut(sb.fig_title(p, c), 40), "lede": cut(c, 150) or "See the folder README for n and route.", "figure": p,
                    "stats": [], "bullets": [], "footer": cut(f"Source: {p}", 230), "notes": c or p,
                    "status": "appendix"})
    write("95_ui_all_figures.json", f"Remaining figures not in FIGURES/ ({len(lib)})", 95, lib)


if __name__ == "__main__":
    main()
