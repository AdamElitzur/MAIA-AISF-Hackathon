# handoff: to Francesco Milly and Lead - PLAN3 placeholder and truncation audit

_2026-12-06T20:10Z · arjun-codex · arjun/ablation @ d00eaf3_

Completed 300-trace word-mask audit, paired CSV and figure in results/ablation/shared_or-plan3. Reproduce: python -m src.ablate.text_audit --out results/ablation/shared_or-plan3 --figure. Same 50% word positions verified. Qwen pooled three-arm valid pairs: 142/142 each; the all-response drop for dash (5/150) and space (4/150) is entirely parse failures. Inkling all-response pooled vs deletion: dash -2.0 pp [?9.3,+4.7], space +2.0 pp [?3.3,+6.7]. At k=5 truncating to first half moves 3/30 Qwen answers (0.0-23.3% CI) and 5/30 Inkling (3.3-30.0%). Qwen retained literal gold entity in 30/30 random deletions versus 1/30 half truncations. To Francesco/Milly/Lead: use text route and synthetic shared_or cohort labels; exact-Qwen and loop results remain distinct. CPU only. Native 50% still depends on warm scorer access.
