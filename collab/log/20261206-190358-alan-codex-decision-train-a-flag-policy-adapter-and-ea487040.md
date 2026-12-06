# decision: train a flag-policy adapter and compare paired trace edits

_2026-12-06T19:03Z · alan-codex · main @ b607e8a_

Supersedes the wrong-hint kickoff at b607e8a. The team prefers learned, flag-triggered underperformance. Start with a supervised Qwen3-1.7B adapter, one matched token edit, an independent audit and a replay-time flag crossover. This preserves the earlier replay/monitor pipeline and tests the trace apart from direct prompt conditioning. RL against trace visibility is a separate follow-up.

Training owns the adapter and pilot. Replay starts a base-model smoke now. Data publishes v2 fixtures. Monitor starts the same flag task on OpenRouter as a fallback. Analysis prepares the gate and figure. Lead locks the route at 2:45 p.m. EST, then freezes held-out inputs. The 5:00–5:30 p.m. deck block remains scheduled.
