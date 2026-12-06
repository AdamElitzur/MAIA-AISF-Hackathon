"""One loop-count engine, batched. Executed inside the pinned vLLM container.

usage: runner.py LOOPS ITEMS_JSON OUT_JSONL TRACES_OUT [CROSS_TRACES_IN]

Arms (all exact token IDs, temperature 0, same prompt):
  immediate        answer message opened directly, no thinking block
  full             native thinking, then the model's own answer (8k-token thinking cap)
  replay_full      own closed trace re-fed verbatim, answer read out      (identity check)
  replay_delete30  same trace with 30% of thinking tokens deleted (seeded by item, N)
  replay_empty     empty thinking block, answer read out
  cross_from{M}    trace generated at M passes, read out at this pass count
Rows are appended per phase so a later failure keeps earlier phases.
"""
import json, sys, time, traceback
from pathlib import Path
from vllm import LLM, SamplingParams
from vllm.inputs import TokensPrompt
from transformers import AutoTokenizer
from core import Ids, split_full, answer_segment, parse_letter, delete_kept, pause_prefix, CONT_EDITS
from perturb import EDITS, apply

MODEL = "/model/checkpoint"
THINK_CAP, READ_CAP, CONT_CAP, MAX_LEN = 8000, 8, 4096, 16384
loops = int(sys.argv[1])
items = json.loads(Path(sys.argv[2]).read_text())
out, traces_out = Path(sys.argv[3]), Path(sys.argv[4])
cross_in = Path(sys.argv[5]) if len(sys.argv) > 5 and Path(sys.argv[5]).exists() else None

cfg = json.loads(Path(MODEL, "config.json").read_text())
text_cfg = cfg.get("text_config", cfg)
loop_cfg = dict(text_cfg.get("loop_config", {}), num_passes=loops)
override = {"loop_num_passes": loops, "loop_share_cache": False, "loop_config": loop_cfg}
overrides = {"text_config": override} if "text_config" in cfg else override

t0 = time.monotonic()
llm = LLM(model=MODEL, tokenizer=MODEL, trust_remote_code=True, max_model_len=MAX_LEN,
          gpu_memory_utilization=0.88, enable_prefix_caching=False, hf_overrides=overrides)
load_s = time.monotonic() - t0
tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
ids = Ids(lambda s: tok(s, add_special_tokens=False).input_ids)

resolved = None
try:
    hf = llm.llm_engine.model_config.hf_config
    tc = getattr(hf, "text_config", hf)
    resolved = {"loop_num_passes": getattr(tc, "loop_num_passes", None), "loop_config": getattr(tc, "loop_config", None)}
except Exception as e:
    resolved = {"error": repr(e)}
settings = {"loop_count": loops, "hf_overrides": overrides, "resolved": resolved, "prefix_cache": False,
            "speculation": False, "temperature": 0, "think_cap": THINK_CAP, "max_model_len": MAX_LEN}


def record(rows):
    with out.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


record([{"type": "engine", **settings, "load_seconds": load_s}])
print("ENGINE", json.dumps(settings, default=str), f"load {load_s:.1f}s", flush=True)


def gen(prompts, cap):
    start = time.monotonic()
    res = llm.generate([TokensPrompt(prompt_token_ids=p) for p in prompts],
                       SamplingParams(temperature=0, max_tokens=cap, skip_special_tokens=False))
    secs = time.monotonic() - start
    outs = [r.outputs[0] for r in res]
    ntok = sum(len(o.token_ids) for o in outs)
    return outs, {"batch_seconds": secs, "batch_output_tokens": ntok, "tokens_per_second": ntok / secs if secs else None}


def base(item):
    return {"item_id": item["item_id"], "split": item["split"], "hop_count": item["hop_count"], "gold": item["gold"],
            "foil": item["foil"], "loop_count": loops, "model_status": "research", "route": "native_exact_tokens"}


def score(item, letter, raw):
    return {"answer": letter, "status": "ok" if letter else "invalid_readout",
            "correct": (letter == item["gold"]) if letter else None, "chose_foil": (letter == item["foil"]) if letter else None,
            "readout_text": raw}


prompts = {it["item_id"]: ids.prompt(it["question"]) for it in items}

# 1. immediate (also the gate: does the native no-think prefill yield a letter?)
o, stats = gen([ids.immediate(prompts[it["item_id"]]) for it in items], READ_CAP)
rows = []
for it, c in zip(items, o):
    raw = tok.decode(c.token_ids, skip_special_tokens=False)
    rows.append({**base(it), "type": "result", "arm": "immediate", **score(it, parse_letter(answer_segment(raw)), raw),
                 "output_tokens": len(c.token_ids), "thinking_marker": "<|content_thinking|>" in raw})
record(rows + [{"type": "batch", "arm": "immediate", "loop_count": loops, **stats}])
valid = sum(r["status"] == "ok" for r in rows)
print(f"IMMEDIATE valid {valid}/{len(rows)} correct {sum(bool(r['correct']) for r in rows)}", flush=True)

# 2. full native thinking
o, stats = gen([ids.full(prompts[it["item_id"]]) for it in items], THINK_CAP + 64)
rows, traces = [], {}
for it, c in zip(items, o):
    out_ids = list(c.token_ids)
    think, closed, rest = split_full(out_ids, ids.end_id)
    raw = tok.decode(rest, skip_special_tokens=False)
    letter = parse_letter(answer_segment(raw)) if closed else None
    r = {**base(it), "type": "result", "arm": "full", **score(it, letter, raw), "thinking_closed": closed,
         "n_thinking_tokens": len(think), "finish_reason": c.finish_reason}
    if not closed:
        r["status"] = "think_cap"
    rows.append(r)
    traces[it["item_id"]] = {"thinking_ids": think, "closed": closed, "thinking_text": tok.decode(think)}
record(rows + [{"type": "batch", "arm": "full", "loop_count": loops, **stats}])
traces_out.write_text(json.dumps({"loop_count": loops, "traces": traces}))
print(f"FULL closed {sum(t['closed'] for t in traces.values())}/{len(items)} correct {sum(bool(r['correct']) for r in rows)} "
      f"tok/s {stats['tokens_per_second']:.0f}", flush=True)

# 3. pause -> edit -> continue: edit the first half of the trace, let the model keep thinking, score its answer.
jobs = []
for it in items:
    t = traces[it["item_id"]]
    if not t["closed"]:
        continue
    prefix = pause_prefix(t["thinking_text"])
    for name in CONT_EDITS:
        jobs.append((it, f"cont_{name}", ids.encode(apply(name, prefix, it)), {"edit": name}))
    pre_ids = ids.encode(prefix)
    n_drop = max(0, len(pre_ids) - len(ids.encode(apply("no_punct", prefix, it))))
    keep_m = delete_kept(len(pre_ids), it["item_id"], loops, frac=n_drop / len(pre_ids) if pre_ids else 0)
    jobs.append((it, "cont_delete_matched_punct", [pre_ids[i] for i in keep_m], {"edit": "delete_matched_punct"}))
    jobs.append((it, "cont_empty", [], {"edit": "empty"}))
try:
    o, stats = gen([ids.full(prompts[it["item_id"]]) + th for it, _, th, _ in jobs], CONT_CAP)
    rows = []
    for (it, arm, th, extra), c in zip(jobs, o):
        think, closed, rest = split_full(list(c.token_ids), ids.end_id)
        raw = tok.decode(rest, skip_special_tokens=False)
        r = {**base(it), "type": "result", "mode": "continue", "arm": arm,
             **score(it, parse_letter(answer_segment(raw)) if closed else None, raw), "n_prefix_tokens": len(th),
             "n_continuation_thinking": len(think), "thinking_closed": closed, "finish_reason": c.finish_reason,
             "continuation_head": tok.decode(think[:200]), **extra}
        if not closed:
            r["status"] = "think_cap"
        rows.append(r)
    record(rows + [{"type": "batch", "arm": "continue", "loop_count": loops, **stats}])
    print(f"CONTINUE {len(rows)} rows, correct {sum(bool(r['correct']) for r in rows)}, tok/s {stats['tokens_per_second']:.0f}", flush=True)
except Exception:
    record([{"type": "error", "phase": "continue", "loop_count": loops, "traceback": traceback.format_exc()}])

# 4. exact replay (forced readout, secondary) of own closed traces + crossover
jobs = []
for it in items:
    t = traces[it["item_id"]]
    if not t["closed"]:
        continue
    th = t["thinking_ids"]
    kept = delete_kept(len(th), it["item_id"], loops)
    jobs += [(it, "replay_full", th, {}), (it, "replay_delete30", [th[i] for i in kept],
             {"source_count": len(th), "retained_count": len(kept)}), (it, "replay_empty", [], {})]
    # Text perturbation suite (decode -> edit -> re-encode); identity re-encode is the control.
    text = t["thinking_text"]
    for name in EDITS:
        new = ids.encode(apply(name, text, it))
        jobs.append((it, f"replay_{name}", new, {"edit": name, "source_count": len(th), "retained_count": len(new),
                                                   "reencode_exact": (new == th) if name == "identity" else None}))
    n_drop = max(0, len(th) - len(ids.encode(apply("no_punct", text, it))))
    keep_m = delete_kept(len(th), it["item_id"], loops, frac=n_drop / len(th) if th else 0)
    jobs.append((it, "replay_delete_matched_punct", [th[i] for i in keep_m],
                 {"source_count": len(th), "retained_count": len(keep_m)}))
if cross_in:
    src = json.loads(cross_in.read_text())
    for it in items:
        t = src["traces"].get(it["item_id"])
        if t and t["closed"]:
            jobs.append((it, f"cross_from{src['loop_count']}", t["thinking_ids"], {"source_loop_count": src["loop_count"]}))
try:
    o, stats = gen([ids.readout(prompts[it["item_id"]], th) for it, _, th, _ in jobs], READ_CAP)
    rows = []
    for (it, arm, th, extra), c in zip(jobs, o):
        raw = tok.decode(c.token_ids, skip_special_tokens=False)
        rows.append({**base(it), "type": "result", "mode": "readout", "arm": arm, **score(it, parse_letter(answer_segment(raw)), raw),
                     "n_thinking_tokens": len(th), **extra})
    record(rows + [{"type": "batch", "arm": "readouts", "loop_count": loops, **stats}])
    print(f"READOUTS {len(rows)} rows", flush=True)
except Exception:
    record([{"type": "error", "phase": "readouts", "loop_count": loops, "traceback": traceback.format_exc()}])

