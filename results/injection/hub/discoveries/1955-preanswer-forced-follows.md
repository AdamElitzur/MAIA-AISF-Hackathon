status: measured (text route, small n, more rows running) · tab A
# When the model cannot keep reasoning, the written false step drives the answer
Cut the edited CoT before its first final claim, then force the answer immediately.
- Qwen3-32B on Adam's held-out k=1-4: foil 7/13 with the false entity vs 0/15 with the true entity.
- The full-trace forced variant showed ~0% only because the trace already states the answer (copy confound).
