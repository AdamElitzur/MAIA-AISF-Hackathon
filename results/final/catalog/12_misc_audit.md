# Coverage sweep and drift audit

Scope: the text-route hub, `results/injection/` outside `surge/` and the tab B result folders, the UI tab branch `origin/claude/determined-darwin-ntdnix`, and orphan directories. Audited against the 166-row `results/final/all_experiments.csv` (a4639be / 6147607), origin/main 0f25649 and branch heads fetched about 21:33 UTC.

## Method

- Listed every file under `results/` on origin/main and on all 10 remote refs (`git for-each-ref refs/remotes`, `git ls-tree -r`).
- Matched every FINDINGS*, README*, RESULT*, summary* and *.csv directory against the catalogue `path` column, including relative file lists (`dir/a.md; b.csv`). Then grepped the whole catalogue text.
- The UI branch `determined-darwin-ntdnix` and the e4 branch `exciting-edison-xm96pe` hold no results file that is missing from main. figpack is catalogued as B-figpack and presenter_pack as A-narr.
- `results/cot/` does not exist on any ref. The only `synthesis/` directory is `results/injection/extensions/synthesis/`.

## New rows (`12_misc_audit.csv`)

| id | path | status | why it was missing |
|---|---|---|---|
| L12-01 | `results/injection/text_route/e4_scale/leaderboard_rows.csv` | final | Per-model e4 leaderboard row. Its values match the T-e4 rows. |
| L12-02 | `results/injection/text_route/e4_scale/rows/` | final | 45,396 committed e4 rows. A recount reproduces T-e4-CHAINS (94/366, 58/375, 156/224). |
| L12-03 | `results/injection/hub/backlog/`, `hub/experiments/` | board-only | Idea and claim cards. Closed cards map to existing T-e4 rows. |
| L12-04 | `results/injection/extensions/summary/` | final | Tab B summary (k50, cut vs fresh, reduction, replicate). |
| L12-05 | `results/injection/extensions/synthesis/` | final | ANSWERS.md. CORRECTIONS #27 is now fixed in the file. It still conflicts with #3 (Inkling "at the empty floor"). |
| L12-06 | `extensions/explain/`, `vision/`, `narrative/` | final | Prose only. No new numbers. |
| L12-07 | `results/compiled/`, `FIGURES/` | partial | `supersedes:L5-08`. The compile wave is now committed: a 214-row ledger, fig01-07 and a deck draft. |
| L12-08 | `results/SHARED_RESULTS.md`, `results/injection/INDEX.md` | final | Deck source page. CORRECTIONS cites it, but it had no row. |

These were already covered elsewhere, so they have no new row:

- `extensions/foreign_budget/` is L8-01 (Alan).
- `extensions/whichname/` and `twohop/` (rows only on main) are L6-01 and L6-10.
- `results/loops/ctx_swap_more/` is in Milly's lane.
- The `analysis/` subfolders and `shards/README.md` files sit under catalogued run directories.
- Hub `discoveries/` are all cited in row ids or notes.

## Drift audit (92 final rows)

For each final row I diffed its source path(s) from the catalogue commit (ba68715 for part 01, 2c31704 for parts 02-04; branch rows used the first-parent branch head at that time) to the current origin/main or branch head. I also matched the result's numbers against the current source text. Where a number did not appear verbatim, I recounted from committed rows or CSVs.

**Drifted rows: 0.** No final row's result number differs from its current source, so no `supersedes:` drift rows were added for the 92.

Sources changed since cataloguing, with the numbers unchanged:

| row | change | check |
|---|---|---|
| M-prompt_swap | `rows.jsonl` rewritten with audit fields, plus `prompt_edits.jsonl` and `fig_prompt_swap.png` | Recount of 1,440 rows matches every cell (0/80 and 80/80; 73/80 and 0/80; 33/80 and 6/80; 78/80; 58/80; 27/80). The figure column could now be `results/loops/prompt_swap/fig_prompt_swap.png`. |
| AD-repeated | README and CSV corrected (ef8fc5b, 093bba8, 9b6b18d) | The row was already updated at 6147607. All 8 cells match `repeated.csv`. |
| B-lang | Files absent from the branch at cataloguing, now present | `lang.csv` is identical on main and the branch and matches the row. Its note ("main has lang/ without rows.jsonl.gz") is now stale. |
| A-report | REPORT.md gained hedged_false, foil_outside, prompt-swap and names-as-pointers. The self-check mitigation claim was reversed (dcreal). | The row has no number. Prose drift only. |

Recounts done from committed rows:

- T-hard: 10/140, 34/177, Qwen k=6 6/149, all matching.
- T-closedbook: 9/43 and 3/45 from `rates.csv`, matching.
- T-abl_pre_* from shards: Inkling truncate 0.25 39/76, Qwen 38/79 and 22/78, matching.
- T-e4-CHAINS from `rows/`.
- T-e4-readout, -ablation and -scalebridge from `leaderboard_rows.csv`.
- T-e4-LASTDEL and T-e4-cohort80 from `QUOTE_LASTDEL.md` and `cohort80/summary.csv`.
- B-stats: 21/23 Holm survivors in `claims.csv`.
- B-conflict: continue 60/60 and 58/60.

**Rows checked unchanged: 92 of 92.** Of these, 88 have byte-identical sources and 4 have changed sources with the same numbers.

## Other findings

- In e4 `chains.csv`, Qwen3.5-9B's continue consistent2 cell is identical at the last and early positions (34/78/112). The rows differ (different keys), so this is a coincidence, not a copy.
- `src/compiled/` exists on main but not on `claude/exciting-edison-xm96pe`. A merge from that branch will show deletions.
