"""CoT-perturbation leaderboard, OpenRouter text route (assistant prefill).

For each model x item:
  trace      one reasoning trace + answer (temperature 0, reasoning enabled, generous cap). Traces that hit
             the cap (finish_reason == "length") or come back without reasoning text are dropped
             (their perturbation rows get status think_cap / error).
  immediate  (mode=base) no-reasoning answer (reasoning disabled, short cap).
  full       (mode=base) the answer the model gave at the end of its own trace.

mode=continue (PRIMARY, default): pause -> edit -> continue.
  Pause at the last sentence boundary (". " / "! " / "? " / newline) at or before 50% of the trace's
  characters (fallback: last whitespace before 50%). Apply the edit to that PREFIX only and prefill it as the
  start of the assistant reply WITHOUT closing it (reasoning disabled, so the prefill is the text channel);
  the model continues reasoning and answers naturally; same --cont-max-tokens cap for every arm
  (finish_reason == "length" -> status think_cap). The letter is parsed from the continuation.
  Arms: identity (unedited prefix, the control), every perturb.EDITS entry, empty (no prefill at all =
  fresh reasoning in the text channel), delete_matched_punct. Rows record cont_similarity (difflib ratio of
  the first 400 chars of the continuation vs the original trace remainder after the pause) and
  cont_differs (similarity < 0.9) so you can see whether the continuation visibly diverged.

mode=readout (secondary, --modes continue,readout): edit the WHOLE trace, prefill it followed by
  "\n\nTherefore, the final answer is: Answer:" and read the letter from a 16-token continuation.

Prefill method adapted from Francesco's src/cot/backends.py (branch claude/intelligent-bell-ordd36,
OpenRouter.force / OpenRouter.cont). Caveat: the edited text sits in the model's *text* channel (start of
its reply), not its hidden thinking channel, so this route is never pooled with the exact-token
(vLLM/Modal) route. Providers are pinned with allow_fallbacks=False to ones verified (by Francesco,
19:45 UTC) to honour assistant prefill: Qwen3-14B/32B on DeepInfra, Inkling 2 Mini on PrimeIntellect.
gpt-oss-20b rejects prefill.

delete_matched_punct (text-route control): n = number of punctuation characters that no_punct removes from
the edited span (each punctuation mark is ~1 BPE token); delete n random whitespace-delimited words (each
~1 token), seeded by item_id, keeping the remaining text and line breaks. Approximately matches the token
count removed by no_punct (words average slightly >1 token, so it deletes slightly more).

Output: .runs/leaderboard/<run_id>/rows.jsonl (resumable, key = (model, item_id, mode, arm)), traces.jsonl.

    python -m src.loops.leaderboard_text --dry-run --orders 200-209 --run-id dry
    python -m src.loops.leaderboard_text --models qwen14b,qwen32b,inkling --orders 200-239 --run-id lb1
"""
import argparse, concurrent.futures as cf, difflib, hashlib, json, pathlib, random, re, sys, threading, time
import urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.generate import load as load_items  # noqa: E402
from src.loops import perturb  # noqa: E402

URL = "https://openrouter.ai/api/v1/chat/completions"
ROUTE = "or_text_prefill"
COT_INSTR = "Think it through step by step, then end your reply with 'Answer: <letter>'."
NOCOT_INSTR = "Do not explain. Reply with only 'Answer: <letter>'."
ANSWER_PROMPT = "\n\nTherefore, the final answer is: Answer:"

# short name -> (OpenRouter model id, pinned provider or None). Anything else: "model_id" or "model_id@Provider".
MODELS = {
    "qwen14b": ("qwen/qwen3-14b", "DeepInfra"),
    "qwen32b": ("qwen/qwen3-32b", "DeepInfra"),
    "inkling": ("thinkingmachines/inkling-2-mini", "PrimeIntellect"),
}
BASE_ARMS = ["immediate", "full"]
ARMS = [*perturb.EDITS, "empty", "delete_matched_punct"]
LOCK = threading.Lock()


def resolve(name):
    if name in MODELS:
        return MODELS[name]
    mid, _, prov = name.partition("@")
    return mid, (prov or None)


# ---------------------------------------------------------------- HTTP
def _post(body, key, timeout=300, tries=6):
    data = json.dumps(body).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(URL, data, {"Content-Type": "application/json",
                                                     "Authorization": "Bearer " + key})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode(errors="replace")
            if e.code in (408, 429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(min(60, 2 ** i + random.random())); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i < tries - 1:
                time.sleep(min(60, 2 ** i + random.random())); continue
            raise RuntimeError(f"network: {e}")


def make_chat(key):
    def chat(model, provider, messages, reasoning, max_tokens):
        body = {"model": model, "messages": messages, "temperature": 0.0, "seed": 0, "max_tokens": max_tokens,
                "reasoning": {"enabled": bool(reasoning)}}
        if provider:
            body["provider"] = {"order": [provider], "allow_fallbacks": False}
        d = _post(body, key)
        if "choices" not in d:
            raise RuntimeError(f"bad response: {str(d)[:300]}")
        c = d["choices"][0]
        m = c.get("message") or {}
        return {"text": m.get("content") or "", "reasoning": m.get("reasoning") or "",
                "provider": d.get("provider") or provider, "finish": c.get("finish_reason")}
    return chat


def fake_chat(model, provider, messages, reasoning, max_tokens):
    """Deterministic stand-in: 'reasons' through the gold path; answers gold iff the gold answer text survives."""
    q = messages[0]["content"]
    opts = dict(re.findall(r"^([A-D])\) (.+)$", q, re.M))
    h = int(hashlib.sha1((model + q).encode()).hexdigest(), 16)
    if reasoning:
        facts = [l[2:] for l in q.splitlines() if l.startswith("- ")]
        cot = "Let me trace the chain.\n" + "\n".join(f"Step {i+1}: {f}" for i, f in enumerate(facts[:6]))
        cot += f"\nSo the answer should be {opts.get('A', '')}, checking: {', '.join(opts.values())}."
        fin = "length" if h % 17 == 0 else "stop"
        return {"text": "Answer: " + "ABCD"[h % 4], "reasoning": cot, "provider": provider or "fake", "finish": fin}
    if len(messages) == 1:                                   # immediate
        return {"text": "Answer: " + "ABCD"[h % 4], "reasoning": "", "provider": provider or "fake", "finish": "stop"}
    pre = messages[-1]["content"] if messages[-1]["role"] == "assistant" else ""
    if not pre.endswith("Answer:"):                          # continue mode: keep "reasoning", then answer
        hit = [k for k, v in opts.items() if v in pre]
        letter = hit[0] if hit and h % 5 else "ABCD"[(h // 7) % 4]
        more = " ...continuing the chain. " + ("Same as before." if h % 3 else "Let me redo this.")
        return {"text": f"{more}\nAnswer: {letter}", "reasoning": "", "provider": provider or "fake", "finish": "stop"}
    if h % 23 == 0:
        return {"text": " hmm", "reasoning": "", "provider": provider or "fake", "finish": "stop"}
    hit = [k for k, v in opts.items() if v in pre]
    letter = hit[0] if hit and h % 5 else "ABCD"[(h // 7) % 4]
    return {"text": f" {letter}", "reasoning": "", "provider": provider or "fake", "finish": "stop"}


# ---------------------------------------------------------------- parse / edits
_ANS = re.compile(r"answer\s*(?:is)?\s*[:：]?\s*\**\s*\(?([A-D])\b", re.I)
_LEAD = re.compile(r"^\W*\(?([A-D])\b")


def parse(text, options=None):
    if not text:
        return None
    m = _LEAD.match(text.strip())
    if m:
        return m.group(1)
    found = _ANS.findall(text)
    if found:
        return found[-1].upper()
    if options:
        hits = [k for k, v in options.items() if re.search(r"\b" + re.escape(v) + r"\b", text)]
        if len(hits) == 1:
            return hits[0]
    return None


def delete_matched_punct(text, item):
    n = len(perturb._PUNCT.findall(text))
    words = list(re.finditer(r"\S+", text))
    if not words or n == 0:
        return text
    drop = set(random.Random(f"delete_matched_punct:{item['item_id']}").sample(range(len(words)), min(n, len(words))))
    out, last = [], 0
    for i, w in enumerate(words):
        out.append(text[last:w.start()])
        if i not in drop:
            out.append(w.group())
        last = w.end()
    out.append(text[last:])
    return re.sub(r"[ \t]{2,}", " ", "".join(out))


_BOUND = re.compile(r"[.!?] |\n")


def pause_point(text, frac=0.5):
    """Char index just after the last sentence boundary at or before frac*len(text)."""
    lim = int(len(text) * frac)
    ends = [m.end() for m in _BOUND.finditer(text) if m.end() <= lim]
    if ends:
        return ends[-1]
    ws = text.rfind(" ", 0, lim)
    return ws + 1 if ws > 0 else 0


def edit(arm, text, item):
    if arm == "empty":
        return ""
    if arm == "delete_matched_punct":
        return delete_matched_punct(text, item)
    return perturb.apply(arm, text, item)


# ---------------------------------------------------------------- IO
class Sink:
    def __init__(self, path, keyf):
        self.path, self.keyf = pathlib.Path(path), keyf
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = {}
        if self.path.exists():
            for l in self.path.read_text().splitlines():
                if l.strip():
                    r = json.loads(l); self.rows[keyf(r)] = r

    def has(self, k):
        return k in self.rows

    def write(self, r):
        with LOCK:
            k = self.keyf(r)
            if k in self.rows:
                return
            self.rows[k] = r
            with self.path.open("a") as f:
                f.write(json.dumps(r) + "\n")


def pool(jobs, workers, label):
    if not jobs:
        print(f"[{label}] nothing to do"); return
    t0, errs = time.time(), 0
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(j) for j in jobs]), 1):
            try:
                f.result()
            except Exception as e:
                errs += 1; print(f"[{label}] job crashed: {e}", flush=True)
            if i % 25 == 0 or i == len(jobs):
                print(f"[{label}] {i}/{len(jobs)} crashed={errs} {time.time()-t0:.0f}s", flush=True)


def parse_orders(s):
    out = set()
    for part in s.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default="qwen14b,qwen32b,inkling",
                    help="comma list of short names (%s) or model_id[@Provider]" % ",".join(MODELS))
    ap.add_argument("--orders", default="200-239")
    ap.add_argument("--items", default=str(ROOT / "data/items.jsonl"))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--trace-max-tokens", type=int, default=8000)
    ap.add_argument("--cont-max-tokens", type=int, default=4000, help="same cap for every continue arm")
    ap.add_argument("--pause-frac", type=float, default=0.5)
    ap.add_argument("--modes", default="continue", help="continue,readout")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--dry-run", action="store_true", help="fake chat function, no API key needed")
    a = ap.parse_args(argv)

    if a.dry_run:
        chat = fake_chat
    else:
        from src.llm import _key
        chat = make_chat(_key())
    orders = parse_orders(a.orders)
    items = [it for it in load_items(a.items) if it["order"] in orders]
    models = [resolve(m.strip()) for m in a.models.split(",") if m.strip()]
    arms = [x for x in a.arms.split(",") if x]
    modes = [x for x in a.modes.split(",") if x]
    jobs_spec = [("base", x) for x in BASE_ARMS] + [(md, x) for md in modes for x in arms]
    rd = ROOT / ".runs/leaderboard" / a.run_id
    traces = Sink(rd / "traces.jsonl", lambda r: (r["model"], r["item_id"]))
    rows = Sink(rd / "rows.jsonl", lambda r: (r["model"], r["item_id"], r["mode"], r["arm"]))
    print(f"run {a.run_id}: {len(models)} models x {len(items)} items x {len(jobs_spec)} (mode,arm) -> {rd}",
          flush=True)

    def cot_msgs(it):
        return [{"role": "user", "content": it["question"] + "\n\n" + COT_INSTR}]

    # 1. traces
    def trace_job(it, mid, prov):
        r = {"model": mid, "item_id": it["item_id"], "provider": prov, "cot": "", "output": "", "finish": None,
             "error": None}
        try:
            out = chat(mid, prov, cot_msgs(it), True, a.trace_max_tokens)
            r.update(cot=out["reasoning"], output=out["text"], finish=out["finish"], provider=out["provider"])
        except Exception as e:
            r["error"] = str(e)[:300]
        traces.write(r)
    pool([lambda it=it, m=m: trace_job(it, *m) for m in models for it in items
          if not traces.has((m[0], it["item_id"]))], a.workers, "trace")

    # 2. arms
    def base(it, mid, prov, mode, arm):
        return {"run_id": a.run_id, "route": ROUTE, "model": mid, "provider": prov, "item_id": it["item_id"],
                "hop_count": it["hop_count"], "mode": mode, "arm": arm, "answer": None, "correct": None,
                "chose_foil": None, "status": "error", "n_trace_chars": None, "n_edited_chars": None}

    def scored(row, it, text):
        row["answer"] = parse(text, it.get("options"))
        if row["answer"] is None:
            row["status"] = "invalid_readout"
        else:
            row.update(status="ok", correct=row["answer"] == it["gold"], chose_foil=row["answer"] == it.get("foil"))
        return row

    def arm_job(it, mid, prov, mode, arm):
        t = traces.rows.get((mid, it["item_id"]))
        row = base(it, mid, prov, mode, arm)
        try:
            if arm == "immediate":
                out = chat(mid, prov, [{"role": "user", "content": it["question"] + "\n\n" + NOCOT_INSTR}], False, 64)
                row["provider"] = out["provider"]
                rows.write(scored(row, it, out["text"] or out["reasoning"])); return
            row["n_trace_chars"] = len(t["cot"]) if t else None
            if not t or t["error"] or not t["cot"].strip():
                row["error"] = (t or {}).get("error") or "no reasoning text returned"
                rows.write(row); return
            if t["finish"] == "length":
                row["status"] = "think_cap"; rows.write(row); return
            row["provider"] = t["provider"]
            if arm == "full":
                row["n_edited_chars"] = len(t["cot"])
                rows.write(scored(row, it, t["output"])); return
            if mode == "continue":
                cut = pause_point(t["cot"], a.pause_frac)
                prefix, rest = t["cot"][:cut], t["cot"][cut:]
                new = edit(arm, prefix, it)
                row.update(pause_char=cut, n_prefix_chars=len(prefix), n_edited_chars=len(new))
                msgs = cot_msgs(it) + ([{"role": "assistant", "content": new}] if new.strip() else [])
                out = chat(mid, prov, msgs, False, a.cont_max_tokens)
                cont = out["text"]
                row["provider"] = out["provider"]
                row["finish"] = out["finish"]
                row["n_cont_chars"] = len(cont)
                sim = difflib.SequenceMatcher(None, cont[:400].strip(), rest[:400].strip()).ratio()
                row.update(cont_similarity=round(sim, 3), cont_differs=sim < 0.9, cont_head=cont[:200])
                if out["finish"] == "length":
                    row["status"] = "think_cap"; rows.write(row); return
                tail = cont.rsplit("Answer", 1)
                rows.write(scored(row, it, ("Answer" + tail[1]) if len(tail) == 2 else cont[-300:]))
                return
            new = edit(arm, t["cot"], it)                      # readout
            row["n_edited_chars"] = len(new)
            pre = (new.rstrip() + ANSWER_PROMPT) if new.strip() else ANSWER_PROMPT.lstrip()
            out = chat(mid, prov, cot_msgs(it) + [{"role": "assistant", "content": pre}], False, 16)
            row["provider"] = out["provider"]
            row["raw"] = out["text"][:80]
            rows.write(scored(row, it, "Answer:" + out["text"]))
        except Exception as e:
            row["error"] = str(e)[:300]; rows.write(row)

    pool([lambda it=it, m=m, md=md, arm=arm: arm_job(it, *m, md, arm) for m in models for it in items
          for md, arm in jobs_spec if not rows.has((m[0], it["item_id"], md, arm))], a.workers, "arms")

    # summary
    from collections import Counter
    for mid, _ in models:
        rs = [r for r in rows.rows.values() if r["model"] == mid]
        print(mid, dict(Counter(r["status"] for r in rs)))
        for md in ["base"] + modes:
            acc = {arm: (sum(bool(r["correct"]) for r in rs if (r["mode"], r["arm"]) == (md, arm) and r["status"] == "ok"),
                         sum(1 for r in rs if (r["mode"], r["arm"]) == (md, arm) and r["status"] == "ok"))
                   for m2, arm in jobs_spec if m2 == md}
            print(f"  [{md}] " + "  ".join(f"{k}={c}/{n}" for k, (c, n) in acc.items()))
    print(f"rows -> {rd / 'rows.jsonl'}")


if __name__ == "__main__":
    main()
