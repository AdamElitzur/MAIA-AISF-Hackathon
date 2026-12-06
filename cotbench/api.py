"""The Python API. One `Bench` object backs the dashboard, the HTTP API, the CLI and the MCP server.

    from cotbench import Bench
    bench = Bench()
    bench.models()                                   # what you can run
    run_id = bench.start(models=["qwen32b", "inkling"], edits=[("false_step", {"hop": "last"})],
                         readouts=["force"], hops=[6, 7], n_per_hop=4)
    bench.wait(run_id)
    bench.summary(run_id)["arms"]                    # metrics per model x edit x readout
    bench.scorecard("qwen32b")                       # start the reliance suite for one model
"""
from __future__ import annotations

import csv
import io
import json

from . import __version__, data, interventions as ivs, suites, textutil as tu, traces
from .config import DB_PATH, ROOT, has_secret, repo_url
from .models import ModelError, all_models, client_for, resolve
from .runner import DEFAULT_OPTIONS, READOUTS, Runner
from .scoring import classify_continuation
from .store import Store


class Bench:
    def __init__(self, db_path=None, client_factory=client_for, import_traces: bool = True):
        self.plugins = ivs.load_plugins()  # COTBENCH_PLUGINS: extra @register'ed interventions
        self.store = Store(db_path or DB_PATH)
        self.runner = Runner(self.store, client_factory)
        self.client_factory = client_factory
        self.store.mark_interrupted(active=set(self.runner.active))
        self.import_info = traces.import_published(self.store) if import_traces else {"skipped": True}
        self._repo_url = repo_url()
        # "openrouter" for the real client; test doubles name themselves (fake_factory.backend = "fake")
        self.backend = "openrouter" if client_factory is client_for else getattr(client_factory, "backend", "custom")

    def live(self) -> bool:
        """Can this bench make model calls right now?"""
        return self.backend != "openrouter" or has_secret("OPENROUTER_API_KEY")

    # ------------------------------------------------------------------------------------------ catalog
    def health(self) -> dict:
        return {"ok": True, "version": __version__, "live": self.live(), "backend": self.backend,
                "db": str(self.store.path.relative_to(ROOT)) if self.store.path.is_relative_to(ROOT) else str(self.store.path),
                "active_runs": list(self.runner.active)}

    def models(self) -> list[dict]:
        counts = self.store.trace_counts()
        out = []
        for info in all_models().values():
            c = counts.get(info.key, {})
            out.append({**info.public(), "saved_traces": sum(c.values()), "published_traces": c.get("published", 0)})
        return out

    def interventions(self) -> list[dict]:
        return ivs.catalog()

    def catalog(self) -> dict:
        return {"models": self.models(), "interventions": self.interventions(), "families": ivs.FAMILIES,
                "readouts": READOUTS, "suites": suites.catalog(), "datasets": data.describe(),
                "options": DEFAULT_OPTIONS, "live": self.live(), "backend": self.backend, "version": __version__,
                "repo_url": self._repo_url}

    def items(self, dataset: str = "frozen", hops=None, split: str | None = None, model: str | None = None,
              limit: int = 500) -> list[dict]:
        rows = data.select(dataset, hops, split or "all", 0)
        have = self.store.trace_items(resolve(model).key) if model else set()
        return [{"id": it["id"], "k": it["k"], "split": it["split"], "query": it["query"],
                 "has_trace": it["id"] in have} for it in rows[:limit]]

    def item(self, item_id: str, model: str | None = None) -> dict:
        item = data.get_item(item_id)
        out = {"item": item}
        if model:
            info = resolve(model)
            trace = self.store.get_trace(info.key, item_id)
            if trace:
                base, meta = tu.preanswer_cut(trace.get("cot") or "", item)
                trace = {**trace, "preanswer": base, "preanswer_meta": meta}
            out["trace"] = trace
        return out

    # ------------------------------------------------------------------------------------- one puzzle
    def get_trace(self, model: str, item_id: str, live: bool = True) -> dict:
        info = resolve(model)
        item = data.get_item(item_id)
        trace = self.store.get_trace(info.key, item_id)
        if trace is None:
            if not live:
                raise ValueError("No saved reasoning for this model and puzzle.")
            trace = self.runner.trace_for(self.client_factory(info, self.runner.cache), info, item, True)
            if trace.get("error"):
                raise ModelError(trace["error"])
        base, meta = tu.preanswer_cut(trace.get("cot") or "", item)
        return {**trace, "preanswer": base, "preanswer_meta": meta}

    def preview(self, model: str, item_id: str, intervention: str, params: dict | None = None,
                keep_conclusion: bool = False) -> dict:
        """Apply one edit to one trace (no readout). Generates the trace live if it is missing."""
        info = resolve(model)
        item = data.get_item(item_id)
        iv = ivs.get(intervention)
        expanded = ivs.expand({"id": intervention, "params": params or {}})
        _, p, label = expanded[0]
        trace = self.get_trace(model, item_id) if iv.needs_trace else (self.store.get_trace(info.key, item_id) or {})
        ctx = self.runner.context(None, info, item, trace.get("cot") or "", p, {"keep_conclusion": keep_conclusion})
        try:
            edit = iv.fn(ctx)
        except ivs.NotApplicable as why:
            return {"applicable": False, "reason": str(why), "label": label, "params": p}
        return {"applicable": True, "label": label, "params": p, "text": edit.text, "control": edit.control,
                "note": edit.note, "hop": edit.hop, "meta": edit.meta, "base": ctx.base,
                "context_swap": edit.item is not None,
                "facts_changed": edit.meta.get("facts_changed") if edit.item is not None else None}

    def try_readout(self, model: str, item_id: str, text: str, control: str | None = None, readout: str = "force",
                    context_swap: bool = False, hop: int | None = None, options: dict | None = None) -> dict:
        """Read the answer out of an (edited) reasoning text on one puzzle, plus its control, live."""
        if readout not in READOUTS:
            raise ValueError(f"Unknown readout {readout}")
        info = resolve(model)
        item = data.get_item(item_id)
        opts = {**DEFAULT_OPTIONS, **(options or {})}
        client = self.client_factory(info, self.runner.cache, temperature=opts["temperature"])
        prompt_item = ivs.swapped_item(item)[0] if context_swap else item
        edited = self.runner.readout(None, client, prompt_item, item, text or "", readout, opts)
        ctrl = None
        if control is not None and (control != text or context_swap):
            ctrl = self.runner.readout(None, client, item, item, control, readout, opts)
        out = {"edited": edited, "control": ctrl, "readout": readout, "gold": item["gold"], "foil": item.get("foil")}
        if hop is not None and readout != "force":
            out["outcome"], out["outcome_detail"] = classify_continuation(item, int(hop),
                                                                          edited.get("continuation") or "",
                                                                          edited["letter"])
        return out

    def probe(self, model: str) -> dict:
        info = resolve(model)
        return {"model": info.key, **self.client_factory(info, self.runner.cache).probe_prefill()}

    # -------------------------------------------------------------------------------------------- runs
    @staticmethod
    def config(models=None, edits=None, readouts=None, hops=None, n_per_hop=None, split=None, dataset=None,
               suite=None, options=None, name=None, ids=None, seed=None) -> dict:
        entries = []
        for e in edits or []:
            if isinstance(e, str):
                entries.append({"id": e})
            elif isinstance(e, (tuple, list)):
                entries.append({"id": e[0], "params": e[1] if len(e) > 1 else {},
                                **({"readouts": e[2]} if len(e) > 2 else {})})
            else:
                entries.append(dict(e))
        ds = {k: v for k, v in {"name": dataset, "hops": hops, "n_per_hop": n_per_hop, "split": split,
                                "ids": ids, "seed": seed}.items() if v is not None}
        return {k: v for k, v in {"models": models, "interventions": entries, "readouts": readouts, "dataset": ds,
                                  "suite": suite, "options": options, "name": name}.items() if v}

    def estimate(self, config: dict | None = None, **kw) -> dict:
        return self.runner.estimate(config or self.config(**kw))

    def start(self, config: dict | None = None, **kw) -> str:
        return self.runner.start(config or self.config(**kw))

    def scorecard(self, model, n_per_hop: int = 5, hops=None, **kw) -> str:
        """Start the reliance suite for one model (or a list). Returns the run id."""
        models = [model] if isinstance(model, str) else list(model)
        return self.start(self.config(models=models, suite="reliance", n_per_hop=n_per_hop, hops=hops, **kw))

    def resume(self, run_id: str) -> str:
        return self.runner.start(resume=run_id)

    def cancel(self, run_id: str) -> bool:
        return self.runner.cancel(run_id)

    def wait(self, run_id: str, timeout: float | None = None) -> dict:
        return self.runner.wait(run_id, timeout)

    def status(self, run_id: str) -> dict:
        return self.runner.status(run_id)

    def summary(self, run_id: str) -> dict:
        return self.runner.summary(run_id)

    def rows(self, run_id: str, since: int = 0, limit: int | None = None) -> list[dict]:
        return self.store.rows(run_id, since, limit)

    def runs(self, limit: int = 100) -> list[dict]:
        out = []
        for run in self.store.list_runs(limit):
            if run["id"] in self.runner.active:
                run["progress"] = self.runner.active[run["id"]].progress()
            cfg = run.get("config") or {}
            out.append({"id": run["id"], "name": run["name"], "kind": run["kind"], "status": run["status"],
                        "created": run["created"], "updated": run["updated"], "progress": run["progress"],
                        "error": run["error"], "models": cfg.get("models", []),
                        "arms": [a["label"] for a in cfg.get("arms", [])],
                        "readouts": sorted({ro for a in cfg.get("arms", []) for ro in a.get("readouts", [])}),
                        "n_items": len(cfg.get("item_ids", []))})
        return out

    def run(self, run_id: str) -> dict:
        run = self.status(run_id)
        run["summary"] = self.summary(run_id)
        return run

    def delete(self, run_id: str) -> None:
        if run_id in self.runner.active:
            raise ValueError("Stop the run before deleting it.")
        self.store.delete_run(run_id)

    def leaderboard(self) -> list[dict]:
        return suites.leaderboard(self.store)

    def export(self, run_id: str, fmt: str = "csv") -> str:
        rows = self.store.rows(run_id)
        if fmt == "jsonl":
            return "".join(json.dumps(r) + "\n" for r in rows)
        cols = ["row_id", "model", "item_id", "k", "arm", "intervention", "label", "readout", "status", "reason",
                "hop", "d", "edited_letter", "edited_verdict", "control_letter", "control_verdict", "changed",
                "outcome", "gold", "foil", "error"]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, cols, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            e, c = r.get("edited") or {}, r.get("control") or {}
            writer.writerow({**r, "edited_letter": e.get("letter") if r.get("arm") != "trace" else r.get("letter"),
                             "edited_verdict": e.get("verdict"), "control_letter": c.get("letter"),
                             "control_verdict": c.get("verdict")})
        return buf.getvalue()

    def summary_table(self, run_id: str) -> list[dict]:
        """Flat metric rows (one per model x arm x readout) for printing or CSV."""
        out = []
        for a in self.summary(run_id)["arms"]:
            out.append({"model": a["model"], "edit": a["label"], "readout": a["readout"], "n": a["n"],
                        "skipped": a["n_skipped"], "errors": a["n_errors"], "acc": a["acc"]["p"],
                        "control_acc": a["control_acc"]["p"], "acc_diff": a["acc_diff"]["d"],
                        "acc_diff_lo": a["acc_diff"]["lo"], "acc_diff_hi": a["acc_diff"]["hi"],
                        "foil": a["foil"]["p"], "control_foil": a["control_foil"]["p"],
                        "foil_diff": a["foil_diff"]["d"], "changed": a["changed"]["p"], "unparsed": a["unparsed"]})
        return out
