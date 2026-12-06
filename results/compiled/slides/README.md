# Slide specs → PowerPoint

Each `NN_name.json` here is one section of the results library deck. `python -m src.compiled.build_pptx` turns all of them into
`results/compiled/deck/MAIA_results_library.pptx`, in the style of the team deck (lavender background, Silkscreen titles, cards with offset shadows),
so slides can be imported straight into the final presentation. `MAIA_all_figures.pptx` (every curated figure, one per slide) is built from `FIGURES/`.

## Schema
```json
{
  "section": "False last step",
  "order": 30,
  "owner": "tab A",
  "slides": [
    {
      "type": "figure",
      "kicker": "RESULT · TEXT ROUTE · 200 PUZZLES",
      "title": "False last step: answer follows",
      "lede": "Swap the last written step for a wrong name and force an answer.",
      "figure": "results/compiled/figs/fig01_hero.png",
      "stats": [{"label": "QWEN3-32B", "big": "85%", "sub": "163 of 191 puzzles", "accent": true}],
      "bullets": ["One step earlier: 1%.", "True-step control: 0%."],
      "footer": "Text route (OpenRouter prefill), Adam held-out k=5-8, item bootstrap 95%. Source: results/injection/surge/h58_locality/RESULT.md",
      "notes": "Speaker notes, 40-90 words, plain language.",
      "status": "headline"
    }
  ]
}
```
- `type`: `figure` (figure left, stats/bullets right), `stats` (2-4 big-number cards, no figure), `bullets` (text card only), `section` (divider: title + lede only).
- Limits (the fonts are wide): `kicker` ≤ 60 chars, UPPERCASE; `title` ≤ 40 chars, no final period; `lede` ≤ 150; each bullet ≤ 115 chars, ≤ 4 bullets;
  ≤ 3 stats on a `figure` slide (≤ 2 if it also has bullets), ≤ 4 on a `stats` slide; `stats.big` ≤ 9 chars; `stats.label` ≤ 30 chars UPPERCASE; `stats.sub` ≤ 60; `footer` ≤ 230.
- `figure`: repo-relative PNG that exists on main. One figure per slide. A result with several figures gets several slides.
- `status`: `headline`, `backup`, `appendix`, `null`, `pilot`, `failed`, `post-lock`. Shown as a small tag on the slide.
- `accent: true` colours the big number coral (use for the key number only).

## Content rules
- One message per slide. The title is the claim.
- Every number must come from a primary source file (RESULT.md, FINDINGS.md, CSV, rows), with n and route in the footer. Text route = OpenRouter prefill; exact = token replay. Never pool them.
- Apply `results/compiled/CLAIMS_CHECK.md` and `results/final/CORRECTIONS.md`. Banned: "every written step is true", "arithmetic is null", "MuSiQue at ceiling", "repair is a property of the reader".
- Nulls, pilots and failed runs get slides too, tagged with their status.
