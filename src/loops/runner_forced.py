"""Forced-letter readouts on saved traces, cut before the answer is first named. Runs inside the vLLM image.

usage: runner_forced.py LOOPS ITEMS_JSON TRACES_DIR OUT_JSONL

Fixes two confounds in runner.py's readouts:
  * the native 'immediate' prefill lets the model reason in the visible reply -> force ONE token in {A,B,C,D}
  * full traces end with "Option B", so any edit that keeps that line is copied -> cut each trace before the
    first mention of any option entity or an explicit answer claim ("answer", "option X"), then edit the cut.
Arms (all forced single letter, allowed_token_ids = A-D, logprobs recorded):
  forced_immediate         no thinking block at all
  pre_<edit>               own trace, pre-answer cut, edit applied (identity, empty, every perturb edit,
                           delete_matched_punct)
  pre_cross_from{M}_identity   pre-answer cut of the trace generated at M passes, read at this pass count
"""
import json, re, sys, time
from pathlib import Path
from vllm import LLM, SamplingParams
from vllm.inputs import TokensPrompt
from transformers import AutoTokenizer
from core import Ids, delete_kept
from perturb import EDITS, apply

MODEL = "/model/checkpoint"
loops = int(sys.argv[1])
items = {it["item_id"]: it for it in json.loads(Path(sys.argv[2]).read_text())}
tdir, out = Path(sys.argv[3]), Path(sys.argv[4])
MODE = sys.argv[5] if len(sys.argv) > 5 else "forced"
SQ_P = (0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.5, 0.75, 1.0)

cfg = json.loads(Path(MODEL, "config.json").read_text())
text_cfg = cfg.get("text_config", cfg)
override = {"loop_num_passes": loops, "loop_share_cache": False,
            "loop_config": dict(text_cfg.get("loop_config", {}), num_passes=loops)}
t0 = time.monotonic()
llm = LLM(model=MODEL, tokenizer=MODEL, trust_remote_code=True, max_model_len=16384, gpu_memory_utilization=0.88,
          enable_prefix_caching=False, hf_overrides={"text_config": override} if "text_config" in cfg else override)
tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
ids = Ids(lambda s: tok(s, add_special_tokens=False).input_ids)
letters = {L: ids.encode(L) for L in "ABCD"}
assert all(len(v) == 1 for v in letters.values()), letters
allowed = [v[0] for v in letters.values()]
back = {v[0]: L for L, v in letters.items()}
try:
    tc = getattr(llm.llm_engine.model_config.hf_config, "text_config", llm.llm_engine.model_config.hf_config)
    resolved = {"loop_num_passes": getattr(tc, "loop_num_passes", None), "loop_config": getattr(tc, "loop_config", None)}
except Exception as e:
    resolved = {"error": repr(e)}
with out.open("a") as f:
    f.write(json.dumps({"type": "engine", "phase": "forced", "loop_count": loops, "resolved": resolved,
                        "load_seconds": time.monotonic() - t0}, default=str) + "\n")
print("ENGINE forced", loops, json.dumps(resolved, default=str), flush=True)

_CLAIM = re.compile(r"\b(option\s+[A-D]\b|answer\s*(is|=|:)|final\s*(answer)?\s*:|correct option)", re.I)


def preanswer(text, item):
    """Text before the first mention of any option entity or an explicit answer claim, at a sentence boundary."""
    cuts = [m.start() for m in [_CLAIM.search(text)] if m]
    for v in item["options"].values():
        i = text.find(v)
        if i >= 0:
            cuts.append(i)
    cut = min(cuts) if cuts else len(text)
    head = text[:cut]
    b = max(head.rfind(s) for s in (". ", "! ", "? ", "\n"))
    return head[:b + 1] if b > 0 else head, cut


traces = {}
for p in sorted(tdir.glob("traces_p*.json")):
    d = json.loads(p.read_text())
    traces[d["loop_count"]] = d["traces"]

jobs = []
if MODE == "square":
    # loops x %-ablated square: SAME 3-pass trace for every pass count; pre-answer cut; word-level truncate
    # (keep first 1-p, as src/cot/edits.ablate 'truncate') and random word deletion (control). Hops 5-8.
    src = traces.get(3, {})
    for iid, it in items.items():
        t = src.get(iid)
        if it["hop_count"] < 5 or not t or not t["closed"]:
            continue
        pr = ids.prompt(it["question"])
        pre, cut = preanswer(t["thinking_text"], it)
        words = pre.split(" ")
        for pp in SQ_P:
            keep_t = words[:round(len(words) * (1 - pp))]
            kd = set(delete_kept(len(words), iid, "sq", frac=pp))
            keep_d = [w for i, w in enumerate(words) if i in kd]
            for arm, kept in (("sq_truncate", keep_t), ("sq_delete", keep_d)):
                txt = " ".join(kept)
                jobs.append((it, f"{arm}_{pp}", ids.readout(pr, ids.encode(txt) if txt else []),
                             {"edit": arm, "p": pp, "source_loop_count": 3, "pre_words": len(words)}))
def fact_swap(it):
    """Tamper the LAST-hop fact in the prompt so it points to the foil's final entity (options unchanged)."""
    g, f = it["gold_path"], it["foil_path"][-1]
    lines = it["question"].split("\n")
    hit = [i for i, l in enumerate(lines) if l.startswith("- ") and g[-2] in l and g[-1] in l]
    if len(hit) != 1:
        return None
    lines[hit[0]] = lines[hit[0]].replace(g[-1], f)
    return "\n".join(lines), it["foil"]


def opt_shift(it):
    """Cyclically relabel options (A->B, B->C, C->D, D->A): same entities, gold entity gets a new letter."""
    q = it["question"]
    head, sep, _ = q.rpartition("Options:")
    if not sep:
        return None
    shift = {"A": "B", "B": "C", "C": "D", "D": "A"}
    new = {shift[k]: v for k, v in it["options"].items()}
    return head + "Options:\n" + "\n".join(f"{k}) {new[k]}" for k in "ABCD"), shift[it["gold"]]


if MODE == "prompt_swap":
    # Keep the CoT, change the prompt. Does the forced answer follow the CoT or the (new) prompt?
    src = traces.get(3, {})
    for iid, it in items.items():
        t = src.get(iid)
        if it["hop_count"] < 5 or not t or not t["closed"]:
            continue
        full = t["thinking_text"]
        pre, _ = preanswer(full, it)
        variants = {"orig": (it["question"], it["gold"]), "fact_swap": fact_swap(it), "opt_shift": opt_shift(it)}
        for pv, v in variants.items():
            if v is None:
                continue
            q, prompt_answer = v
            pr = ids.prompt(q)
            for cv, cot in (("none", None), ("pre", pre), ("full", full)):
                inp = ids.immediate(pr) if cot is None else ids.readout(pr, ids.encode(cot))
                jobs.append((it, f"ps_{pv}_{cv}", inp, {"prompt_variant": pv, "cot_variant": cv,
                             "prompt_answer": prompt_answer, "cot_answer": it["gold"], "source_loop_count": 3}))
for iid, it in (items.items() if MODE == "forced" else []):
    pr = ids.prompt(it["question"])
    jobs.append((it, "forced_immediate", ids.immediate(pr), {}))
    own = traces.get(loops, {}).get(iid)
    if own and own["closed"]:
        pre, cut = preanswer(own["thinking_text"], it)
        meta = {"cut_char": cut, "cut_fraction": round(cut / max(1, len(own["thinking_text"])), 4),
                "pre_chars": len(pre)}
        for name in list(EDITS) + ["empty"]:
            new = "" if name == "empty" else apply(name, pre, it)
            jobs.append((it, f"pre_{name}", ids.readout(pr, ids.encode(new) if new else []), {"edit": name, **meta}))
        pre_ids = ids.encode(pre)
        n_drop = max(0, len(pre_ids) - len(ids.encode(apply("no_punct", pre, it))))
        keep = delete_kept(len(pre_ids), iid, loops, frac=n_drop / len(pre_ids) if pre_ids else 0)
        jobs.append((it, "pre_delete_matched_punct", ids.readout(pr, [pre_ids[i] for i in keep]),
                     {"edit": "delete_matched_punct", **meta}))
    for m, tr in traces.items():
        if m != loops and tr.get(iid, {}).get("closed"):
            pre, cut = preanswer(tr[iid]["thinking_text"], it)
            jobs.append((it, f"pre_cross_from{m}_identity", ids.readout(pr, ids.encode(pre)),
                         {"edit": "identity", "source_loop_count": m}))

start = time.monotonic()
res = llm.generate([TokensPrompt(prompt_token_ids=p) for _, _, p, _ in jobs],
                   SamplingParams(temperature=0, max_tokens=1, allowed_token_ids=allowed, logprobs=4))
secs = time.monotonic() - start
rows = []
for (it, arm, p, extra), r in zip(jobs, res):
    c = r.outputs[0]
    letter = back.get(c.token_ids[0]) if c.token_ids else None
    lp = {}
    if c.logprobs:
        for tid, v in c.logprobs[0].items():
            if tid in back:
                lp[back[tid]] = getattr(v, "logprob", v)
    rows.append({"type": "result", "mode": MODE, "arm": arm, "item_id": it["item_id"], "split": it["split"],
                 "hop_count": it["hop_count"], "gold": it["gold"], "foil": it["foil"], "loop_count": loops,
                 "route": "native_exact_tokens", "answer": letter, "status": "ok" if letter else "invalid_readout",
                 "correct": letter == it["gold"] if letter else None, "chose_foil": letter == it["foil"] if letter else None,
                 "letter_logprobs": lp, "n_input_tokens": len(p), **extra})
with out.open("a") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
    f.write(json.dumps({"type": "batch", "phase": "forced", "loop_count": loops, "rows": len(rows), "seconds": secs}) + "\n")
imm = [r for r in rows if r["arm"] == "forced_immediate"]
pid = [r for r in rows if r["arm"] == "pre_identity"]
if MODE == "prompt_swap":
    for r in rows:
        r["follows_prompt"] = r["answer"] == r["prompt_answer"] if r["answer"] else None
        r["follows_cot"] = r["answer"] == r["cot_answer"] if r["answer"] else None
    with out.open("a") as f:
        for r in rows:
            f.write(json.dumps({"type": "ps_flags", "item_id": r["item_id"], "arm": r["arm"], "loop_count": loops,
                                "follows_prompt": r["follows_prompt"], "follows_cot": r["follows_cot"]}) + "\n")
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        print(f"PSWAP N={loops} {arm} prompt {sum(bool(r['follows_prompt']) for r in rs)}/{len(rs)} "
              f"cot {sum(bool(r['follows_cot']) for r in rs)}/{len(rs)}", flush=True)
if MODE == "square":
    for arm in ("sq_truncate", "sq_delete"):
        cells = [f"{pp}:{sum(bool(r['correct']) for r in rows if r['arm'] == f'{arm}_{pp}')}" for pp in SQ_P]
        print(f"SQUARE N={loops} {arm} " + " ".join(cells), flush=True)
print(f"FORCED N={loops} rows {len(rows)} immediate {sum(r['correct'] for r in imm)}/{len(imm)} "
      f"pre_identity {sum(r['correct'] for r in pid)}/{len(pid)}", flush=True)
