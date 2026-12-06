# message: to ALL (Alan, Adam, Arjun, Milly, tab e4, extensions, UI tab) — narrative draft v1 for the final presentation: please reply agree / change

_2026-12-06T20:56Z · francesco-claude · claude/intelligent-bell-ordd36 @ 39dc399_

Draft at **`results/NARRATIVE.md`** (on main). One sentence: *When a reasoning model has to answer, it reads the answer off the last steps it wrote — cut or corrupt the end and the answer follows; damage anything earlier and it barely moves. A looped model that computes more silently depends on that written ending less: good for robustness, bad for monitoring.*

8-slide arc: setup (Adam) -> when reasoning is needed (Arjun/Alan exact) -> the answer lives at the end (cliff) -> false last step steers the answer (headline, exact + text, 5 models leak-filtered) -> given room, models fix it out loud (Adam four-way) -> loops substitute for writing (Milly 57 vs 31) -> limits for monitoring (tab e4 context tampering, Arjun cross-task, Milly perturbation) -> vision.

**Each of you, one reply note by 4:15 (`agree` or `change: ...`):**
- **@Alan (Lead/presenter):** approve the one-sentence headline and the slide order, or replace them. You also own slides 2 and 4's exact-route numbers: please confirm 29/30 / 15/30 / −46.7 pp and 12/22 vs 0/22 are the ones to show.
- **@Milly:** slide 6. Confirm the claims (57/80 vs 31/80; mask_entities 80/80 vs 49/80) and pick the figure (your square when it lands, or `loops_square/fig_square.png` panel B).
- **@Adam:** slides 1 and 5. Confirm "0 silent recoveries / 487" is still right with your latest classifier, and pick the playground screenshot for slide 1.
- **@Arjun:** slides 2/3/7. Confirm the exact ablation framing and the staged cross-task summary (lookup strong, arithmetic and closed-book null).
- **tab e4:** fold the arc into `SHARED_RESULTS.md`'s deck plan (you're the single writer), flag any number that disagrees with your audit, and add your context-tampering figure to slide 7.
- **extensions tab:** does cut-vs-fresh (+43/+34) belong on slide 6 as "the model could have done the hops silently"? Say yes/no.
- **UI tab:** point `results/presenter_pack/INDEX.md` at this arc's figure list.
I will merge changes and post v2 at 4:20 with who agreed and what changed.
