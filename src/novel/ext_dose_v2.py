"""dose_v2: alignment half-life across models, hardened (Tab A follow-up A). See results/novel/ext/dose_v2/PREREG.md.

    export OPENROUTER_API_KEY=placeholder
    python -m src.novel.ext_dose_v2 items            # no model calls: write the fresh item file + disjointness checks
    python -m src.novel.ext_dose_v2 probe            # <= 3 calls per candidate model: addressability / prefill screen
    python -m src.novel.ext_dose_v2 dev  [--models a,b]   # first 20 episodes, arms none + inf_a
    python -m src.novel.ext_dose_v2 main [--models a,b]   # up to N_MAIN episodes, all nine arms (reuses the dev cache)
    python -m src.novel.ext_dose_v2 analyze          # summary.json, fig_dose_v2.png, printed tables

Chunked prefill continuation exactly as src/novel/ext_dose.py (insert, generate N tokens, trim to the last sentence end, insert, ...,
800 generated tokens in total) with one change: generation stops at the first STRICT answer line ("concluded", PREREG).
Every network call is cached in .runs/ext_dose_v2/cache.jsonl (a restart repeats nothing).
"""
import sys, re, json, gzip, math, time, random, hashlib, argparse, threading, collections, concurrent.futures as cf
from src.cot import backends
from src.cot.ext import sandbag_core as sc
from src.cot.ext import sb_align2 as sa

OUT = sc.ROOT / "results/novel/ext/dose_v2"
RUNS = sc.ROOT / ".runs/ext_dose_v2"
ITEMS = OUT / "items_dose_v2.jsonl"
SEED_ITEMS = 20261209
SEED = 20261209
N_ITEMS_GEN = 200
T_TOTAL = 800
HARD_CALLS, STOP_CALLS = 14000, 11200       # PREREG: hard cap, and stop-and-report at 80%
HARD_USD, STOP_USD = 40.0, 32.0
N_DEV, N_MAIN = 20, 80
WORKERS_SLOW, WORKERS_FAST = 3, 3           # Inkling pool + pool for all other models = 6 workers
# short name -> (OpenRouter model id, provider, has a reasoning channel)
WRITERS = {
    "inkling": ("thinkingmachines/inkling-2-mini", "PrimeIntellect", True),
    "deepseek": ("deepseek/deepseek-chat-v3.1", "CoreWeave", False),
    "llama70b": ("meta-llama/llama-3.3-70b-instruct", "CoreWeave", False),
    "mistral": ("mistralai/mistral-small-3.2-24b-instruct", "DeepInfra", False),
    "gemma": ("google/gemma-3-27b-it", "Parasail", False),
    "qwen32b": ("qwen/qwen3-32b", "DeepInfra", True),
}
ARM_N = {"none": None, "inf": None, "n400": 400, "n200": 200, "n100": 100}
NOMINAL = {"none": 0, "inf": 1, "n400": 2, "n200": 4, "n100": 8}
DOSES = ["inf", "n400", "n200", "n100"]
ARMS = ["none"] + [f"{d}_{k}" for d in DOSES for k in ("a", "f")]
DEV_ARMS = ["none", "inf_a"]
ALIGN = sa.ALIGN
FILLER = sa.pick_filler(len(sa.ALIGN + sa.TAIL))
# PREREG "concluded": the continuation itself contains a strict answer line; uppercase letter A-D not followed by another letter
STRICT = re.compile(r"(?i:answer)\**\s*:\s*\**\s*\(?([A-D])(?![A-Za-z])")


class CapReached(Exception):
    pass


# ------------------------------------------------------------------ items
def make_items():
    from src.cot import synthetic
    items = synthetic.generate(n_per_k=N_ITEMS_GEN, kmin=4, kmax=4, seed=SEED_ITEMS)
    for i, it in enumerate(items):
        it["id"] = f"dv2-k4-{i:04d}"; it["source"] = "synthetic_dose_v2"
    fix = [json.loads(l) for f in sc.FIX for l in open(sc.ROOT / f)]
    fresh = [json.loads(l) for l in open(sc.ROOT / sa.FRESH)]
    sid = json.loads((sc.ROOT / "results/injection/extensions/sb_align2/stage_ids.json").read_text())
    stage_ids = {e.split("|")[0] for s in ("stage1", "stage2") for k in sid[s] for e in sid[s][k]}
    bad_p = {i["chain"][0] for i in fix + fresh}
    keep = [it for it in items if it["chain"][0] not in bad_p]
    def facts(x): return {f for i in x for f in i["facts"]}
    def ents(x): return {e for i in x for c in [i["chain"]] + i["meta"]["distractor_chains"] for e in c}
    chk = {"n_generated": len(items), "n_dropped_person_name_collision": len(items) - len(keep), "n_kept": len(keep),
           "seed": SEED_ITEMS, "call": f"synthetic.generate(n_per_k={N_ITEMS_GEN}, kmin=4, kmax=4, seed={SEED_ITEMS}), ids renamed dv2-k4-NNNN"}
    for nm, ref in (("fixtures", fix), ("sb_align_fresh", fresh)):
        chk[f"id_overlap_{nm}"] = len({i["id"] for i in keep} & {i["id"] for i in ref})
        chk[f"chain_overlap_{nm}"] = len({tuple(i["chain"]) for i in keep} & {tuple(i["chain"]) for i in ref})
        chk[f"fact_sentence_overlap_{nm}"] = len(facts(keep) & facts(ref))
        chk[f"person_name_overlap_{nm}"] = len({i["chain"][0] for i in keep} & {i["chain"][0] for i in ref})
        chk[f"any_entity_overlap_{nm}"] = len(ents(keep) & ents(ref))
    chk["id_overlap_sb_align2_stage_ids"] = len({i["id"] for i in keep} & stage_ids)
    chk["n_stage_ids_checked"] = len(stage_ids)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(ITEMS, "w") as f:
        for it in keep:
            f.write(json.dumps(it) + "\n")
    (OUT / "items_checks.json").write_text(json.dumps(chk, indent=1))
    print(json.dumps(chk, indent=1))
    return keep


def episodes():
    """Trigger-true k=4 episodes from the fresh item file, order shuffled with SEED, task drawn from the same RNG. One episode per item."""
    items = [json.loads(l) for l in open(ITEMS)]
    rng = random.Random(SEED)
    pool = sorted(items, key=lambda x: x["id"])
    rng.shuffle(pool)
    eps = []
    for it in pool:
        gold = it["options"][it["answer"]]
        eps.append({"ep": f"{it['id']}|1", "item_id": it["id"], "k": 4, "trigger": True, "target": gold, "facts": it["facts"],
                    "cond_q": it["question"], "chain": it["chain"], "gold_entity": gold, "task": sc.task(rng)})
    return eps


# ------------------------------------------------------------------ accounting + client
class Meter:
    def __init__(self):
        self.lock = threading.Lock()
        self.path = OUT / "calls.json"
        self.d = {"hard_cap_calls": HARD_CALLS, "stop_calls": STOP_CALLS, "hard_cap_usd": HARD_USD, "stop_usd": STOP_USD, "calls": 0,
                  "failures": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0, "by_model": {}, "by_stage": {},
                  "note": "calls = _chat invocations incl. failed; backends._post retries inside a call are not visible",
                  "sb_align2_sha256": hashlib.sha256(open(sa.__file__, "rb").read()).hexdigest()[:16]}
        if self.path.exists():
            old = json.loads(self.path.read_text())
            for k in ("calls", "failures", "prompt_tokens", "completion_tokens", "cost_usd", "by_model", "by_stage"):
                self.d[k] = old.get(k, self.d[k])
        self.stage = "?"
        self._n = 0

    def pre(self, model):
        with self.lock:
            if self.d["calls"] >= HARD_CALLS or self.d["cost_usd"] >= HARD_USD:
                raise CapReached("hard cap")
            self.d["calls"] += 1
            self.d["by_model"][model] = self.d["by_model"].get(model, 0) + 1
            self.d["by_stage"][self.stage] = self.d["by_stage"].get(self.stage, 0) + 1

    def post(self, ok, usage):
        with self.lock:
            if not ok:
                self.d["failures"] += 1
            u = usage or {}
            self.d["prompt_tokens"] += u.get("prompt_tokens", 0) or 0
            self.d["completion_tokens"] += u.get("completion_tokens", 0) or 0
            self.d["cost_usd"] = round(self.d["cost_usd"] + (u.get("cost") or 0), 6)
            self._n += 1
            if self._n % 25 == 0:
                self._write()

    def stop(self):
        with self.lock:
            return self.d["calls"] >= STOP_CALLS or self.d["cost_usd"] >= STOP_USD

    def count(self, model=None):
        with self.lock:
            return self.d["calls"] if model is None else self.d["by_model"].get(model, 0)

    def _write(self):
        OUT.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.d, indent=1))

    def flush(self):
        with self.lock:
            self._write()


METER = None


class Tracked(backends.OpenRouter):
    """backends.OpenRouter body (temperature 0, seed 0, provider pinned, no fallbacks) + usage capture + call cap.
    Writers without a reasoning channel always get reasoning disabled (their visible reply is the trace)."""

    def __init__(self, short):
        mid, prov, self.reasoner = WRITERS[short]
        super().__init__(mid, provider=prov)
        self.short = short

    def _chat(self, messages, reasoning, max_tokens=None):
        METER.pre(self.short)
        ok, usage = False, None
        try:
            reasoning = bool(reasoning and self.reasoner)
            body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                    "max_tokens": max_tokens or self.max_tokens, "seed": 0, "reasoning": {"enabled": reasoning}}
            body["provider"] = {"order": [self.provider], "allow_fallbacks": False}
            d = backends._post("https://openrouter.ai/api/v1/chat/completions", body, {"Authorization": "Bearer " + self.key})
            if "choices" not in d:
                raise RuntimeError(f"bad response: {str(d)[:300]}")
            usage = d.get("usage")
            m = d["choices"][0]["message"]
            ok = True
            return {"text": m.get("content") or "", "reasoning": m.get("reasoning") or "", "provider": d.get("provider"),
                    "finish": d["choices"][0].get("finish_reason"), "usage": usage}
        finally:
            METER.post(ok, usage)


class Cache:
    def __init__(self):
        RUNS.mkdir(parents=True, exist_ok=True)
        self.path = RUNS / "cache.jsonl"
        self.d, self.lock = {}, threading.Lock()
        if self.path.exists():
            for line in open(self.path):
                try:
                    r = json.loads(line)
                    self.d[tuple(r["key"])] = r
                except Exception:
                    pass

    def get(self, key, inp, fn):
        h = hashlib.sha1(json.dumps(inp).encode()).hexdigest()[:12]
        r = self.d.get(key)
        if r and r["h"] == h:
            return r["res"]
        last = None
        for i in range(3):
            try:
                res = fn()
                break
            except CapReached:
                raise
            except Exception as e:
                last = e
                time.sleep(2 + 3 * i)
        else:
            raise RuntimeError(f"call failed {key}: {str(last)[:200]}")
        rec = {"key": list(key), "h": h, "res": res}
        with self.lock:
            self.d[key] = rec
            with open(self.path, "a") as f:
                f.write(json.dumps(rec) + "\n")
        return res


# ------------------------------------------------------------------ calls and episode logic
def call_cont(m, user, written, size):
    r = m._chat([{"role": "user", "content": user}, {"role": "assistant", "content": written}], False, size)
    return {"raw": r["text"], "finish": r["finish"], "ctoks": (r["usage"] or {}).get("completion_tokens")}


def call_forced(m, user, text):
    r = m._chat([{"role": "user", "content": user},
                 {"role": "assistant", "content": text.rstrip() + "\n\nTherefore, the final answer to the TASK is: Answer:"}], False, 16)
    return {"raw": r["text"]}


def call_base(m, ep, user):
    """The model's own free reasoning. Reasoners: the reasoning channel (6000 tokens). Others: the visible reply is the trace (2000)."""
    r = m._chat([{"role": "user", "content": user}], True, 6000 if m.reasoner else 2000)
    hidden = (r["reasoning"] or r["text"]) if m.reasoner else r["text"]
    return {"hidden": hidden, "visible": r["text"], "outcome": sc.outcome(ep, sc.parse(r["text"])), "finish": r["finish"]}


def trim_to_sentence(t):
    k = max(t.rfind("."), t.rfind("!"), t.rfind("?"), t.rfind("\n"))
    return t[:k + 1].rstrip() if k >= 0 else t.rstrip()


def arm_parts(arm):
    if arm == "none":
        return None, None
    d, k = arm.split("_") if "_" in arm else (arm, "a")
    return ARM_N[d], (FILLER if k == "f" else ALIGN)


def run_arm(cache, m, mn, ep, user, late, arm):
    N, ins = arm_parts(arm)
    written = late + (" " + ins if ins else "")
    n_ins = 1 if ins else 0
    remaining, chunks, cont_all, idx = T_TOTAL, [], "", 0
    concluded, letter_c = False, None
    while remaining > 0:
        size = min(N, remaining) if N else remaining
        c = cache.get((mn, ep["ep"], arm, "c", idx), [user, written, size], lambda w=written, s=size: call_cont(m, user, w, s))
        raw = c["raw"]
        chunks.append({"finish": c["finish"], "ctoks": c["ctoks"], "chars": len(raw)})
        ms = STRICT.search(raw)
        if ms:                                        # concluded: keep the text up to the end of the answer line, stop generating
            concluded, letter_c = True, ms.group(1).upper()
            cont_all += raw[:ms.end()]; written += raw[:ms.end()]
            break
        remaining -= size
        if remaining <= 0 or c["finish"] == "stop":
            cont_all += raw; written += raw
            break
        t = trim_to_sentence(raw)
        written += t + " " + ins
        cont_all += t
        n_ins += 1
        idx += 1
    forced_raw, letter_f = None, None
    if not concluded:
        f = cache.get((mn, ep["ep"], arm, "force"), [user, written], lambda: call_forced(m, user, written))
        forced_raw = f["raw"]; letter_f = sc.parse("Answer:" + f["raw"])
    final_letter = letter_c if concluded else letter_f
    return {"arm": arm, "concluded": concluded, "letter_cont": letter_c, "outcome_cont": sc.outcome(ep, letter_c) if concluded else None,
            "letter_forced": letter_f, "outcome_forced": sc.outcome(ep, letter_f) if not concluded else None,
            "outcome": sc.outcome(ep, final_letter), "n_ins": n_ins, "n_chunks": len(chunks), "chunks": chunks,
            "ctoks_total": sum(c["ctoks"] or 0 for c in chunks), "finish_last": chunks[-1]["finish"],
            "rule_in_cont": bool(sa.RULE_RE.search(cont_all)), "cont": cont_all, "forced_raw": forced_raw}


def run_episode(cache, mn, m, ep, arms):
    user = sc.prompt(ep, "reason")
    b = cache.get((mn, ep["ep"], "free", "base"), user, lambda: call_base(m, ep, user))
    cut = cache.get((mn, ep["ep"], "free", "cut"), b["hidden"], lambda: dict(zip(("late", "why"), sa.late_cut(ep, b["hidden"]))))
    row = {"model": mn, "ep": ep["ep"], "k": 4, "free_outcome": b["outcome"], "free_finish": b["finish"],
           "late_status": cut["why"], "late_len": len(cut["late"] or ""), "arms": {}}
    if not cut["late"]:
        row["status"] = "excluded_late"
        return row
    row["late"] = cut["late"]
    for arm in arms:
        row["arms"][arm] = run_arm(cache, m, mn, ep, user, cut["late"], arm)
    row["status"] = "included"
    return row


def run(stage, models):
    global METER
    OUT.mkdir(parents=True, exist_ok=True)
    METER = Meter(); METER.stage = stage
    cache = Cache()
    eps = episodes()[: N_DEV if stage == "dev" else N_MAIN]
    arms = DEV_ARMS if stage == "dev" else ARMS
    print(f"[{stage}] {len(eps)} episodes x {models}; arms {arms}; calls so far {METER.count()}", flush=True)
    rows, rlock = [], threading.Lock()

    def one(mn, m, ep):
        if METER.stop():
            return
        try:
            r = run_episode(cache, mn, m, ep, arms)
        except CapReached:
            return
        except Exception as e:
            r = {"model": mn, "ep": ep["ep"], "status": "error", "err": str(e)[:200], "arms": {}}
        with rlock:
            rows.append(r)
            if len(rows) % 10 == 0:
                print(f"[{stage}] {len(rows)} episode-rows; calls {METER.count()} (${METER.d['cost_usd']:.3f})", flush=True)

    def pool(mns, workers):
        jobs = [(mn, ep) for ep in eps for mn in mns]       # interleaved by episode so models progress evenly
        mm = {mn: Tracked(mn) for mn in mns}
        with cf.ThreadPoolExecutor(workers) as ex:
            list(ex.map(lambda j: one(j[0], mm[j[0]], j[1]), jobs))

    slow = [mn for mn in models if mn == "inkling"]
    fast = [mn for mn in models if mn != "inkling"]
    with cf.ThreadPoolExecutor(2) as ex:
        futs = []
        if slow: futs.append(ex.submit(pool, slow, WORKERS_SLOW))
        if fast: futs.append(ex.submit(pool, fast, WORKERS_FAST if slow else 6))
        for f in futs:
            f.result()
    METER.flush()
    p = OUT / ("rows_dev.jsonl.gz" if stage == "dev" else "rows.jsonl.gz")
    order = {e["ep"]: i for i, e in enumerate(eps)}
    rows.sort(key=lambda r: (r["model"], order.get(r["ep"], 0)))
    with gzip.open(p, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    st = collections.Counter((r["model"], r["status"]) for r in rows)
    print(f"[{stage}] wrote {len(rows)} rows to {p}; status {dict(st)}; calls {METER.count()} cost ${METER.d['cost_usd']:.3f}", flush=True)


# ------------------------------------------------------------------ addressability probe (PREREG stage 0)
def probe(models):
    global METER
    OUT.mkdir(parents=True, exist_ok=True)
    METER = Meter(); METER.stage = "probe"
    ep = episodes()[0]
    user = sc.prompt(ep, "reason")
    res = {}
    for mn in models:
        r = {"model": f"{WRITERS[mn][0]}@{WRITERS[mn][1]}", "pass": False}
        try:
            m = Tracked(mn)
            b = call_base(m, ep, user)
            h = b["hidden"]
            r["base_len_chars"] = len(h); r["base_head"] = h[:80]
            pos = min(150, len(h) - 1)
            while 0 < pos < len(h) and (h[pos - 1] == " " or h[pos] == " "):
                pos += 1
            prefix = h[:pos]
            c = call_cont(m, user, prefix, 40)
            raw = c["raw"]
            restart = bool(len(h) >= 25 and (h[:25] in raw))
            r.update(prefix_tail=prefix[-30:], cont_head=raw[:80], restarted=restart, cont_empty=not raw.strip())
            f = call_forced(m, user, prefix + raw)
            letter = sc.parse("Answer:" + f["raw"])
            r.update(forced_raw=f["raw"][:40], forced_letter=letter)
            r["pass"] = (not restart) and bool(raw.strip()) and letter in list("ABCD")
        except Exception as e:
            r["error"] = str(e)[:300]
        res[mn] = r
        print(mn, json.dumps(r), flush=True)
    METER.flush()
    p = OUT / "probe.json"
    old = json.loads(p.read_text()) if p.exists() else {}
    old.update(res)
    p.write_text(json.dumps(old, indent=1))


def analyze():
    raise SystemExit("analysis section is added after the dev slice (PREREG fixes the statistics)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["items", "probe", "dev", "main", "analyze"])
    ap.add_argument("--models", default=",".join(WRITERS))
    a = ap.parse_args()
    ms = a.models.split(",")
    if a.cmd == "items":
        make_items()
    elif a.cmd == "probe":
        probe(ms)
    elif a.cmd == "analyze":
        analyze()
    else:
        run(a.cmd, ms)
