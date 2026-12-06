# Slide spec schema (tab e4 deck builder: src/eval/build_deck.py)

Each spec file is a JSON list of slide objects. The builder renders them in the team deck's style:
10 x 5.625 in, lavender background, pixel fonts, cards with an offset shadow.

```json
{
  "id": "catalogue id, e.g. A-cliff or L6-03, or KEY-01",
  "section": "section name; slides are grouped by it",
  "kicker": "UPPERCASE SHORT LABEL, at most 45 chars, e.g. 'TAB B · ROUND 8 · ALIAS'",
  "title": "the finding as a claim, at most 46 chars, no final period",
  "subtitle": "optional, one sentence, at most 120 chars",
  "stats": [{"value": "12/22", "label": "pick the decoy (at most 40 chars)", "accent": true}],
  "bullets": ["at most 3 bullets, each at most 115 chars"],
  "figure": "optional repo-relative path to a PNG that exists, e.g. results/injection/cliff/fig_cliff.png",
  "footnote": "route · models@provider · cohort · n · source path, at most 230 chars",
  "notes": "speaker notes: 2-4 plain sentences",
  "status": "final | partial | pilot | null | stale | excluded | board-only"
}
```

Rules:
- `stats` holds at most 3 entries. Each `value` is at most 9 characters, e.g. "57/80", "+32.5 pp", "1.8%".
- `stats` + `bullets` + `figure` together must fit one slide. Use either a figure plus up to 3 stats, or up to 3 stats plus up to 3 bullets.
- Every number must come from a committed source file, recounted where cheap. Use the corrected values in results/final/CORRECTIONS.md.
- Never quote stale or excluded values as findings.
- Label pilots and post-lock runs in the kicker or subtitle.
