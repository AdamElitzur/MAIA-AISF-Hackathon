# Brief: write finding slides for the MAIA x AISF hackathon slide bank

Repo: /home/user/MAIA-AISF-Hackathon (main @ ce1a740). READ ONLY: do not edit, commit or push anything in the repo.
Project: we edit models' written chain-of-thought (CoT) on fictional multi-hop lookup puzzles (4 options, chance 25%) and force an answer, to see which part of the written reasoning the answer depends on. Routes: "text" = OpenRouter assistant prefill; "exact" = native token replay (Qwen3-1.7B on Modal, Inkling 2 Mini loops on B200). Never pool routes.

Key sources (read what is relevant to your area):
- results/final/all_experiments.csv (212 rows: id, owner, experiment, path, models, route, cohort, n, result, ci, control, figure, command, status, notes)
- results/final/FINAL_RESULTS.md and results/final/0[1-4]_*.md, results/final/CORRECTIONS.md (corrected values WIN over anything else)
- results/SHARED_RESULTS.md (Deck plan v2 + findings), results/NARRATIVE.md, results/injection/writeup/REPORT.md
- results/injection/extensions/RESEARCH.md, extensions/compile/LEDGER.md, extensions/summary/SUMMARY.md
- FIGURES/README.md (captions + source path per figure), the RESULT.md/README.md in each result folder
- results/compiled/HUMAN_SUMMARY.md

Task: for YOUR AREA (below), produce one slide per distinct finding/experiment (aim for completeness: every final, partial, pilot and null experiment in your area gets a slide; stale/excluded/failed ones get one combined "what did not work" slide). Verify every number against the result folder's own file (RESULT.md/README.md/summary.csv) and CORRECTIONS.md. If sources disagree, use the corrected / most recent value and say so in "caveat".

Write a JSON array to results/presenter_pack/slide_bank_parts/<your-tab>.json on main (one file per tab, you are its single writer). Each element:
{
 "id": "short-slug",
 "area": "<your area name>",
 "kicker": "SHORT UPPERCASE LABEL, e.g. STEP 2 · THE HEADLINE (max 40 chars)",
 "title": "the one message, max 9 words, no trailing period",
 "takeaway": "one plain-English sentence a non-expert understands (max 30 words)",
 "stats": [{"value": "12/22", "label": "short label (max 6 words)"}],   // 1-3 big numbers, exactly as in source
 "bullets": ["max 3 bullets, each max 18 words, with n"],
 "figure": "repo-relative path to the best existing .png for this finding (must exist: check with ls), or null",
 "route": "text | exact | both | n/a",
 "models": "e.g. Qwen3-32B, Inkling 2 Mini",
 "cohort": "items and k range, n",
 "status": "final | partial | pilot | null | stale | excluded | failed",
 "owner": "Adam | Alan | Arjun | Francesco | Milly",
 "source": "repo-relative path of the file the numbers come from",
 "catalogue_ids": ["ids from all_experiments.csv this slide covers"],
 "caveat": "one short line or empty",
 "notes": "speaker notes, 2-4 plain sentences"
}
Order the array as a talk would (strongest first). Use plain words; gloss jargon. Return to me (final message) only: the output path, the number of slides, the catalogue ids you covered, and any catalogue rows in your area you could not cover and why. Keep the final message under 250 words.
