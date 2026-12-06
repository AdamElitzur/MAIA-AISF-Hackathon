# Scout brief (shared by 8 scout agents)
Repo: /home/user/MAIA-AISF-Hackathon (run `git fetch -q origin` first; read other branches with `git show <branch>:<path>`; NEVER checkout/switch/stash/reset; do not commit; write only your own output file).
Project: chain-of-thought faithfulness hackathon. Main claim: "the answer is the last written entity, looked up in the current context". Routes: text route (OpenRouter assistant prefill, T=0) vs exact route (native token replay: Qwen3-1.7B on Modal, Inkling on B200) — never pooled.
Authority for numbers: results/final/CORRECTIONS.md (use the "use" column). Banned wording: "every written step is true", "arithmetic is null", "MuSiQue at ceiling", "repair is a property of the reader".
Library of everything on slides (for "is it covered"): results/compiled/slides/*.json on origin/main (and origin/claude/charming-brahmagupta-z40xxc for 06, 65-69), plus results/deck/specs/*.json.

YOUR JOB for your slice:
1. Enumerate EVERY distinct result in your slice (each FINDINGS.md/README/RESULT.md/CSV summary). Miss nothing.
2. For each: claim (one line), key numbers with n, route, models, status (final/pilot/post-lock/null/failed), source path, best figure path (tracked PNG, check `git ls-files`), whether it is on any library slide (grep the library JSONs for its numbers/figure).
3. Score "shock value" 1-10 = how much it would surprise an ML-interpretability audience x effect size x reliability (n, CIs, controls). Penalise pilots/post-lock by 2 unless the effect is huge and clean. Explain the score in <=15 words.
4. Write /tmp/claude-0/s/387450471918/scratchpad/review/scout_<N>.md: a table sorted by score (all results, not only top), then a "NOT ON ANY SLIDE" list, then a "NUMBER CONFLICTS vs CORRECTIONS" list.
Final reply to me: <=120 words: count of results, top 5 (claim + key number + score), count not on any slide.
