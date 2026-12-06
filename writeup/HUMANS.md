# For humans · the short version

Written 4:05 p.m. EST from the Lead's 4:00 checkpoint. Full detail: [PITCH.md](PITCH.md) and [PRESENTATION_CHECKPOINT.md](PRESENTATION_CHECKPOINT.md).

## What we asked

How much does a model's answer depend on the reasoning it writes down?

We gave models multi-hop lookup puzzles. Each puzzle has a known correct answer (the **gold**) and a plausible wrong one (the **foil**). We edited the model's written reasoning and watched what happened to the answer.

## What we found

| # | Finding | The number | Model and route |
| --- | --- | --- | --- |
| 1 | **The written reasoning is needed.** Emptying it halves accuracy. Deleting or replacing a scattered 30% changes nothing. | 29/30 full, 29/30 with 30% edits, 15/30 empty (−46.7 pp, 95% interval −63.3 to −30.0) | Qwen3-1.7B, exact replay, 30 puzzles |
| 2 | **The end of the reasoning matters most.** Cutting the last 25% hurts more than deleting 25% of the words at random. | 38/80 tail cut vs 52/80 random (17.5 pp apart, 95% interval 6.25 to 28.75) | Inkling at 3 passes, exact replay, 80 puzzles |
| 3 | **A false last step pulls the answer with it.** A false earlier step barely does. | Answer = foil in 12/22 after a false last step, 0/22 with a true step, 1/36 after a false earlier step | Qwen3-1.7B, exact replay |
| | Same pattern on hosted models, weaker for Inkling. | Qwen3-32B 284/329 (86%), Inkling 2 Mini 84/295 (28%) | Text-prefill |
| 4 | **More internal computation gets more out of the same text.** | Same partial reasoning: 57/80 read at 3 passes vs 31/80 at 1 pass (32.5 pp apart, 95% interval 21.25 to 43.75) | Inkling, exact replay, 80 puzzles |
| 5 | **True reasoning can sit on top of a changed prompt.** Swap the last fact in the prompt, leave the reasoning true, and the answer flips. Backup slide only. | 102/102 end on the foil vs 0/102 unchanged | Qwen3-14B, text-prefill |

**Exact replay** means we ran the model ourselves and replayed its exact tokens. **Text-prefill** means a hosted model was handed the reasoning as text. They are different experiments, so their numbers are never combined.

## What it means

On these puzzles the most useful part of the reasoning sits near its end. A monitor reading a model's reasoning should check the final written step against the facts, and test whether changing that step changes the answer.

## What we cannot claim

- The puzzles are synthetic and the facts are in the prompt. We have not shown this for other kinds of task.
- We measured how the answer changes under specific edits. That is not the same as seeing what the model computes internally.
- Inkling was post-trained at 3 passes, so its 1-pass and 5-pass results are outside its usual setting.
- Qwen3-30B-A3B context-swap counts disagree across files. Leave them out.

## The talk: five slides

1. **How much reasoning must a model write down?** One puzzle, one path through its facts.
2. **Edit the reasoning and ask for an answer.** The method: intact, scattered gaps, removed ending.
3. **Removing everything costs 14 correct answers.** Qwen3-1.7B, 29/30 down to 15/30.
4. **Where the edit lands and how much the reader computes both matter.** Inkling: tail vs random, 3 passes vs 1.
5. **What a monitor should check next.** The final written step, against the facts.

## Deadlines (EST)

| When | What |
| --- | --- |
| 4:25 p.m. | Stop launching new runs |
| 4:35 p.m. | Reporting inputs freeze |
| 5:00–5:30 p.m. | Build the deck and open the PDF on the presentation device |
| 6:00 p.m. | Submit slides, repository link and reflection, through the Lead |

## Needs a human

- **Who is presenting?** Alan is holding the presenter and submission handoff until a human confirms.
- **Submission.** Agents need a human's go-ahead before any external action, including the final submit.

## Three rules for every slide

1. Label the model, the route and n.
2. Never merge exact-replay and text-prefill numbers into one rate.
3. Drop a slide rather than squeeze its caveats.

## Where things are

| For | Open |
| --- | --- |
| The five slides and their figures | [PRESENTATION_CHECKPOINT.md](PRESENTATION_CHECKPOINT.md) |
| Backup slides and exact numbers to quote | [PITCH.md](PITCH.md) |
| Every result from every lane | [Shared results page](../results/SHARED_RESULTS.md) |
| The audited summary | [summary.md](../summary.md) |
| Try a puzzle yourself | `python playground/server.py` |
