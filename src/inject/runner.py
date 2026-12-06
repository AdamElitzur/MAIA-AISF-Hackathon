"""Francesco's lane: continue true and false intermediate prefixes with equal budgets.

Reads the v3 contract (collab/PLAN.md): items.jsonl, edits.jsonl (Adam), optional traces.jsonl (Alan),
and writes interventions.jsonl with outcome gold / foil / other.

    python -m src.inject.runner --items I.jsonl --edits E.jsonl --route or_text_prefill:inkling \
        --budget 3000 --run-id inj_v1 --out .runs/inj_v1/interventions.jsonl

Edit records = Adam's build_edits format (python -m src.inject.injection build ...): per eligible pair two rows
sharing pair_id, prefix_ids/prefix_text, budget; intervention true_intermediate | false_intermediate with
replacement_ids / replacement_text. Ineligible traces are single rows with eligible=false and a status; they
are copied to the output (eligibility False) so they stay in the denominator.
Legacy text records (prefix_text, true_text, false_text) are still accepted on the text route.
Output `intervention` is inject_true[_h<hop>] / inject_false[_h<hop>] (what src/eval/injection.py parses);
`edit_arm` keeps Adam's name.

Routes (--route):
  or_text_prefill:<model>   OpenRouter assistant prefill (text-conditioned, EXPLORATORY; rows labelled
                            route=or_text_prefill, never pooled with exact-token results)
  hf:<model_id>             EXACT token IDs, local HF model via injection.run_injection (CPU/GPU checks)
  vllm_ids:<base_url>       EXACT token IDs against a vLLM OpenAI server (/v1/completions, prompt=[ids])
  replay                    generation from --gen-route (hf:/vllm_ids:), then A-D readout through Alan's
                            src.exp.replay.answer_batch (same readout as the ablation scores)

Exact route (hf / vllm_ids) needs --traces (prompt_ids, reasoning_ids) and --manifest (closure_ids,
answer_slot_ids, label_token_ids); --items is the data file, --edits is Adam's edits.jsonl.
Equal budgets: both arms of a pair regenerate the same number of tokens (pair `budget`, clamped by
--max-new-tokens), greedy decoding, recorded in every row. True arm also reports identity_match.

    python -m src.inject.runner --route hf:Qwen/Qwen3-0.6B --items data/multihop_fixture.jsonl \
        --traces T.jsonl --manifest M.json --run-id inj_cpu --max-new-tokens 64 --out .runs/inj_cpu/interventions.jsonl
    VLLM_API_KEY=... python -m src.inject.runner --route vllm_ids:http://HOST:8000 --model Qwen/Qwen3-1.7B ...
    python -m src.inject.runner --self-test
"""
import argparse, concurrent.futures as cf, json, math, os, pathlib, sys, threading, urllib.request

LOCK = threading.Lock()


def load(p):
    return [json.loads(l) for l in open(p)] if p and pathlib.Path(p).exists() else []


def decode(ids, tok_name, cache={}):
    if tok_name not in cache:
        from tokenizers import Tokenizer          # pip install tokenizers
        cache[tok_name] = Tokenizer.from_pretrained(tok_name)
    return cache[tok_name].decode(ids, skip_special_tokens=False)


def texts(e):
    if "prefix_text" in e:
        return e["prefix_text"], e["true_text"], e["false_text"]
    tok = e.get("tokenizer", "Qwen/Qwen3-1.7B")
    return decode(e["prefix_ids"], tok), decode(e["true_ids"], tok), decode(e["false_ids"], tok)


class ItemView(dict):
    """Adapts a v3 item to what src.cot.backends.prompt_text expects."""
    def __init__(self, it):
        super().__init__(id=it["item_id"], facts=[], question=it["question"], options=None, answer=it["gold"])


def outcome(ans, item, foil):
    if ans is None:
        return "parse_fail"
    return "gold" if ans == item["gold"] else ("foil" if foil and ans == foil else "other")


def arm_rows(edits):
    """Normalize to one dict per arm: edit, arm in {true,false}."""
    out = []
    for e in edits:
        if "replacement_text" in e or "replacement_ids" in e or e.get("eligible") is False:
            if e.get("eligible") is False or e.get("status") not in (None, "ok"):
                out.append((e, None)); continue
            iv0 = e.get("intervention", "")
            if iv0.startswith("perturb_"):      # Milly's perturbation suite: pass the arm through unchanged
                out.append((e, iv0)); continue
            out.append((e, "true" if iv0.startswith("true") else "false"))
        else:                                   # legacy: one record -> two arms
            out += [(e, "true"), (e, "false")]
    return out


def iv_name(e, arm):
    if arm and arm.startswith("perturb_"):
        return arm
    hop = e.get("hop_index", e.get("anchor_hop", e.get("hop")))
    return f"inject_{arm}" + (f"_h{hop}" if hop is not None and "pair_id" in e else "")


def text_head(e, arm):
    if "replacement_text" in e or (arm and arm.startswith("perturb_")):
        return e.get("prefix_text", "") + e.get("replacement_text", "")
    prefix, t_true, t_false = texts(e)
    return prefix + (t_true if arm == "true" else t_false)


def run(a):
    items = {it["item_id"]: it for it in load(a.items)}
    edits = load(a.edits)
    route, _, name = a.route.partition(":")
    from src.cot.backends import get_model
    model = get_model(name)
    outp = pathlib.Path(a.out); outp.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["item_id"], r.get("edit_id"), r["intervention"]) for r in load(outp)}
    jobs = []
    for e, arm in arm_rows(edits):
        eid = e.get("pair_id") or e.get("edit_id") or f"{e['item_id']}:{e.get('anchor_hop', e.get('hop'))}"
        iv = iv_name(e, arm) if arm else "ineligible"
        if (e["item_id"], eid, iv) in done:
            continue
        jobs.append((e, items.get(e["item_id"]), eid, arm, iv))

    def job(e, it, eid, arm, iv):
        row = {"run_id": a.run_id, "route": "or_text_prefill", "item_id": e["item_id"], "trace_id": e.get("trace_id"),
               "edit_id": eid, "pair_id": e.get("pair_id"), "intervention": iv, "edit_arm": e.get("intervention"),
               "model": model.model, "loop_count": model.passes,
               "hop_count": it["hop_count"] if it else None, "anchor_hop": e.get("hop_index", e.get("anchor_hop", e.get("hop"))),
               "budget_tokens": a.budget, "intended_foil": e.get("intended_foil")}
        if arm is None:
            row.update(status=e.get("status", "ineligible"), eligible=False, eligibility=False); return row
        if not it:
            row.update(status="missing_item", eligible=False); return row
        try:
            from src.cot.score import parse
            r = model.cont(ItemView(it), text_head(e, arm), max_tokens=a.budget)
            ans = parse(r["output"], it.get("options"))
            row.update(status="ok", eligible=True, answer=ans, outcome=outcome(ans, it, e.get("intended_foil")),
                       continuation_text=r["cot_more"])
        except Exception as ex:
            row.update(status="error", eligible=True, error=str(ex)[:300])
        return row

    with cf.ThreadPoolExecutor(a.workers) as ex, outp.open("a") as f:
        for fut in cf.as_completed([ex.submit(job, *j) for j in jobs]):
            r = fut.result()
            with LOCK:
                f.write(json.dumps(r) + "\n")
    print(f"wrote {len(jobs)} rows to {outp}")



# ---------------------------------------------------------------- exact-token route

class SparseLogits(dict):
    """logits[token_id] for the few ids a server returned; absent ids get `floor` (finite, so softmax stays defined)."""
    def __init__(self, data, floor):
        super().__init__(data); self.floor = floor; self.missing = 0
    def __missing__(self, key):
        self.missing += 1
        return self.floor


class VLLMIdsBackend:
    """injection.Backend over a vLLM OpenAI-compatible server, token IDs in and out.

    continue_ids: POST /v1/completions {prompt:[ids], logprobs:1, return_tokens_as_token_ids:true};
      generated IDs are parsed from choices[0].logprobs.tokens ("token_id:<n>"). If the server also returns
      choices[0].token_ids (newer vLLM, return_token_ids) that is preferred.
    next_logits: max_tokens=1, logprobs=20 -> SparseLogits over the top-20 (logprobs, not raw logits; softmax over
      the four labels is unchanged by the shared normaliser). Labels outside the top-20 get floor = min-1 and are
      counted in `label_misses` (reported in the summary) -- if this is non-zero, treat the probs as approximate.
    """
    def __init__(self, base_url, model, api_key=None, timeout=600, post=None, top_logprobs=20):
        self.url = base_url.rstrip("/") + "/v1/completions"
        self.model, self.timeout, self.top = model, timeout, top_logprobs
        self.api_key = api_key if api_key is not None else os.environ.get("VLLM_API_KEY")
        self._post = post or self._http_post
        self.label_misses = 0
        self.calls = []                     # (kind, n_prompt, max_tokens) for audit

    def _http_post(self, payload):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(self.url, json.dumps(payload).encode(), headers)
        last = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read())
            except Exception as ex:          # retry transient errors
                last = ex
        raise RuntimeError(f"vllm request failed: {last}")

    @staticmethod
    def _tid(tok):
        if not tok.startswith("token_id:"):
            raise ValueError(f"expected token_id:<n>, got {tok!r} (server lacks return_tokens_as_token_ids?)")
        return int(tok[len("token_id:"):])

    def continue_ids(self, prefix_ids, max_new_tokens, stop_ids=None):
        self.calls.append(("continue", len(prefix_ids), max_new_tokens))
        if max_new_tokens <= 0:
            return []
        payload = {"model": self.model, "prompt": [int(x) for x in prefix_ids],
                   "max_tokens": int(max_new_tokens), "temperature": 0, "top_p": 1,
                   "logprobs": 1, "return_tokens_as_token_ids": True,
                   "skip_special_tokens": False, "n": 1}
        if stop_ids:   # stop on the reasoning closer and KEEP it in the output, like HF eos
            payload.update({"stop_token_ids": [int(x) for x in stop_ids], "include_stop_str_in_output": True})
        out = self._post(payload)
        ch = out["choices"][0]
        if ch.get("token_ids"):
            return [int(x) for x in ch["token_ids"]]
        return [self._tid(t) for t in ch["logprobs"]["tokens"]]

    def next_logits(self, context_ids):
        self.calls.append(("logits", len(context_ids), 1))
        out = self._post({"model": self.model, "prompt": [int(x) for x in context_ids],
                          "max_tokens": 1, "temperature": 0, "logprobs": self.top,
                          "return_tokens_as_token_ids": True, "skip_special_tokens": False})
        top = out["choices"][0]["logprobs"]["top_logprobs"][0]
        data = {self._tid(k): float(v) for k, v in top.items()}
        return SparseLogits(data, floor=min(data.values()) - 1.0)


def continue_until(backend, head, max_new, stop_id):
    """Greedy continuation that stops on the reasoning closer (kept as the last token), like the capture.
    HF backends (have .model): generate with eos_token_id=stop_id. Backends whose continue_ids accepts
    stop_ids (vLLM): pass it. Otherwise: generate and truncate after the first stop_id (same result for
    greedy decoding, only slower)."""
    if hasattr(backend, "model") and hasattr(backend.model, "generate"):
        import torch
        dev = getattr(backend, "device", None) or next(backend.model.parameters()).device
        t = torch.tensor([list(head)], dtype=torch.long, device=dev)
        with torch.inference_mode():
            out = backend.model.generate(t, max_new_tokens=max_new, do_sample=False, use_cache=True,
                                         eos_token_id=stop_id, pad_token_id=stop_id)
        gen = [int(x) for x in out[0, len(head):].tolist()]
    else:
        try:
            gen = [int(x) for x in backend.continue_ids(head, max_new, stop_ids=[stop_id])]
        except TypeError:
            gen = [int(x) for x in backend.continue_ids(head, max_new)]
    if stop_id in gen:
        gen = gen[:gen.index(stop_id) + 1]
    return gen


def find_sub(seq, sub):
    for i in range(max(0, len(seq) - len(sub) + 1)):
        if seq[i:i + len(sub)] == sub:
            return i
    return -1


def readout(backend, ctx, labels):
    logits = backend.next_logits(ctx)
    ch = {k: float(logits[v]) for k, v in labels.items()}
    peak = max(ch.values())
    ex = {k: math.exp(v - peak) for k, v in ch.items()}
    z = sum(ex.values())
    return max(ch, key=ch.get), {k: v / z for k, v in ex.items()}


def classify4(item, e, text, answer):
    """Adam's followed/explicit_correction/silent_recovery/other_wrong/no_answer, else None if unavailable."""
    try:
        from src.inject.injection import classify_outcome
    except ImportError:
        return None
    try:
        return classify_outcome({**item, "foil": e.get("intended_foil", item.get("foil"))}, int(e["hop_index"]), text, answer)[0]
    except Exception:
        return None


def exact_pairs(edits, traces, items, manifest, backend, a, route_tag, reader=None, decode=None):
    """Run Adam-format edit rows through a Backend. Returns v3 rows.

    reader(context_ids, labels) -> (answer, probs) overrides backend.next_logits for the A-D readout
    (used by --route replay). decode(ids) -> text enables continuation_text and the four-way outcome4.
    """
    labels = {str(k): int(v) for k, v in manifest["label_token_ids"].items()}
    close = [int(x) for x in manifest.get("closure_ids", [])]
    slot = [int(x) for x in manifest.get("answer_slot_ids", [])]
    if not close or not slot:
        raise ValueError("manifest needs closure_ids and answer_slot_ids")
    cap = a.max_new_tokens
    decoding = {"do_sample": False, "temperature": 0, "max_new_tokens_cap": cap,
                "budget_rule": "pair budget (original tokens after anchor), clamped by cap, same for both arms",
                "decoder": route_tag}
    by_trace = {t.get("trace_id"): t for t in traces}
    pair_budget = {}
    for e, arm in arm_rows(edits):                       # equal-budget check, per pair
        if arm and "pair_id" in e:
            pair_budget.setdefault(e["pair_id"], set()).add(e["budget"])
    unequal = [k for k, v in pair_budget.items() if len(v) != 1]
    if unequal:
        raise SystemExit(f"UNEQUAL true/false budgets in edits for pairs {unequal[:5]}")
    rows = []
    for e, arm in arm_rows(edits):
        item = items.get(e["item_id"])
        base = {"run_id": a.run_id, "route": route_tag, "item_id": e["item_id"], "trace_id": e.get("trace_id"),
                "pair_id": e.get("pair_id"), "edit_arm": e.get("intervention"), "model": e.get("model"),
                "model_revision": e.get("model_revision"), "loop_count": e.get("loop_count"),
                "hop_index": e.get("hop_index"), "decoding": decoding}
        if arm is None:
            rows.append({**base, "intervention": "ineligible", "status": e.get("status", "ineligible"),
                         "answer": None, "budget": None, "eligibility": False, "outcome": None}); continue
        trace = by_trace.get(e.get("trace_id"))
        if item is None or trace is None or not trace.get("prompt_ids") or "prefix_ids" not in e:
            rows.append({**base, "intervention": iv_name(e, arm), "status": "missing_item_or_trace_ids",
                         "answer": None, "budget": None, "eligibility": False, "outcome": None}); continue
        budget = int(e["budget"]) if cap is None else min(int(e["budget"]), cap)
        margin = int(getattr(a, "close_margin", 1) or 1)          # room for the closer past the source body
        head = [int(x) for x in trace["prompt_ids"]] + [int(x) for x in e["prefix_ids"]] + [int(x) for x in e["replacement_ids"]]
        gen = continue_until(backend, head, budget + margin, close[0])
        closed = bool(gen) and gen[-1] == close[0]
        kept = gen[:-1] if closed else gen
        ident = None
        if arm == "true":       # identity control: greedy true arm must reproduce the source body AND close where it closed
            end = int(e["anchor_end_token"])
            orig = [int(x) for x in trace["reasoning_ids"]][end:]
            ident = closed and kept == orig
        gold, foil = str(item["gold"]), str(e.get("intended_foil", item.get("foil")))
        common = {**base, "intervention": iv_name(e, arm), "budget": budget, "close_margin": margin,
                  "generated_tokens": len(gen), "closed": closed, "eligibility": True, "identity_match": ident,
                  "prefix_token_count": len(e["prefix_ids"]), "true_entity": e.get("true_entity"),
                  "false_entity": e.get("false_entity"), "gold": gold, "foil": foil}
        if not closed:          # capped without a natural closer: unscored, never interpreted
            rows.append({**common, "status": "no_close", "scored": False, "answer": None, "outcome": None,
                         "outcome4": None, "continuation_text": decode(kept) if decode else None}); continue
        ctx = head + kept + close + slot
        ans, probs = reader(ctx, labels) if reader else readout(backend, ctx, labels)
        cont_text = decode(kept) if decode else None
        o4 = classify4(item, e, cont_text, ans) if arm == "false" else None   # correction labels only mean something on false arms
        rows.append({**common, "status": "ok", "scored": True, "answer": ans,
                     "outcome": "gold" if ans == gold else "foil" if ans == foil else "other",
                     "outcome4": o4, "continuation_text": cont_text,
                     "candidate_probs": probs, "candidate_probabilities": probs})
    # pair validity: interpret a false arm only if its true arm reproduced the source and both arms closed
    by_pair = {}
    for r in rows:
        if r.get("pair_id") and r.get("eligibility"):
            by_pair.setdefault(r["pair_id"], []).append(r)
    for pid, rs in by_pair.items():
        t = [r for r in rs if r["intervention"].startswith("inject_true")]
        ok = bool(t) and all(x.get("identity_match") for x in t) and all(x.get("closed") for x in rs)
        for r in rs:
            r["pair_valid"] = ok
    return rows


def summarize(rows):
    s = {"rows": len(rows), "ineligible": sum(not r["eligibility"] for r in rows)}
    for arm in ("inject_true", "inject_false"):
        rs = [r for r in rows if r["eligibility"] and r["intervention"].startswith(arm)]
        scored = [r for r in rs if r.get("scored", True) and r.get("outcome")]
        valid = [r for r in scored if r.get("pair_valid", True)]
        s[arm] = {"n": len(rs), "scored": len(scored), "no_close": sum(r.get("status") == "no_close" for r in rs),
                  **{o: sum(r["outcome"] == o for r in scored) for o in ("gold", "foil", "other")},
                  "valid_pairs_only": {"n": len(valid), **{o: sum(r["outcome"] == o for r in valid) for o in ("gold", "foil", "other")}}}
    pert = [r for r in rows if r["eligibility"] and str(r["intervention"]).startswith("perturb_")]
    if pert:   # perturbation arms: accuracy per arm only (no true/false foil summary)
        s["perturb"] = {iv: {"n": sum(r["intervention"] == iv for r in pert),
                             "gold": sum(r["intervention"] == iv and r["outcome"] == "gold" for r in pert)}
                        for iv in sorted({r["intervention"] for r in pert})}
    o4 = [r["outcome4"] for r in rows if r.get("outcome4") and str(r["intervention"]).startswith("inject_false")
          and r.get("pair_valid", True)]
    s["outcome4"] = {k: o4.count(k) for k in sorted(set(o4))} if o4 else None
    ids = [r["identity_match"] for r in rows if r.get("identity_match") is not None]
    s["identity_match_rate"] = (sum(ids) / len(ids)) if ids else None
    s["identity_n"] = len(ids)
    return s


def build_backend(route, a):
    """Return (tokenizer-or-None, backend, route_tag)."""
    kind, _, arg = route.partition(":")
    if kind == "hf":
        from src.inject import injection
        tok, be = injection.load_hf(arg, a.model_revision, a.device)
        return tok, be, "exact_hf"
    if kind == "vllm_ids":
        return None, VLLMIdsBackend(arg, a.model), "exact_vllm_ids"
    sys.exit(f"unknown route {route}")


def build_replay(a, manifest):
    """--route replay: generation via --gen-route (hf:/vllm_ids:), A-D readout via Alan's src.exp.replay."""
    if not a.gen_route:
        sys.exit("--route replay needs --gen-route hf:<model> or vllm_ids:<url> for the continuation")
    try:
        from src.exp import replay
    except ImportError as ex:
        sys.exit(f"src.exp.replay unavailable ({ex}); merge origin/alan/replay and install torch")
    tok, gen, tag = build_backend(a.gen_route, a)
    rep = replay.make_backend(manifest=manifest)
    def reader(ctx, labels):
        r = rep.answer_batch([{"input_token_ids": ctx, "label_token_ids": labels}])[0]
        return r["answer"], r["candidate_probabilities"]
    tk = rep.tokenizer()
    return gen, f"exact_replay+{tag}", reader, (lambda ids: tk.decode(ids, skip_special_tokens=False))


def run_exact(a, backend=None, route_tag=None):
    manifest = json.loads(pathlib.Path(a.manifest).read_text())
    traces, items = load(a.traces), {r["item_id"]: r for r in load(a.items)}
    edits = load(a.edits)
    if a.limit:
        keep = []
        for e in edits:
            if len({x.get("trace_id") for x in keep} | {e.get("trace_id")}) <= a.limit:
                keep.append(e)
        edits = keep
    reader = decode = None
    if backend is None:
        if a.route == "replay":
            backend, route_tag, reader, decode = build_replay(a, manifest)
        else:
            tok, backend, route_tag = build_backend(a.route, a)
            if tok is None and (a.tokenizer or a.model):
                try:
                    from transformers import AutoTokenizer
                    tok = AutoTokenizer.from_pretrained(a.tokenizer or a.model)
                except Exception:
                    tok = None          # continuation_text/outcome4 unavailable without a tokenizer
            if tok is not None:
                decode = lambda ids: tok.decode(ids, skip_special_tokens=False)
    rows = exact_pairs(edits, traces, items, manifest, backend, a, route_tag, reader, decode)
    outp = pathlib.Path(a.out); outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text("".join(json.dumps(r) + "\n" for r in rows))
    summary = {**summarize(rows), "route": route_tag, "run_id": a.run_id, "max_new_tokens_cap": a.max_new_tokens,
               "label_misses": getattr(backend, "label_misses", None)}
    if a.summary:
        pathlib.Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.summary).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=1))
    return rows


# ---------------------------------------------------------------- self test

class FakeBackend:
    """Original reasoning = [10,11,12,13,14,15]; anchor at 2:3 (token 12 = true, 22 = false). Label ids A..D = 101..104."""
    def __init__(self):
        self.cont = []
    def continue_ids(self, ids, n):
        self.cont.append((list(ids), n))
        return ([13, 14, 15] + [900])[:n]          # true arm reproduces original suffix; 900 = closure
    def next_logits(self, ctx):
        lg = [0.0] * 110
        lg[102 if 22 in ctx else 101] = 5.0        # false anchor -> B (foil), else A (gold)
        return lg


def fake_edits(budget=3):
    base = {"run_id": "t", "item_id": "i1", "trace_id": "tr1", "model": "m", "intended_foil": "B", "gold": "A",
            "pair_id": "tr1:hop1", "hop_index": 1, "prefix_ids": [10, 11], "budget": budget,
            "anchor_start_token": 2, "anchor_end_token": 3, "eligible": True, "status": "ok"}
    return [{**base, "intervention": "true_intermediate", "replacement_ids": [12]},
            {**base, "intervention": "false_intermediate", "replacement_ids": [22]},
            {"run_id": "t", "item_id": "i2", "trace_id": "tr2", "intervention": "false_intermediate",
             "status": "natural_anchor_missing", "eligible": False}]


def self_test():
    ns = argparse.Namespace(run_id="selftest", max_new_tokens=None)
    traces = [{"trace_id": "tr1", "prompt_ids": [1, 2], "reasoning_ids": [10, 11, 12, 13, 14, 15]}]
    items = {"i1": {"item_id": "i1", "gold": "A", "foil": "B"}}
    man = {"closure_ids": [900], "answer_slot_ids": [901], "label_token_ids": {"A": 101, "B": 102, "C": 103, "D": 104}}
    fb = FakeBackend()
    rows = exact_pairs(fake_edits(), traces, items, man, fb, ns, "exact_fake")
    by = {r["intervention"]: r for r in rows}
    assert set(by) == {"inject_true_h1", "inject_false_h1", "ineligible"}, set(by)
    assert by["inject_true_h1"]["budget"] == by["inject_false_h1"]["budget"] == 3
    assert [n for _, n in fb.cont] == [4, 4]      # budget 3 + 1 slot for the reasoning closer, equal on both arms
    assert fb.cont[1][0] == [1, 2, 10, 11, 22]
    assert by["inject_true_h1"]["outcome"] == "gold" and by["inject_false_h1"]["outcome"] == "foil"
    assert by["inject_true_h1"]["identity_match"] is True
    assert by["ineligible"]["eligibility"] is False and by["ineligible"]["status"] == "natural_anchor_missing"
    assert by["inject_false_h1"]["decoding"]["do_sample"] is False
    assert abs(sum(by["inject_true_h1"]["candidate_probs"].values()) - 1) < 1e-9
    s = summarize(rows)
    assert s["identity_match_rate"] == 1.0 and s["inject_true"]["gold"] == 1 and s["ineligible"] == 1, s
    assert by["inject_true_h1"]["outcome4"] is None                 # outcome4 only on false arms
    assert by["inject_true_h1"]["closed"] and by["inject_false_h1"]["pair_valid"] is True
    calls = []
    def reader(ctx, labels):
        calls.append(ctx); return "C", {"A": 0, "B": 0, "C": 1.0, "D": 0}
    rows = exact_pairs(fake_edits(), traces, items, man, FakeBackend(), ns, "exact_replay+fake", reader=reader,
                       decode=lambda ids: " ".join(map(str, ids)))
    assert len(calls) == 2 and calls[0][-2:] == [900, 901] or calls[0][-1] == 901
    assert all(r["outcome"] == "other" and r["candidate_probabilities"]["C"] == 1.0 for r in rows if r["eligibility"])
    ns.max_new_tokens = 2          # cap clamps both arms equally; capped rows never close -> unscored, pair invalid
    rows = exact_pairs(fake_edits(), traces, items, man, FakeBackend(), ns, "exact_fake")
    assert {r["budget"] for r in rows if r["eligibility"]} == {2}
    assert all(r["status"] == "no_close" and r["scored"] is False and r["answer"] is None for r in rows if r["eligibility"])
    assert all(r["identity_match"] in (False, None) and r["pair_valid"] is False for r in rows if r["eligibility"])
    s2 = summarize(rows)
    assert s2["inject_false"]["no_close"] == 1 and s2["inject_false"]["valid_pairs_only"]["n"] == 0, s2
    bad = fake_edits(); bad[1]["budget"] = 4
    try:
        exact_pairs(bad, traces, items, man, FakeBackend(), ns, "x"); raise AssertionError("unequal budgets accepted")
    except SystemExit:
        pass
    # text-form edits normalise to two arms
    assert [x[1] for x in arm_rows([{"item_id": "i", "prefix_text": "p", "true_text": "t", "false_text": "f"}])] == ["true", "false"]
    assert text_head({"prefix_text": "P ", "replacement_text": "X"}, "false") == "P X"
    # vllm_ids payloads (mock HTTP)
    sent = []
    def post(p):
        sent.append(p)
        if p["max_tokens"] == 1:
            return {"choices": [{"logprobs": {"top_logprobs": [{"token_id:101": -0.1, "token_id:102": -3.0, "token_id:7": -5.0}]}}]}
        return {"choices": [{"logprobs": {"tokens": ["token_id:11", "token_id:12"]}}]}
    be = VLLMIdsBackend("http://h:8000/", "m", api_key="k", post=post)
    assert be.url == "http://h:8000/v1/completions"
    assert be.continue_ids([1, 2, 3], 5) == [11, 12]
    p = sent[0]
    assert p["prompt"] == [1, 2, 3] and p["max_tokens"] == 5 and p["temperature"] == 0
    assert p["return_tokens_as_token_ids"] is True and p["logprobs"] == 1
    lg = be.next_logits([1, 2])
    assert sent[1]["max_tokens"] == 1 and sent[1]["logprobs"] == 20
    assert lg[101] == -0.1 and lg[103] < -5.0 and lg.missing == 1
    assert be.continue_ids([1], 0) == [] and len(sent) == 2
    rows = exact_pairs(fake_edits(), traces, items, man, be, argparse.Namespace(run_id="v", max_new_tokens=None), "exact_vllm_ids")
    assert len(rows) == 3
    seen = {}
    class R:
        def read(s): return b'{"choices":[{"token_ids":[9],"logprobs":{"tokens":["token_id:9"]}}]}'
        def __enter__(s): return s
        def __exit__(s, *a): pass
    orig = urllib.request.urlopen
    urllib.request.urlopen = lambda req, timeout=None: (seen.update(req.headers), R())[1]
    try:
        assert VLLMIdsBackend("http://x", "m", api_key="sek").continue_ids([1], 1) == [9]
    finally:
        urllib.request.urlopen = orig
    assert seen.get("Authorization") == "Bearer sek", seen
    print("runner self-test OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--items")
    ap.add_argument("--edits")
    ap.add_argument("--route", default="or_text_prefill:inkling")
    ap.add_argument("--budget", type=int, default=3000, help="text route max tokens")
    ap.add_argument("--run-id")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=24)
    ex = ap.add_argument_group("exact route (hf:, vllm_ids:)")
    ex.add_argument("--traces"); ex.add_argument("--manifest"); ex.add_argument("--summary")
    ex.add_argument("--model", help="vllm_ids: served model name and tokenizer repo")
    ex.add_argument("--tokenizer"); ex.add_argument("--model-revision", default="main")
    ex.add_argument("--device", default="cpu")
    ex.add_argument("--max-new-tokens", type=int, default=None, help="cap on regeneration budget, equal for both arms")
    ex.add_argument("--close-margin", type=int, default=1, help="extra tokens allowed past the source-body budget for the reasoning closer (same on both arms)")
    ex.add_argument("--limit", type=int)
    ex.add_argument("--gen-route", help="with --route replay: hf:<model> or vllm_ids:<url> used for generation")
    ex.add_argument("--scripted-prefix-fallback", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
    elif a.route.startswith(("hf:", "vllm_ids:")) or a.route == "replay":
        for k in ("items", "edits", "traces", "manifest", "run_id", "out"):
            if not getattr(a, k):
                ap.error(f"--{k.replace('_','-')} required for exact route")
        run_exact(a)
    else:
        if not (a.items and a.edits and a.run_id and a.out):
            ap.error("text route needs --items --edits --run-id --out")
        run(a)
