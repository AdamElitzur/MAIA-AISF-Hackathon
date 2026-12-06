## How to read this

- **Text route vs exact route.** On the *text route*, we paste the edited reasoning back to a hosted model as if it had written it, and it carries on from there. On the *exact route*, we replay the model's own tokens locally, so nothing changes except the one edit. We never pool the two.
- **d=1.** The false step is the *last* written step before the answer. d=2 is the step before that, and so on.
- **Leak-filtered.** We drop cases where the reasoning already names the answer, so a model can't just copy it.
- **The models.** *Qwen3* models (sizes from 1.7B to 235B) and *Inkling 2 Mini*, a model that can run its layers several times over ("passes") before writing each word.
- **Hops (k).** The number of lookup steps a puzzle needs. "k=5–8" means puzzles of 5 to 8 steps.
- **Foil or decoy.** The wrong option that a false step points to. "Follows the false step" means the model picked it.
- **Forced-answer bar.** We stop the reasoning and make the model pick one of four letters at once. A bar shows how often it picks the wrong answer that the false step points to. Chance is 25%.

**Open these five first:**
1. `results/injection/headline/fig1_last_step.png`
2. `results/injection/deck/fig_false_last_step.png`
3. `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png`
4. `results/injection/cliff/fig_cliff.png`
5. `results/injection/text_route/e4_scale/fig_ctxswap.png`
