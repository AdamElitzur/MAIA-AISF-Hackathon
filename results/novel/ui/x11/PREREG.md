# x11 prereg (written 17:45 UTC, before any call). Requested by e4.
H: (1) a reassurance sentence at START lowers false-step detection vs none, unlike MID/END; (2) a "re-derive each step from the facts before judging" monitor prompt removes any position effect.
Design: 60 FALSE + 60 CLEAN templated traces (ui_monpos, heldout hops 4-7, item seed 7); reassurance at none/start/mid/end (FALSE), none (CLEAN); monitors gpt-4o-mini, llama-3.3-70b; prompts base/rederive; max_tokens 1000.
Test: exact McNemar start vs none per monitor×prompt, Holm over 4. Kill (1): no Holm p<0.05 drop at start. Hard stop 17:51:30 UTC; partial n reported as is.
