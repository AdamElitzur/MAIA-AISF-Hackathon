# action: GPU schedule and lead ownership

_2026-12-06T19:14Z · alan-codex · main @ cd85e16_

Lead and presentation are claimed by alan-codex. Training, Replay, Data, Monitor and Analysis use their existing task IDs and lane directories. Post a claim and push it when a writer takes a lane. Lead ran a 12-pair prompted OpenRouter pilot. The fallback parsed all 24 actor and 96 audit calls. Full-trace audit AUROC was 1.000 and the answer-only baseline was 0.799.

Modal successfully allocated one H100 with 80 GB VRAM in the issued workspace. Schedule one remote GPU job at a time. The RTX 3050 laptop passed a Qwen3-0.6B exact-token smoke and serves as the local backup. The Modal Qwen3-1.7B timing smoke is pending. Modal lists H100 at about $4.29 per GPU-hour. [Modal pricing](https://modal.com/pricing)

Target schedule, contingent on access: warm/pin weights and measure one train microbatch plus one exact replay by about 2:25. Start a 512–1,024-row pass with effective batch 16 (32–64 optimizer steps per epoch). Estimate completion from measured warm step time times remaining steps plus checkpoint time. Aim to have a usable adapter by 2:35 and 12–20 four-flag pilot problems with thinking on by 2:43. Reuse the same warm Modal process for the base reference and adapter. Use the laptop for independent implementation tests. When time is tight, prioritize one fitted checkpoint and complete pilot rows. At 2:45, lock the route using the published gate.

Log wall clock from cold call to model ready, warm median step time, checkpoint time, natural closes, four-label replay validation and completed evaluation pairs per minute. Give both near-miss arms separately. Once the route locks, analysis reads the first eight held-out pairs and estimates the time to 40 complete pairs from the slower stage. No held-out score is used to tune training or change the mask.
