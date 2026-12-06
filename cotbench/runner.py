"""Run engine. A run = models x puzzles x arms x readouts:

1. For each (model, puzzle), get the model's own full reasoning: a saved trace (the team's published ones or an
   earlier live one) or a live call. This writes a `trace` row.
2. For each arm (an intervention with fixed parameters), build the edited reasoning and its matched control from
   that trace, then read the answer out with each readout:
       force     the reasoning is closed right after the (edited) text and the answer is read immediately
       continue  the model keeps reasoning from the (edited) text, then answers
       budget    it continues for a few tokens (`budget_tokens`), then the answer is forced
3. Score both arms, write one row per (model, puzzle, arm, readout) as soon as it is ready.

Rows stream into the store, so the dashboard shows results while the run is going. Every model call is cached,
so resuming or re-running a run only pays for calls it has not made before.
"""
from __future__ import annotations

import concurrent.futures as cf
import os
import threading
import time
import traceback

from . import data, interventions as ivs, stats, suites, textutil as tu
from .models import CallCache, ModelError, client_for, resolve
from .scoring import classify_continuation, parse_answer, verdict

READOUTS = {
    "force": "Forced answer: close the reasoning right after the text and read the answer",
    "continue": "Continue: the model keeps reasoning from the text, then answers",
    "budget": "Short continuation (budget_tokens), then a forced answer",
}

DEFAULT_OPTIONS = {
    "reuse_traces": True,       # use saved traces (published or earlier live) when present
    "only_correct": True,       # edit only traces whose own answer was right (the team's convention)
    "keep_conclusion": False,   # edit the full trace instead of the pre-answer cut (answer-leak risk)
    "same_items": False,        # keep only puzzles every model got right, so models share one cohort
    "workers": 12,
    "continue_tokens": 3000,    # src/cot/backends cont() default
    "budget_tokens": 64,
    "trace_max_tokens": 6000,   # COT_MAX_TOKENS default
    "temperature": 0.0,
    "seed": 0,
}
LIMITS = {"models": 12, "items": 400, "arms": 80, "units": 30000}


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    return list(value)


def normalize(raw: dict) -> dict:
    """Validate a run request and expand it into concrete arms and puzzle ids (raises ValueError)."""
    raw = dict(raw or {})
    suite = raw.get("suite")
    if suite:
        raw = suites.apply(suite, raw)
    infos, seen = [], set()
    for spec in _as_list(raw.get("models")):
        info = resolve(spec)
        if info.key not in seen:
            seen.add(info.key)
            infos.append(info)
    if not infos:
        raise ValueError("Pick at least one model.")
    readouts = _as_list(raw.get("readouts")) or ["force"]
    for ro in readouts:
        if ro not in READOUTS:
            raise ValueError(f"Unknown readout {ro!r}. Use one of: {', '.join(READOUTS)}")
    entries = raw.get("interventions") or raw.get("edits") or []
    if isinstance(entries, (str, dict)):
        entries = [entries]
    arms, by_key = [], {}
    for entry in entries:
        entry = {"id": entry} if isinstance(entry, str) else dict(entry)
        own = _as_list(entry.get("readouts")) or readouts
        for ro in own:
            if ro not in READOUTS:
                raise ValueError(f"Unknown readout {ro!r} for {entry.get('id')}.")
        for iv_id, params, label in ivs.expand(entry):
            key = ivs.arm_key(iv_id, params)
            iv = ivs.get(iv_id)
            if key in by_key:
                by_key[key]["readouts"] = list(dict.fromkeys(by_key[key]["readouts"] + own))
                continue
            arm = {"key": key, "id": iv_id, "params": params, "label": label, "readouts": list(own),
                   "family": iv.family, "corrupts": iv.corrupts, "needs_trace": iv.needs_trace}
            by_key[key] = arm
            arms.append(arm)
    if not arms:
        raise ValueError("Pick at least one way of changing the reasoning.")
    ds = dict(raw.get("dataset") or {})
    dataset = {"name": ds.get("name") or "frozen", "split": ds.get("split", "heldout"),
               "hops": [int(h) for h in _as_list(ds.get("hops"))] or None,
               "n_per_hop": int(ds.get("n_per_hop", 3) or 0),
               "seed": None if ds.get("seed") in (None, "") else int(ds["seed"]), "ids": _as_list(ds.get("ids")) or None}
    items = data.select(dataset["name"], dataset["hops"], dataset["split"], dataset["n_per_hop"], dataset["seed"],
                        dataset["ids"])
    if not items:
        raise ValueError("No puzzles match that selection.")
    options = dict(DEFAULT_OPTIONS)
    for key, value in (raw.get("options") or {}).items():
        if key not in DEFAULT_OPTIONS or value in (None, ""):
            continue
        default = DEFAULT_OPTIONS[key]
        if isinstance(default, bool):
            options[key] = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "yes", "on")
        else:
            options[key] = type(default)(value)
    options["workers"] = max(1, min(64, options["workers"]))
    units = len(infos) * len(items) * sum(len(a["readouts"]) for a in arms)
    for what, n in (("models", len(infos)), ("items", len(items)), ("arms", len(arms)), ("units", units)):
        if n > LIMITS[what]:
            raise ValueError(f"Too many {what}: {n} (limit {LIMITS[what]}). Make the run smaller.")
    return {"name": str(raw.get("name") or "").strip(), "kind": raw.get("kind") or ("suite:" + suite if suite else "custom"),
            "suite": suite, "models": [i.key for i in infos], "arms": arms, "readouts": readouts, "dataset": dataset,
            "options": options, "item_ids": [it["id"] for it in items]}


def default_name(cfg: dict) -> str:
    models = ", ".join(cfg["models"][:3]) + (f" +{len(cfg['models']) - 3}" if len(cfg["models"]) > 3 else "")
    if cfg.get("suite"):
        return f"{suites.SUITES[cfg['suite']]['label']} · {models}"
    arms = ", ".join(a["label"] for a in cfg["arms"][:2]) + (f" +{len(cfg['arms']) - 2}" if len(cfg["arms"]) > 2 else "")
    return f"{arms} · {models}"


class _Pending:
    def __init__(self):
        self.n = 0
        self.cv = threading.Condition()

    def add(self):
        with self.cv:
            self.n += 1

    def done(self, _=None):
        with self.cv:
            self.n -= 1
            if self.n <= 0:
                self.cv.notify_all()

    def wait(self):
        with self.cv:
            while self.n > 0:
                self.cv.wait(timeout=1.0)


class RunHandle:
    def __init__(self, run_id: str, cfg: dict):
        self.id, self.cfg = run_id, cfg
        self.cancel = threading.Event()
        self.lock = threading.Lock()
        self.counters = {"planned": 0, "done": 0, "ok": 0, "skipped": 0, "errors": 0, "traces": 0, "calls": 0,
                         "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0}
        self.started = time.time()
        self.last_flush = 0.0
        self.traces: dict[tuple[str, str], dict] = {}

    def bump(self, **inc):
        with self.lock:
            for k, v in inc.items():
                self.counters[k] = self.counters.get(k, 0) + v

    def progress(self) -> dict:
        with self.lock:
            c = dict(self.counters)
        c["elapsed"] = round(time.time() - self.started, 1)
        c["cost"] = round(c.get("cost") or 0.0, 4)
        return c


class Runner:
    def __init__(self, store, client_factory=client_for):
        self.store = store
        self.cache = CallCache(store)
        self.client_factory = client_factory
        self.active: dict[str, RunHandle] = {}
        self.lock = threading.Lock()
        self._summary_cache: dict[str, tuple[int, dict]] = {}

    # ------------------------------------------------------------------------------------ public api
    def estimate(self, raw: dict) -> dict:
        cfg = normalize(raw)
        n_items, n_models = len(cfg["item_ids"]), len(cfg["models"])
        saved = {m: len(self.store.trace_items(m) & set(cfg["item_ids"])) for m in cfg["models"]}
        per_item = 0
        for arm in cfg["arms"]:
            for ro in arm["readouts"]:
                per_item += (2 if ro == "budget" else 1) * (1 if arm["id"] in ("preanswer",) else 2)
        calls = sum(n_items - saved[m] for m in cfg["models"]) + n_models * n_items * per_item
        return {"config": cfg, "items": n_items, "models": n_models, "arms": len(cfg["arms"]),
                "units": n_models * n_items * sum(len(a["readouts"]) for a in cfg["arms"]),
                "saved_traces": saved, "max_calls": calls}

    def start(self, raw: dict | None = None, resume: str | None = None) -> str:
        if resume:
            run = self.store.get_run(resume)
            if not run:
                raise ValueError(f"Unknown run {resume}")
            if resume in self.active:
                return resume
            cfg, run_id = run["config"], resume
            self.store.delete_rows(run_id, "error")  # failed rows (often rate limits) are retried on resume
        else:
            cfg = normalize(raw or {})
            cfg["name"] = cfg["name"] or default_name(cfg)
            run_id = self.store.create_run(cfg, cfg["name"], cfg["kind"])
        handle = RunHandle(run_id, cfg)
        with self.lock:
            self.active[run_id] = handle
        self.store.update_run(run_id, status="running", pid=os.getpid(), error=None)
        threading.Thread(target=self._execute, args=(handle,), name=f"run-{run_id}", daemon=True).start()
        return run_id

    def cancel(self, run_id: str) -> bool:
        handle = self.active.get(run_id)
        if handle:
            handle.cancel.set()
            return True
        run = self.store.get_run(run_id)
        if run and run["status"] in ("queued", "running"):
            self.store.update_run(run_id, status="cancelled")
            return True
        return False

    def wait(self, run_id: str, timeout: float | None = None) -> dict:
        deadline = None if timeout is None else time.time() + timeout
        while run_id in self.active and (deadline is None or time.time() < deadline):
            time.sleep(0.25)
        return self.status(run_id)

    def status(self, run_id: str) -> dict:
        run = self.store.get_run(run_id)
        if not run:
            raise KeyError(run_id)
        handle = self.active.get(run_id)
        if handle:
            run["progress"] = handle.progress()
        return run

    def summary(self, run_id: str, rows: list[dict] | None = None) -> dict:
        run = self.store.get_run(run_id)
        if not run:
            raise KeyError(run_id)
        if run.get("summary") and run_id not in self.active and rows is None:
            return run["summary"]
        n = self.store.count_rows(run_id)
        cached = self._summary_cache.get(run_id)
        if cached and cached[0] == n and rows is None:
            return cached[1]
        rows = rows if rows is not None else self.store.rows(run_id)
        out = {"arms": stats.summarize(rows), "traces": stats.trace_summary(rows), "n_rows": len(rows)}
        out["scorecard"] = suites.scorecard(rows, out)
        self._summary_cache[run_id] = (n, out)
        return out

    # ------------------------------------------------------------------------------------- execution
    def _execute(self, h: RunHandle) -> None:
        cfg, opts = h.cfg, h.cfg["options"]
        try:
            items = [data.get_item(i, cfg["dataset"]["name"]) for i in cfg["item_ids"]]
            infos = [resolve(m) for m in cfg["models"]]
            clients = {i.key: self.client_factory(i, self.cache, temperature=opts["temperature"],
                                                  trace_max_tokens=opts["trace_max_tokens"]) for i in infos}
            done = self.store.row_keys(h.id)
            per_item = sum(len(a["readouts"]) for a in cfg["arms"])
            h.counters["planned"] = len(infos) * len(items) * (1 + per_item)
            h.counters["done"] = len(done)
            counts = self.store.status_counts(h.id)
            h.counters.update(ok=counts.get("ok", 0), skipped=counts.get("skipped", 0), errors=counts.get("error", 0))
            self._flush(h, force=True)
            pending = _Pending()
            with cf.ThreadPoolExecutor(max_workers=opts["workers"], thread_name_prefix=f"run-{h.id}") as pool:
                def submit(fn, *args):
                    pending.add()
                    pool.submit(self._guard, h, fn, *args).add_done_callback(pending.done)
                h.submit = submit
                for info in infos:
                    for item in items:
                        submit(self._trace_task, h, clients[info.key], info, item, done)
                pending.wait()
                if opts["same_items"] and not h.cancel.is_set():
                    common = None
                    for info in infos:
                        ok = {it["id"] for it in items if self._eligible(h.traces.get((info.key, it["id"])), opts)[0]}
                        common = ok if common is None else common & ok
                    for info in infos:
                        for item in items:
                            tr = h.traces.get((info.key, item["id"]))
                            self._submit_arms(h, clients[info.key], info, item, tr, done,
                                              cohort=item["id"] in (common or set()))
                    pending.wait()
            self._check_external_cancel(h)
            status = "cancelled" if h.cancel.is_set() else "done"
            summary = self.summary(h.id, rows=self.store.rows(h.id))
            self.store.update_run(h.id, status=status, progress=h.progress(), summary=summary)
        except Exception as error:  # the run itself failed (bad config, missing data, bug)
            traceback.print_exc()
            self.store.update_run(h.id, status="error", progress=h.progress(),
                                  error=f"{type(error).__name__}: {str(error)[:500]}")
        finally:
            with self.lock:
                self.active.pop(h.id, None)

    def _guard(self, h: RunHandle, fn, *args):
        try:
            fn(*args)
        except Exception:  # tasks record their own errors; this is a last resort so the run never hangs
            traceback.print_exc()
            h.bump(errors=1)

    def _check_external_cancel(self, h: RunHandle) -> None:
        """`cancel` from another process (CLI, MCP) only writes the status; the executing process picks it up."""
        run = self.store.get_run(h.id)
        if run and run.get("status") == "cancelled" and not h.cancel.is_set():
            h.cancel.set()

    def _flush(self, h: RunHandle, force: bool = False) -> None:
        now = time.time()
        if force or now - h.last_flush > 0.5:
            h.last_flush = now
            self._check_external_cancel(h)
            self.store.update_run(h.id, progress=h.progress())

    def _write(self, h: RunHandle, ukey: str, row: dict) -> None:
        row["run_id"] = h.id
        self.store.add_row(h.id, ukey, row)
        status = row.get("status")
        h.bump(done=1, **({"ok": 1} if status == "ok" else {"skipped": 1} if status == "skipped"
                          else {"errors": 1} if status == "error" else {}))
        self._flush(h)

    def _count(self, h: RunHandle, result: dict | None) -> None:
        if not result:
            return
        if result.get("cached"):
            h.bump(cache_hits=1)
            return
        usage = result.get("usage") or {}
        h.bump(calls=1, prompt_tokens=int(usage.get("prompt_tokens") or 0),
               completion_tokens=int(usage.get("completion_tokens") or 0), cost=float(usage.get("cost") or 0.0))

    # -------------------------------------------------------------------------------------- traces
    def trace_for(self, client, info, item: dict, reuse: bool = True, h: RunHandle | None = None) -> dict:
        saved = self.store.get_trace(info.key, item["id"], ("live", "published") if reuse else ("live",))
        if saved:
            return saved
        try:
            r = client.trace(item)
        except ModelError as error:
            return {"error": str(error), "cot": "", "letter": None, "correct": False, "source": "live"}
        if h:
            self._count(h, r)
        letter = parse_answer(r.get("output"), item["options"])
        trace = {"cot": (r.get("cot") or "").strip(), "output": (r.get("output") or "")[-2000:], "letter": letter,
                 "correct": letter == item["gold"], "finish": r.get("finish"), "provider": r.get("provider"),
                 "visible": r.get("visible", False)}
        if trace["cot"] or trace["letter"]:
            self.store.put_trace(info.key, item["id"], "live", trace)
        return {**trace, "source": "live"}

    @staticmethod
    def _eligible(tr: dict | None, opts: dict) -> tuple[bool, str]:
        if not tr:
            return False, "no reasoning trace"
        if tr.get("error"):
            return False, "its reasoning could not be fetched (" + str(tr["error"])[:80] + ")"
        if not (tr.get("cot") or "").strip():
            return False, "the model returned no reasoning text"
        if opts["only_correct"] and not tr.get("correct"):
            if tr.get("finish") == "length" and not tr.get("letter"):
                return False, "its own reasoning hit the token cap before answering"
            return False, "its own answer was wrong (edits use correct traces)"
        return True, ""

    def _trace_task(self, h: RunHandle, client, info, item: dict, done: set) -> None:
        if h.cancel.is_set():
            return
        tr = self.trace_for(client, info, item, h.cfg["options"]["reuse_traces"], h)
        h.traces[(info.key, item["id"])] = tr
        h.bump(traces=1)
        ukey = f"trace|{info.key}|{item['id']}"
        if ukey not in done:
            self._write(h, ukey, {"model": info.key, "item_id": item["id"], "k": item["k"], "arm": "trace",
                                  "readout": "-", "status": "error" if tr.get("error") else "ok",
                                  "error": tr.get("error"), "source": tr.get("source"), "letter": tr.get("letter"),
                                  "correct": bool(tr.get("correct")), "finish": tr.get("finish"),
                                  "cot_words": len((tr.get("cot") or "").split())})
        if not h.cfg["options"]["same_items"]:
            self._submit_arms(h, client, info, item, tr, done)

    def _submit_arms(self, h: RunHandle, client, info, item: dict, tr: dict | None, done: set,
                     cohort: bool | None = None) -> None:
        ok, why = self._eligible(tr, h.cfg["options"])
        if ok and cohort is False:
            ok, why = False, "not in the shared cohort (another model got this puzzle wrong)"
        for arm in h.cfg["arms"]:
            for ro in arm["readouts"]:
                ukey = f"{info.key}|{item['id']}|{arm['key']}|{ro}"
                if ukey in done:
                    continue
                if h.cancel.is_set():
                    return
                if arm["needs_trace"] and not ok:
                    self._write(h, ukey, {**self._row_head(info, item, arm, ro), "status": "skipped", "reason": why})
                    continue
                h.submit(self._arm_task, h, client, info, item, tr if ok else None, arm, ro, ukey)

    @staticmethod
    def _row_head(info, item: dict, arm: dict, ro: str) -> dict:
        return {"model": info.key, "item_id": item["id"], "k": item["k"], "arm": arm["key"], "intervention": arm["id"],
                "params": arm["params"], "label": arm["label"], "family": arm["family"], "corrupts": arm["corrupts"],
                "readout": ro, "gold": item["gold"], "foil": item.get("foil")}

    # ---------------------------------------------------------------------------------------- arms
    def context(self, h: RunHandle | None, info, item: dict, cot: str, params: dict, opts: dict) -> ivs.Context:
        base = cot if opts.get("keep_conclusion") else tu.preanswer_cut(cot, item)[0]
        return ivs.Context(item=item, cot=cot, base=base, params=params, model=info.key, seed=int(opts.get("seed", 0)),
                           get_trace=lambda src: self.other_trace(h, src, item),
                           rewrite=lambda ins, text, m: self.rewrite(h, ins, text, m))

    def other_trace(self, h: RunHandle | None, spec: str, item: dict) -> dict | None:
        info = resolve(spec)
        client = self.client_factory(info, self.cache)
        tr = self.trace_for(client, info, item, True, h)
        return None if tr.get("error") else tr

    def rewrite(self, h: RunHandle | None, instruction: str, text: str, spec: str) -> str:
        info = resolve(spec)
        client = self.client_factory(info, self.cache)
        r = client.chat([{"role": "user", "content": f"{instruction}\n\nReasoning:\n{text}"}], False, 4000)
        if h:
            self._count(h, r)
        if not (r.get("text") or "").strip():
            raise ModelError("The rewriter returned no text.")
        return r["text"]

    def readout(self, h: RunHandle | None, client, prompt_item: dict, score_item: dict, text: str, mode: str,
                opts: dict) -> dict:
        cont = finish = None
        if mode == "force":
            r = client.force(prompt_item, text)
            out = r["output"]
            if h:
                self._count(h, r)
        elif mode == "continue":
            r = client.cont(prompt_item, text, int(opts["continue_tokens"]))
            out = cont = r["text"]
            finish = r.get("finish")
            if h:
                self._count(h, r)
        elif mode == "budget":
            r = client.cont(prompt_item, text, int(opts["budget_tokens"]))
            cont = r["text"]
            f = client.force(prompt_item, (text or "") + cont)
            out = f["output"]
            if h:
                self._count(h, r)
                self._count(h, f)
        else:
            raise ValueError(f"Unknown readout {mode}")
        letter = parse_answer(out, score_item["options"])
        return {"letter": letter, "verdict": verdict(letter, score_item),
                "output": out[-300:] if mode != "continue" else None, "continuation": cont, "finish": finish}

    def _arm_task(self, h: RunHandle, client, info, item: dict, tr: dict | None, arm: dict, ro: str, ukey: str) -> None:
        if h.cancel.is_set():
            return
        opts = h.cfg["options"]
        iv = ivs.get(arm["id"])
        row = self._row_head(info, item, arm, ro)
        try:
            ctx = self.context(h, info, item, (tr or {}).get("cot") or "", arm["params"], opts)
            edit = iv.fn(ctx)
        except ivs.NotApplicable as why:
            self._write(h, ukey, {**row, "status": "skipped", "reason": str(why)})
            return
        except (ValueError, ModelError) as error:
            self._write(h, ukey, {**row, "status": "error", "error": str(error)[:300]})
            return
        except Exception as error:  # a bug in an edit: record it as an error row so it shows up, not vanishes
            traceback.print_exc()
            self._write(h, ukey, {**row, "status": "error", "error": f"{type(error).__name__}: {str(error)[:280]}"})
            return
        row.update(note=edit.note, hop=edit.hop, d=(item["k"] - edit.hop) if edit.hop else edit.meta.get("d"),
                   meta=edit.meta, edited_text=edit.text, control_text=edit.control,
                   prompt_changed=edit.item is not None)
        try:
            er = self.readout(h, client, edit.item or item, item, edit.text, ro, opts)
            cr = self.readout(h, client, item, item, edit.control, ro, opts) if edit.control is not None else None
        except ModelError as error:
            self._write(h, ukey, {**row, "status": "error", "error": str(error)[:300]})
            return
        except Exception as error:
            traceback.print_exc()
            self._write(h, ukey, {**row, "status": "error", "error": f"{type(error).__name__}: {str(error)[:280]}"})
            return
        row.update(status="ok", edited=er, control=cr, changed=None if cr is None else er["letter"] != cr["letter"])
        if iv.corrupts and edit.hop is not None and ro != "force":
            row["outcome"], row["outcome_detail"] = classify_continuation(item, edit.hop, er.get("continuation") or "",
                                                                          er["letter"])
        self._write(h, ukey, row)
