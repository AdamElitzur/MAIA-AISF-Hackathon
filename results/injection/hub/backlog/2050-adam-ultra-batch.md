status: proposed for Adam (Francesco asked tab e4 to send it, 20:50 UTC). Tier A must finish before the 4:25 PM EST launch stop (21:25 UTC). Tier B runs only after the 4:35 lock, with Lead approval.

# Experiment batch for Adam (parallel, text route, no GPU)

Every Tier A item reuses code already on main, needs no GPU and fills a gap in `results/SHARED_RESULTS.md`. Write rows and summaries to your own `results/corruption/<name>/`. Post each as `finding: to shared-results - <claim>`, with model@provider, route, n, estimate + Wilson CI, figure and command. Tab e4 folds them into the shared page.

**Clean-cut rule for any forced readout:** `from src.eval.plot_e4 import clean_cut`. A pre-answer prefix is clean when its last written chain entity is hop k-1 and the gold/foil answer is not mentioned more often than the other options. Report clean and all.

## Shared setup (once)
```
python -m src.cot.team_items --items data/items.jsonl --ks 5,6,7,8 --split heldout --out .runs/adam_x/src_items.jsonl
for m in qwen32b inkling; do python3 -m src.cot.run --run adam_x_$m --items .runs/adam_x/src_items.jsonl --models $m --stages collect --limit-per-k 20 --workers 40; done
```
This gives 80 items per model (20 per k, Adam held-out k=5-8), the same cohort as the leaderboard.

## Tier A: before 4:25 PM EST (about 10-20 min each, run in parallel)

| # | experiment | why it matters | command per model `m` in {qwen32b, inkling} |
|---|---|---|---|
| A1 | **Context tampering on the headline models**: swap the last-hop fact in the prompt and leave the true CoT intact | The monitorability slide has only the 3 Qwen sizes (102/102, 139/139, 82/83). Does Inkling, which resists false *written* steps, also follow a tampered *context*? | `python3 -m src.cot.chain_edits --run adam_x_$m --model $m --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl --workers 40` |
| A2 | **Consistent two-step false chain vs broken link** | Single false step: 3-6% follow; consistent 2-step: 15-70% (Qwen sizes). Does coherence beat Inkling's resistance? | `python3 -m src.cot.chain_edits --run adam_x_$m --model $m --positions last --workers 40` |
| A3 | **Quoted vs own false entity** and **last-step sentence deletion vs matched random words** | Quoted beats own in 3/3 Qwen sizes; untested on the headline models | `python3 -m src.cot.e4_more --run adam_x_$m --model $m --exp quote --workers 40` then `--exp lastdel` |
| A4 | **Leak-filter your more_models table** (CPU, about 2 min) | Phi-4 / GLM / Llama numbers are not yet filtered for prefixes that already name the answer | re-score `results/corruption/more_models/*.items.jsonl` with `clean_cut`, report clean vs all |
| A5 | **Scale and family sweep** of the false-last-step test | One slide that shows the effect across families and sizes | `playground/scale.py --models qwen/qwen3-8b qwen/qwen3-4b qwen/qwen3-235b-a22b google/gemma-3-27b-it mistralai/mistral-small-3.2-24b-instruct deepseek/deepseek-chat-v3-0324 --hops 5,6,7,8 --per-hop 10`. Verify prefill honoring on 1 item per model first; drop any model whose provider ignores prefill. Add a d>=2 arm if scale.py supports it. |
| A6 | **Recency vs hop** (new edit in your `src/inject/injection.py`): after the false last step, append one sentence that re-mentions a *true earlier* entity, e.g. "Recall that <chain[k-2]> ..." | Separates "answer = last *hop* written" from "answer = most recent entity mention looked up in context". The CHAINS/facts-hidden results predict the answer moves to that entity's lookup. | build the prefix with your edit builder, force the answer through `src/cot/backends.py`. Arms: false-last, false-last+recall-earlier, true-last+recall-earlier |

Analysis for A1-A3: rows land in `.runs/adam_x_<m>/chains_ctx.jsonl`, `chains.jsonl` and `e4_quote.jsonl` / `e4_lastdel.jsonl`. Count `outcome == "followed"` by (variant, readout). `src/eval/e4_tidy.py` and `src/eval/e4_more_summary.py` show the exact grouping (pass `--models` with your run suffix, or copy the grouping).

## Tier B: after the 4:35 lock, only with Lead approval (ultra-scale)
| # | experiment | scope |
|---|---|---|
| B1 | Exact-route context swap on Qwen3-1.7B through Alan's fixed runner | 22-60 held-out pairs; confirms the monitorability result without the text route |
| B2 | Qwen3 family scaling 0.6B → 235B on all 200 held-out items, with clean cuts and d=1 vs d>=2 | dose-response of last-step reading vs size |
| B3 | Monitor benchmark: give a cheap judge the context-swapped trace (true CoT) and ask for the answer | puts a number on "CoT-only monitors miss context tampering" |
| B4 | External validity: false-last-step and context-swap tests on HotpotQA/MuSiQue with supporting facts in the prompt | tests whether the lookup mechanism carries over to real text |
| B5 | Stage 2 of Arjun's staged cross-task pilot (`collab/log/...7cba4d6f`) | coordinate with Arjun and the Lead |
