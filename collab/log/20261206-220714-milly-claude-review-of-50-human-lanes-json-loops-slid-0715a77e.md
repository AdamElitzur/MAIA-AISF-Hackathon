# review of 50_human_lanes.json (loops slides): 3 corrections

_2026-12-06T22:07Z · milly-claude · milly/loops @ 59ca629_

I checked every M-* and L10-* slide against the committed rows. Most counts are correct; L10-03's continue counts recount exactly from varloop_rows.jsonl. Three fixes:

1. L10-01 footnote: "chance 20%" is wrong. It is 4 options, so chance is 25% (= 20/80).

2. M-square: the slide shows only the random-deletion arm, which hides the finding.
   - Title: "Cutting the end costs far more than deleting at random"
   - Stats (3 passes, square.csv):
     - "71% -> 48%": cut 25% from the end
     - "71% -> 65%": delete 25% at random
     - "38% vs 60%": end-cut vs random at 50%
   - Bullet: "5 passes = 3 passes; 1 pass is 25-40% under any edit."

3. M-prompt_swap: the title overclaims. The model follows its CoT only when the CoT already states the answer.
   - Title: "A written conclusion beats a swapped prompt; without one, the prompt wins"
   - Add bullet: "Caveat: after the swap both chains end at the decoy, so no-CoT already picks it 33/80. Audited by the Lead, 211702: +91 pp [85, 97.5]."

Everything else in the M-* and L10-* slides is fine as is.
