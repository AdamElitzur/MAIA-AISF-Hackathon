# fig_headline: every plotted value

Figure: `compile/fig_headline.png` (2x2), single panels `compile/fig_headline_A.png` ... `_D.png`.
Script: `compile/fig_headline.py` (reads only committed CSVs; rerun from repo root with
`python results/injection/extensions/compile/fig_headline.py`). No model calls.
All arms: text route (OpenRouter assistant prefill, not exact replay), temperature 0. Inkling = Inkling 2 Mini @PrimeIntellect; Qwen = Qwen3-32B @DeepInfra.
Error bars: Wilson 95% on x/n as plotted. Pooled bars add calls across arms/studies; the same items can appear in
several pooled arms, so pooled Wilson intervals are narrower than an item-clustered interval would be.
Paths are relative to `results/injection/extensions/`.

## (A) No reasoning vs full reasoning, steps 4-8 pooled, by task (chance 25%)
| task | model | no reasoning (immediate) | full reasoning | source |
|---|---|---|---|---|
| lookup puzzles (synthetic, k=4,5 from `shared_or` + k=6,7,8 from `hard`) | Inkling | 77/150 (28+23+14+6+6) | 150/150 | capacity/accuracy_by_k.csv |
| same | Qwen | 61/150 (24+10+12+8+7) | 150/150 | capacity/accuracy_by_k.csv |
| arithmetic chains, k=4-8 | Inkling | 30/100 | 99/99 (1 capped trace excluded) | nonlookup/necessity_by_k.csv (row k=4-8) |
| same | Qwen | 37/100 | 100/100 | nonlookup/necessity_by_k.csv |
| ball swaps, k=4-8 | Inkling | 25/100 | 98/100 | statetrack/necessity_by_k.csv (row k=4-8) |
| same | Qwen | 26/100 | 100/100 | statetrack/necessity_by_k.csv |

Note: lookup immediate accuracy declines with k inside the pool (Inkling k=4 28/30 to k=8 6/30; Qwen k=4 24/30 to k=8 7/30);
the pool hides that slope. capacity/ fits k50 = 5.40 (Inkling) and 4.35 (Qwen) hops. Computed tasks are already near chance at k=2-3 (see the CSVs).

## (B) Cut chain (3 hops left, answer forced) vs the same 3 hops asked fresh (no reasoning)
Lookup puzzles, Adam's frozen held-out items k=5-8, derived cuts, paired items within each model.
| model @provider | cut + forced | fresh | fresh - cut (paired bootstrap, from source) | source |
|---|---|---|---|---|
| Inkling 2 Mini @PrimeIntellect | 34/63 | 61/63 | +43 pp [+30,+56] | replicate/by_condition.csv |
| Qwen3-32B @DeepInfra | 30/70 | 54/70 | +34 pp [+21,+47] | replicate/by_condition.csv |
| Qwen3-14B @DeepInfra | 28/60 | 45/60 | +28 pp [+12,+43] | thirdmodel/by_condition.csv |
| Qwen3.5-9B @PrimeIntellect | 19/60 | 35/60 | +27 pp [+13,+40] | thirdmodel/by_condition.csv |
| GLM-4.5-Air @Z.AI | 14/40 (11 unparsed, scored wrong) | 29/40 | +38 pp [+22,+55]; parsed-only n=29: +28 pp [+10,+48] | otherfam/by_condition.csv |
| Llama-3.3-70B @Groq (visible reasoning) | 28/40 | 39/40 | +28 pp [+15,+42] | visible/visible.csv |
| Phi-4 @DeepInfra (visible reasoning) | 12/40 | 34/40 | +55 pp [+38,+72] | visible/visible.csv |

Separate cohorts (20, 15, 10, 10 items per k); not pooled. At 2 hops left the gap shrinks (e.g. Phi-4 36/40 vs 38/40, +5 pp [-5,+15]).

## (C) Own correct trace cut one hop before the answer (final entity not written), answer forced
Lookup, frozen held-out items k=5-8. Correct / n, pooled over arms and studies as listed.
| bar | Inkling | Qwen | arms pooled (Inkling; Qwen) | sources |
|---|---|---|---|---|
| unedited | 68/72 | 71/72 | punct A unedited 18/20; 20/20 + lang en 19/20; 20/20 + whichname unedited 31/32; 31/32 | punct/punct.csv, lang/lang.csv, whichname/whichname.csv |
| wording changed (punctuation, language) | 130/140 | 138/140 | punct A no_punct 18; 20, punct_to_period 18; 20, punct_shuffled 18; 20, one_line_no_punct 19; 20 (each /20) + lang es_dict 19; 20, zh_dict 19; 20, es_full 19; 18 (each /20) | punct/punct.csv, lang/lang.csv |
| names broken (all chain names reversed in reasoning only) | 30/52 | 26/52 | lang ent_rev 11/20; 9/20 + whichname all_cot 19/32; 17/32 | lang/lang.csv, whichname/whichname.csv |
| names reversed in reasoning AND prompt | 30/32 | 30/32 | whichname all_both | whichname/whichname.csv |
| empty reasoning (floor) | 26/52 | 13/52 | lang empty 11/20; 6/20 + whichname empty 15/32; 7/32 | lang/lang.csv, whichname/whichname.csv |

Excluded on purpose: punct letter-deletion control (18/20; 19/20, it damages names), punct part B arithmetic (unedited already at chance 4/15),
lang es_cont (continuation arm). Qwen es_full 18/20: the 2 misses are items where the translation dropped the reasoning (lang/FINDINGS.md).
Single-name arms not plotted (whichname): last name reversed in reasoning only 29/32; 28/32; earlier names only 30/32; 30/32;
last name reversed in prompt only 30/32; 25/32 (Qwen -19 pp [-34,-3], the only single-name effect that excludes 0).
The punct/lang/whichname item sets overlap (all draw from replicate traces), so pooled n counts calls, not distinct items.

## (D) Final answer follows the false content (foil rate; 0 = always repaired)
| bar | Inkling | Qwen | condition | source |
|---|---|---|---|---|
| one false step, reasoning continued | 21/359 | 4/358 | synthetic items, current shards, one row per item; derived from the `note` column "one row per item: 338/359" and "354/358" not followed. Row-level: 65/1,109 and 20/1,120 | stats/claims.csv (claim "single false step: not followed (corrected)") |
| one false step, continued | 1/32 | 1/32 | chaindose dose 1, synthetic k=7-8, 600-token continuation | chaindose/dose_table.csv |
| 2-4 consistent false steps, continued | 33/96 (11+10+12) | 34/95 (13+11+10) | chaindose doses 2,3,4 pooled; the same 32 items at each dose | chaindose/dose_table.csv |
| false last step in own trace, answer forced at once | 23/32 | 30/32 | dcreal arm A_force (hop k-1 renamed to the foil entity) | dcreal/dcreal.csv |
| same, continue 400 tokens then force | 4/32 | 6/32 | dcreal arm B_cont_cf (no cue) | dcreal/dcreal.csv |

Notes: chaindose dose 2 minus dose 1 is +31 pp [+16,+47] (Inkling) and +38 pp [+22,+53] (Qwen); doses 3-4 add nothing (plateau).
Qwen doses 2-4: 64/95 continuations needed a forced readout after 600 tokens (chaindose/FINDINGS.md).
stats/claims.csv: Inkling single-step foil rate rises with k (k=7 34/177 row-level), so the pooled 21/359 mixes easy and hard items.

## Where the newer results change earlier claims
- "One false step is corrected ~98%" (dynamics/): stats/ recomputed on final shards gives Inkling 65/1,109 followed (94.1% corrected; one-row-per-item 338/359). Still mostly repaired, but not 98% for Inkling.
- beforeafter/ (constructed chains, continued) reported the double-check sentence cutting Inkling foil 24/25 to 0/25. dcreal/ (own traces) finds continuing alone already brings foil to 4/32 (Inkling) and 6/32 (Qwen); the written cue with an immediately forced answer barely helps (19/32, 29/32). The big cue effect in beforeafter depends on constructed prefixes that the model does not repair on its own. Different prefixes, not a paired comparison.
- "The answer reads the last written entity" (lang/, punct/): whichname/ shows no single name carries the answer (reversing only the last name, or only the earlier names, in the reasoning costs 1-3 of 32), and reversing all names in both reasoning and prompt costs almost nothing (30/32). The damage comes from names that no longer match the prompt.
