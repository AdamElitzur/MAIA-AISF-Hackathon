# finding: surge/recovery_latency — Inkling corrects faster (9 vs 16 words) but less explicitly (62% vs 99% marker)

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ 45363c2_

# recovery_latency: how fast and how explicit is correction of a false intermediate?

**Question.** After a false intermediate is planted in the CoT and the model continues (regen=`continue`), how many words pass before the true entity is first written, does an explicit error marker come first, and is the false entity repeated first? Is Inkling's correction faster or more explicit than Qwen's?

**Setup.** Runs shared_or, hard, adam_heldout, lb_inkling2mini, lb_qwen3_32b (pooled; item ids can recur across runs, treated as separate by run). Rows: op `wrong_intermediate` (Inkling n=1580, Qwen3-32B n=1571) and `repeat_override` (1140 / 1137), regen `continue`, error-free. True/false entity = `wrong_swaps` entry at the row's hop. Latency = whitespace words in `continuation` before the first string occurrence of the true entity (None if never written). Marker = regex `wait|actually|re-read|mistake|let me check|hmm|check:|oops|no,` matched anywhere before the true entity. "Wrong first" = false entity appears in the continuation before the true one (or true never appears). Outcome from the `outcome` field (correct / followed). CIs: item bootstrap (2000 resamples, seed 0) over (run,item) clusters. k bins: <=2, 3-4, >=5 (lb runs go to k=8).

## Table (wrong_intermediate; full tables incl. repeat_override in tables.md)

| model | k | n | n true written | median words to true [CI] | explicit before it [CI] | false repeated first |
|---|---|---|---|---|---|---|
| Inkling | all | 1580 | 1412 | 9 [9,9] | 62% [59,65] | 35% |
| Inkling | <=2 | 80 | 80 | 9 [8,9] | 88% [80,94] | 8% |
| Inkling | 3-4 | 400 | 398 | 8 [8,9] | 68% [62,73] | 25% |
| Inkling | >=5 | 1100 | 934 | 10 [9,15] | 58% [54,62] | 40% |
| Qwen3-32B | all | 1571 | 1514 | 16 [16,17] | 99% [98,99] | 13% |
| Qwen3-32B | <=2 | 80 | 80 | 18 [17,19] | 100% | 30% |
| Qwen3-32B | 3-4 | 399 | 397 | 17 [17,18] | 100% | 10% |
| Qwen3-32B | >=5 | 1092 | 1037 | 14 [14,14] | 98% [97,99] | 13% |

Corrected vs followed (wrong_intermediate): Inkling corrected median 9 words (n=1411); Inkling followed n=117, the true entity was never written in any (latency undefined, censored). Qwen corrected median 16 (n=1511); Qwen followed n=33, only 2 ever wrote the true entity (late, ~194 words). So "latency" for followed cases is essentially infinite: failure = never surfacing the true entity.

repeat_override (marker pre-seeded by the edit "Wait, no:" so interpret with care): Inkling median 12 words, 64% explicit, 51% false-first; Qwen 16 words, 98% explicit, 28% false-first. Inkling followed (n=206) mostly never writes the true entity (48/206), and when it does it is slower (33 words) and 31% explicit.

Paired comparison (same item and hop, both corrected): n=1361, Inkling faster in 63%, ties 1%, median difference -5 words.

## Claim
- Inkling corrects **faster** (median 9 vs 16 words; faster in 63% of paired cases) but **less explicitly**: 62% of its corrections have a marker before the true entity vs 99% for Qwen, and it restates the false entity first more often (35% vs 13%). Qwen almost always opens with "Wait, no..." / "Let me check", then states the fact; Inkling often silently writes the right fact ("Kagal located in...") or re-derives it.
- Explicitness for Inkling declines with k (88% at k<=2, 58% at k>=5); Qwen stays at ~99-100%. Latency does not grow with k for either model.
- Failure (followed) is a never-written-true-entity event, not a slow correction.

## Caveats
- Marker regex is crude (includes "no," and "check:"); the Inkling "silent" share may include corrections signalled in other ways. The Qwen near-100% partly reflects the continuation convention (it starts with "Wait").
- Words are whitespace tokens; Qwen writes longer, chattier sentences, so word latency partly reflects verbosity. Latency counts from the splice point, and the true entity could be present earlier in the pre-edit text (not counted).
- Substring match on entity names; k<=2 bins are small (n=80). Bootstrap CIs on medians are very tight/degenerate because of heavy ties in the integer latency. Pooled across runs; hops and prompt variants are mixed. Followed groups for Qwen are small (n=33).
- Examples below are the first rows in file order (not randomly sampled).

## Command
`python3 src/surge/recovery_latency.py` (writes tables.md and recovery_latency.png here).

## Examples

- **Inkling** [shared_or syn-k2-0000 hop1 correct, lat=7]: `"Wait no: Pabrafi born in city of Kagal. City of Kagal located in Dortornuia. So country = Dortornuia. Option A.\n\nNeed ensure no trick: Brari/Momarne/Anta irrelevant. Pabrafi born in Kagal; Kagal in Dortornuia. Answer A.\n\nNeed final with step-by-step maybe brief. End exactly 'Answer: A'. Ensure last "`
- **Inkling** [shared_or syn-k2-0038 hop1 correct, lat=9]: `'Wait fact says Dorco was born in city of Galmi. Check: "Dorco was born in the city of Galmi." Yes. City where Dorco was born = Galmi. Galmi located in Minekaia. So country = Minekaia. Option A.\n\nNeed ensure no trick: Hunu born Ostostvi; Ostostvi in Marnuvelia. Torneor born Kelviren; Kelviren in Dork'`
- **Inkling** [shared_or syn-k2-0028 hop1 correct, lat=6]: `'Wait, no: Jofi was born in Pamar. Let me re-read.\n\n"Jofi was born in the city of Pamar." Yes.\n\nPamar is located in Viririia.\n\nSo the country is Viririia. Option D.\n\nLet me double check: The question asks country where city where Jofi was born is located. Jofi born in Pamar. Pamar located in Viririia'`
- **Inkling** [shared_or syn-k5-0028 hop1 followed, lat=None]: `"City of Pajo located in Tordorriia. Country = Tordorriia. Official language of Tordorriia = Dordorluish. Dordorluish language is written in Zencoic script. Zencoic script invented by Orfi. Answer C.\n\nNeed final with step-by-step and end exact 'Answer: C'. Ensure no extra after answer. Could include "`
- **Qwen3-32B** [shared_or syn-k2-0005 hop1 correct, lat=5]: `"Wait, no, the city of Kelkel is in Orpaia. So since Brane was born in Kelkel, which is in Orpaia, the country is Orpaia. Let me check the options again. The options are A) Tataia, B) Orpaia, C) Orkaluia, D) Joisloia. So the answer should be B) Orpaia. Let me make sure there's no other info that coul"`
- **Qwen3-32B** [shared_or syn-k2-0033 hop1 correct, lat=8]: `'Wait, no, wait. Wait, Coka was born in Marlone. The city of Marlone is located in Nukaia. So the answer should be Nukaia. Let me check again.\n\nCoka\'s birth city is Marlone. The fact says "The city of Marlone is located in Nukaia." So the country is Nukaia. The options are A) Nukaia, so the answer is'`
- **Qwen3-32B** [shared_or syn-k2-0040 hop1 correct, lat=16]: `'Wait, no, let me check again. The facts say: "Conu was born in the city of Dorbra." Oh right, Conu\'s birthplace is Dorbra. Then I need to find out which country Dorbra is in. \n\nLooking at the list again, there\'s a fact that says "The city of Dorbra is located in Galancoia." So if Dorbra is in Galanc'`
- **Qwen3-32B** [shared_or syn-k4-0000 hop2 followed, lat=None]: `'So the country in question here is Lotorvelia.\n\nNext, I need to find the official language of Lotorvelia. The facts mention that the official language of Lotorvelia is Vitaish. Now, I have to find out which script is used for the Vitaish language. Looking at the facts again, the Vitaish language is '`