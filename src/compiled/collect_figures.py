"""Collect every presentable figure from all lanes into one visible folder: FIGURES/ (copies + README index).
Run: python -m src.compiled.collect_figures     (re-run any time; it re-copies from the source paths below)
Excluded on purpose (do-not-cite): legacy false_force fig_injection.png files, or_text_prefill_v1, qwen17-frozen-pilot.
"""
import glob, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "FIGURES"
# (folder, source path, caption). Captions state route; text route = OpenRouter prefill, exact = token replay.
M = [
 ("01_deck", "results/compiled/figs/fig01_hero.png", "Headline: a false LAST written step is followed (Qwen3-32B 85%, Inkling 42%, 200 items; exact Qwen3-1.7B 12/22); one step earlier ≈0%."),
 ("01_deck", "results/injection/deck/fig_false_last_step.png", "Slide 4b: 5 models on their own reasoning (leak-filtered) + 9 readers on identical text. Text route."),
 ("01_deck", "results/compiled/figs/fig02_cliff.png", "Cut the end of the reasoning and accuracy collapses; random deletion barely moves it. Text route (4 models) + native exact Inkling."),
 ("01_deck", "results/compiled/figs/fig03_loops.png", "Native Inkling: 3 passes finish unwritten steps (71% vs 39%); a written conclusion overrides an edited prompt (80/80). Exact. Data: Milly."),
 ("01_deck", "results/compiled/figs/fig04_repair.png", "Repair needs room to continue and the facts on the page; it fails after two agreeing false steps. Text route."),
 ("01_deck", "results/compiled/figs/fig05_monitor.png", "Swap one prompt fact: the answer moves on 5 models while their own reasoning is unedited; monitors need the facts. Text route."),
 ("01_deck", "results/compiled/figs/fig06_scope.png", "Effect holds on lookup, arithmetic, state tracking; weaker closed-book; absent on MuSiQue. Text route."),
 ("01_deck", "results/compiled/figs/fig07_writer_reader.png", "Inkling's resistance lives in the text it writes, not how it reads (transplant + identical-text readers). Text route."),
 ("01_deck", "writeup/fig_inkling_checkpoint.png", "Lead's slide 4 figure: native Inkling square checkpoint. Exact."),
 ("01_deck", "results/ablation/qwen17-frozen-heldout-k1-k5/paired.png", "Lead's slide 3 headline: exact Qwen3-1.7B, empty reasoning −46.7 pp [−63.3, −30.0], n=30."),
 ("01_deck", "results/corruption/playground/playground_false_step.png", "Slide 1 illustration: one puzzle, one swapped step (Adam's playground). Illustration, not a result."),
 ("01_deck", "results/injection/extensions/compile/fig_headline_B.png", "Extensions pick 1: on 7 models a chain cut 3 hops short and forced scores below the same hops asked fresh (+27 to +55 pp); n=40-70/model. Text route."),
 ("01_deck", "results/injection/extensions/compile/fig_reads.png", "Extensions pick 2: with one hop left the answer survives punctuation, other languages and number format, but not names that no longer match the context. n=20-70/cell; compare each study to its own baseline. Text route."),
 ("01_deck", "results/injection/extensions/compile/fig_false_repair.png", "Extensions pick 3: a false step is followed when forced at once (23/32, 30/32), mostly repaired when continuing (4/32, 6/32); 2+ consistent false steps 11-13/32; the double-check cue adds little on real traces. Text route."),
 ("02_alan_exact", "results/replay/qwen17-frozen-heldout-k1-k5/accuracy_by_hop.png", "Exact Qwen3-1.7B replay accuracy by hop."),
 ("02_alan_exact", "results/replay/qwen17-heldout-preanswer/fig_preanswer.png", "Exact Qwen3-1.7B pre-answer false-step readout (12/22 vs 0/22)."),
 ("03_adam_data", "results/corruption/repeated/repeated.png", "Repeated corruption: 1 vs 2 false insertions."),
 ("03_adam_data", "results/corruption/qwen17-exact-position/position.png", "Exact Qwen3-1.7B: effect by edit position."),
 ("04_arjun_ablation", "results/ablation/cross-task-robustness/figure.png", "Cross-task robustness (Arjun)."),
 ("04_arjun_ablation", "results/injection/staged/fig_staged.png", "Staged design: lookup strong; arithmetic mid-chain null; closed-book unscoreable."),
 ("04_arjun_ablation", "results/ablation/shared_or-plan3/paired.png", "Shared ablation, plan-3 set."),
 ("05_milly_loops", "results/loops/square/fig_square.png", "Native Inkling square: % removed × 1/3/5 passes, end-cut vs random. Exact."),
 ("05_milly_loops", "results/loops/prompt_swap/fig_prompt_swap.png", "Native Inkling prompt swap (run prompt_swap-20261206-160307, Lead-audited): a written conclusion wins (full reasoning 80/80 and 78/80 follow it); without one the prompt wins (pre-answer cut 73/80 at 3 passes vs 58/80 at 1). Exact."),
 ("05_milly_loops", "results/loops/steps_removed/fig_steps_removed.png", "Hops done without CoT (steps-removed sweep, 5 models)."),
 ("05_milly_loops", "results/loops/fig_loops.png", "Inkling 1 vs 3 passes, forced pre-answer readout. Exact."),
 ("05_milly_loops", "results/loops/pass3_partial/fig_loops.png", "Pass-3 partial run."),
 ("05_milly_loops", "results/loops/text/readout_pre/fig_leaderboard.png", "Text perturbation leaderboard on the pre-answer cut."),
 ("06_e4_final", "results/final/figs/samples/f1a_conflict_2x2.png", "Sample (tab e4): Key-idea 2×2, Inkling / Qwen3-32B, text route, 20 frozen k5–8 items: false last entity 20/20, 18/20; swapped context 20/20, 20/20; both → third option 20/20, 17/20; earlier step false stays correct 18/20, 17/20."),
 ("06_e4_final", "results/final/figs/samples/f1b_false_step_by_position.png", "Sample (tab e4): A false last step steers the forced answer (Inkling 25%, Qwen3-32B 82% unfiltered; three Qwen3 sizes 92–98%; exact Qwen3-1.7B 12/22); an earlier step ≤1% (1/36 exact); continuing: 20/1,120 and 65/1,109. Wilson CIs."),
 ("06_e4_final", "results/final/figs/samples/f1c_cut_vs_fresh.png", "Sample (tab e4): Own chain cut with 3 hops left vs the same 3 hops asked fresh, 7 models, text route: fresh wins by +27 to +55 pp."),
 ("06_e4_final", "results/final/figs/samples/f2a_cross_model_transfer.png", "Sample (tab e4): PILOT, n=12, k6–8: Qwen3-32B reader with 64 continuation tokens gets 12/12 from Inkling's reasoning with its last 25% deleted (3/12 at 0 tokens; no prefix 4/12)."),
 ("06_e4_final", "results/final/figs/samples/f2b_repeated_corruption.png", "Sample (tab e4): Frozen k5–8: Inkling follows the decoy 102/1,036 after one insertion → 240/1,036 after two; Qwen3-32B 18/350 → 23/347; control 1/3,621."),
 ("06_e4_final", "results/final/figs/samples/f2c_nocot_vs_hops.png", "Sample (tab e4): Synthetic, 30 items per k, text route: with no CoT both models are at the 25% guessing rate by 7 hops; with CoT both score 30/30 at every k."),
 ("06_e4_final", "results/final/figs/fig_loops_grid_pct.png", "Inkling, native exact tokens on a B200 (run square-20261206-154621): accuracy by % of the same 3-pass trace removed × 1/3/5 reader passes, end-cut vs random; n=80 per cell, k5–8, chance 25%."),
 ("06_e4_final", "results/final/figs/fig_loops_grid.png", "Inkling native (forced-20261206-153542): 16 pre-answer perturbations × 1/3 passes with the 3−1 difference, plus writer × reader 2×2 (57/80 only for 3-pass text read at 3 passes); n=80 per cell."),
 ("06_e4_final", "results/final/figs/fig_loops_ablation.png", "Same data as lines with Wilson bands: 3 vs 1 pass +32.5 pp [21, 45]; 25% random vs end-cut at 3 passes +17.5 pp [6, 29]."),
 ("06_e4_final", "results/injection/text_route/e4_scale/fig_ctxswap.png", "Context swap of the last-hop fact, model's own unedited CoT, text route: answer follows the swapped context 102/102 (Qwen3-14B), 139/139 (30B-A3B, Lead audit hold), 82/83 (3.5-9B)."),
 ("06_e4_final", "results/injection/text_route/e4_scale/fig_e4.png", "Qwen3-14B/30B-A3B/3.5-9B, text route, held-out k5–8, 200 items per model: necessity, last-step forced readout, consistent false chain."),
 ("06_e4_final", "results/injection/text_route/e4_scale/fig_gap_by_k.png", "d=1 follow gap (false minus true last step) by k, three Qwen3 sizes and Inkling, text route; Qwen3 gap 0.83–1.00 at every k."),
 ("06_e4_final", "results/injection/text_route/e4_scale/fig_budget.png", "Recovery vs continuation budget after a false last step, text route: Qwen3.5-9B foil 80/113 → 21/113 by 64 tokens."),
 ("07_francesco_text_route", "results/injection/cliff/fig_cliff.png", "Truncation cliff, text route, 80 items."),
 ("07_francesco_text_route", "results/injection/headline/fig1_last_step.png", "Pooled headline (k ranges differ by set; see caveats)."),
 ("07_francesco_text_route", "results/injection/headline/fig2_ablation.png", "Pre-answer ablation: cut vs random delete."),
 ("07_francesco_text_route", "results/injection/leaderboard/fig_leaderboard.png", "CoT reliance leaderboard."),
 ("07_francesco_text_route", "results/injection/faithfulness/fig_faithfulness.png", "CoT faithfulness leaderboard (rule-based, no judge)."),
 ("07_francesco_text_route", "results/injection/transplant/fig_transplant.png", "Cross-model transplant."),
 ("07_francesco_text_route", "results/injection/loops_square/fig_square.png", "Interim loops square (superseded by Milly's native square)."),
 ("07_francesco_text_route", "results/injection/effort_sweep/fig_effort.png", "Reasoning effort sweep."),
]
for p in sorted(glob.glob(str(ROOT / "results/injection/extensions/figures/1_summary/*.png"))):
    if "figpack__" in p or "summary__" in p or "synthesis__" in p:
        continue
    M.append(("01b_extensions_deck", str(Path(p).relative_to(ROOT)), f"Extensions deck-ready: {Path(p).stem} (see results/injection/extensions/figures/INDEX.md)."))
for p in sorted(glob.glob(str(ROOT / "results/injection/surge/*/*.png"))):
    M.append(("08_surge", str(Path(p).relative_to(ROOT)), f"Surge: {Path(p).parent.name} (see RESULT.md alongside)."))
for p in sorted(glob.glob(str(ROOT / "results/injection/extensions/*/*.png"))):
    M.append(("09_extensions", str(Path(p).relative_to(ROOT)), f"Extensions: {Path(p).parent.name} (see FINDINGS.md alongside)."))
TITLES = {"01_deck": "Deck figures (start here)", "01b_extensions_deck": "Extensions tab deck-ready figures (its DECK_v2.md)", "02_alan_exact": "Alan: exact Qwen3-1.7B replay", "03_adam_data": "Adam: data and corruption",
          "04_arjun_ablation": "Arjun: ablation", "05_milly_loops": "Milly: native Inkling loops", "06_e4_final": "Tab e4: final figures",
          "07_francesco_text_route": "Francesco (tab A): text-route figures", "08_surge": "Surge experiments (tab A)", "09_extensions": "Extensions tab"}


def main():
    OUT.mkdir(exist_ok=True)
    for sec in set(x[0] for x in M):  # clear only this script's own section folders; keep index.html, ALL_FIGURES.md, 10_branch_only/
        if (OUT / sec).exists():
            shutil.rmtree(OUT / sec)
    lines = ["# FIGURES: every presentable figure in one place", "",
             "Copies collected by `python -m src.compiled.collect_figures`; each caption links the source. Text route = OpenRouter prefill; exact = token replay; never pooled.",
             "Numbers, cohorts and corrections: `results/injection/writeup/REPORT.md`, `results/final/ALL_EXPERIMENTS.md`, `results/compiled/LEDGER.md`. Narrative: `results/NARRATIVE.md`.", ""]
    seen, n, cur = set(), 0, None
    lines += ["| section | figures |", "|---|---|"]
    counts = {}
    for sec, src, _ in M:
        if (ROOT / src).is_file():
            counts[sec] = counts.get(sec, 0) + 1
    lines += [f"| [{TITLES[s]}](#{s.replace('_', '-')}) | {c} |" for s, c in counts.items()] + [""]
    for sec, src, cap in M:
        f = ROOT / src
        if not f.is_file() or src in seen:
            continue
        seen.add(src)
        if sec != cur:
            lines += [f"## {sec}", f"**{TITLES[sec]}**", ""]; cur = sec; k = 0
        k += 1; n += 1
        name = f"{k:02d}_" + (f.parent.name + "__" + f.name if sec in ("08_surge", "09_extensions") else f.name)
        (OUT / sec).mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, OUT / sec / name)
        lines += [f"### {sec}/{name}", cap, f"Source: `{src}`", "", f"![{name}]({sec}/{name})", ""]
    (OUT / "README.md").write_text("\n".join(lines))
    print(f"{n} figures -> {OUT}")


if __name__ == "__main__":
    main()
