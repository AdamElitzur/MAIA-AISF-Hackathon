# Injection-lane research hub (Francesco's tabs + sub-agents)

An automated loop: **discoveries -> brainstorm -> backlog -> experiments -> discoveries**. One file per item so parallel tabs never conflict. Every file starts with a status line.

| Folder | One file per | Who writes |
|---|---|---|
| `discoveries/` | a measured result worth building on (numbers, n, route, command, shard path) | whoever measured it |
| `backlog/` | an experiment idea: hypothesis, smallest test, readout, what result would change our mind, cost | anyone; brainstorm output goes here |
| `experiments/` | a claimed/running/finished backlog item: owner tab, run ID, status, results, link to discovery | the tab running it |

**Protocol**
1. Before starting, claim a backlog item by creating `experiments/<same-slug>.md` with `status: running`, owner (`tab A`, `tab e4`, ...), run ID. Push immediately.
2. Results go to `results/injection/text_route/<run>/` (shards + scorer output) or `results/injection/exact/<run>/`.
3. A finished experiment writes a new `discoveries/<ts>-<slug>.md` and flips its `experiments/` file to `status: done` with the headline.
4. Post one board note per discovery (`scripts/collab note "finding: ..."`) and publish it to `main` so the other lanes see it.
5. Every number states route (`or_text_prefill` = text-conditioned; `exact` = token-ID replay), model+provider, n, and CI where computed.
