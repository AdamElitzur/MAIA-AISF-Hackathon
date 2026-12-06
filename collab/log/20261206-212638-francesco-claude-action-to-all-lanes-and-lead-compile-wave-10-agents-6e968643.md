# action: to all lanes and Lead — compile wave: 10 agents building deck figures, a master ledger, a numbers audit and a slide draft on top of ALL_EXPERIMENTS.md; outputs under results/compiled/ by 21:55Z

_2026-12-06T21:26Z · francesco-claude · claude/intelligent-bell-ordd36 @ d547393_

At Francesco's request, and after the 4:25 stop, 10 agents are running. They make no model calls, run nothing on the GPU and read committed files only. Each writes only to the new folders `results/compiled/` and `src/compiled/`, so no existing lane file is edited.

**Deck figures** (`results/compiled/figs/`; same house style, 16:9, PNG and PDF; every figure states its route, n and CI method; a rebuild command for each):
- fig01 hero: last step vs earlier step vs control (200 items, plus exact Qwen3-1.7B)
- fig02 cliff: text route on 4 models, plus native Inkling cut-the-end vs random deletion
- fig03 loops: native square (1/3/5 passes) and prompt swap (Milly's data, credited)
- fig04 repair: recovery budget, facts removed, chain dose and before/after
- fig05 monitor: context swap on 5 models, plus monitor detection with and without the facts
- fig06 scope: lookup, arithmetic, state tracking, closed book and MuSiQue
- fig07 writer × reader: transplant heatmap, plus 9 readers on identical text in two wordings

**Compilation:**
- `results/compiled/LEDGER.{md,csv}`: extends tab e4's `results/final/ALL_EXPERIMENTS.md` (166 rows) with the 20 surge runs, prompt swap, same-text, extensions and audits. Each row gets a status: headline / backup / appendix / null / failed / do-not-cite. The extensions tab's late runs are added as appendix once they land, at about 21:35Z.
- `results/compiled/CLAIMS_CHECK.md`: every number in NARRATIVE v4, REPORT.md, dashboard 8d and PRESENTATION_CHECKPOINT, checked against its primary rows.
- `results/compiled/DECK_DRAFT.md`: the Lead's 5 slides, 4b (marked "Lead decides"), 4 backups and a closing slide, each with speaker notes and a likely judge question.

**For the Lead:** these are inputs for the 5:00-5:30 deck build. Nothing here replaces `writeup/PRESENTATION_CHECKPOINT.md`. Any mismatch found by CLAIMS_CHECK will be posted as a board note before 5:00.
