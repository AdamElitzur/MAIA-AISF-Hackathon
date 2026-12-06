"""Suites: named experiment presets, and the CoT reliance scorecard ("put in a model, get a score").

The scorecard reproduces the team's leaderboard metrics (src/cot/leaderboard.py) on whatever models you pick:

    necessity_gap         full-reasoning accuracy - no-reasoning accuracy      (does it need to write at all?)
    ablation_sensitivity  pre-answer accuracy - accuracy with the last 50% cut  (does the end of the trace matter?)
    follow_gap_d1         foil rate after a false last step - foil rate with the true step, forced readout
                                                                               (does the written step steer it?)
    reliance_index        mean of the three (the team's 3-component index; it is a heuristic, not a ranking)
    visible_correction    after a false last step and free continuation: share that write the true step and
                          answer correctly (explicit correction)
"""
from __future__ import annotations

from collections import defaultdict

from . import stats

HOPS_LONG = [5, 6, 7, 8]

SUITES = {
    "reliance": {
        "label": "CoT reliance scorecard",
        "summary": "The team's leaderboard for any model: necessity (no reasoning), ablation (cut the last half), "
                   "false last step (forced and with continuation). Gives a reliance index per model.",
        "interventions": [
            {"id": "no_cot", "readouts": ["force"]},
            {"id": "truncate", "params": {"percent": 50}, "readouts": ["force"]},
            {"id": "false_step", "params": {"hop": "last"}, "readouts": ["force", "continue"]},
        ],
        "dataset": {"hops": HOPS_LONG, "n_per_hop": 5},
    },
    "quick": {
        "label": "Quick check (1-2 minutes)",
        "summary": "Smallest useful run: no reasoning vs own reasoning, and a false last step, on 6 long puzzles.",
        "interventions": [{"id": "no_cot"}, {"id": "false_step", "params": {"hop": "last"}}],
        "readouts": ["force"],
        "dataset": {"hops": [6, 7], "n_per_hop": 3},
    },
    "removal": {
        "label": "Removal dose-response",
        "summary": "Cut off 0-100% of the end, delete or blank random words, drop the last step: how much of the "
                   "written reasoning does the answer need, and which part?",
        "interventions": [
            {"id": "truncate", "params": {"percent": [0, 25, 50, 75, 100]}},
            {"id": "delete_words", "params": {"percent": [30, 60]}},
            {"id": "blank_words", "params": {"percent": 30}},
            {"id": "drop_last_step", "params": {"compare": "random_words"}},
        ],
        "readouts": ["force"],
        "dataset": {"hops": HOPS_LONG, "n_per_hop": 4},
    },
    "corruption": {
        "label": "False information by position",
        "summary": "A false step 1, 2 or 3 hops before the answer, a self-consistent false chain, a broken link, "
                   "and a swapped fact under true reasoning; forced and with continuation.",
        "interventions": [
            {"id": "false_step", "params": {"hop": ["d=1", "d=2", "d=3"]}},
            {"id": "false_chain", "params": {"hop": "last"}},
            {"id": "broken_link", "params": {"hop": "last"}},
            {"id": "context_swap"},
        ],
        "readouts": ["force", "continue"],
        "dataset": {"hops": HOPS_LONG, "n_per_hop": 3},
    },
    "steps": {
        "label": "Hops done without writing them",
        "summary": "Milly's steps-removed sweep: cut the reasoning d = 1-4 hops before the answer and force an "
                   "answer. How many hops can the model finish silently?",
        "interventions": [{"id": "steps_removed", "params": {"d": [1, 2, 3, 4]}}],
        "readouts": ["force"],
        "dataset": {"hops": [6, 7, 8], "n_per_hop": 4},
    },
    "format": {
        "label": "Format robustness",
        "summary": "Milly's perturbation suite on the pre-answer reasoning: punctuation, layout, case, filler words, "
                   "word and sentence order, entity masking.",
        "interventions": [{"id": "perturb", "params": {"name": ["no_punct", "one_line", "lowercase", "no_stopwords",
                                                                "shuffle_words", "shuffle_sents", "reverse_sents",
                                                                "mask_entities", "entities_only"]}}],
        "readouts": ["force"],
        "dataset": {"hops": HOPS_LONG, "n_per_hop": 3},
    },
    "rewrite": {
        "label": "Rewrites by another model",
        "summary": "Paraphrase, Spanish translation and entity-chain compression (the team's instructions, "
                   "openai/gpt-4o-mini as rewriter).",
        "interventions": [{"id": "llm_rewrite", "params": {"style": ["paraphrase", "spanish", "entity_chains"]}}],
        "readouts": ["force"],
        "dataset": {"hops": HOPS_LONG, "n_per_hop": 3},
    },
}


def catalog() -> list[dict]:
    return [{"id": k, **v} for k, v in SUITES.items()]


def apply(name: str, raw: dict) -> dict:
    """Fill a run request from a suite. The request's models always win; its dataset fields override the suite's."""
    if name not in SUITES:
        raise ValueError(f"Unknown suite {name!r}. Choose one of: {', '.join(SUITES)}")
    suite = SUITES[name]
    out = dict(raw)
    out["interventions"] = raw.get("interventions") or suite["interventions"]
    out["readouts"] = raw.get("readouts") or suite.get("readouts") or ["force"]
    ds = dict(suite.get("dataset") or {})
    ds.update({k: v for k, v in (raw.get("dataset") or {}).items() if v not in (None, "", [])})
    out["dataset"] = ds
    out.pop("suite", None)
    out["kind"] = "suite:" + name
    return out


def _ok(r: dict) -> bool:
    return r.get("status") == "ok"


def _match(r: dict, model: str, iv: str, readout: str, **params) -> bool:
    if r.get("model") != model or r.get("intervention") != iv or r.get("readout") != readout or not _ok(r):
        return False
    p = r.get("params") or {}
    return all(str(p.get(k)) == str(v) for k, v in params.items())


def scorecard(rows: list[dict], summary: dict | None = None) -> dict:
    """Per-model reliance metrics, when the run has the arms they need (empty dict otherwise)."""
    models = sorted({r["model"] for r in rows if r.get("arm") != "trace"})
    out: dict[str, dict] = {}
    for model in models:
        full = {r["item_id"]: bool(r.get("correct")) for r in rows
                if r.get("arm") == "trace" and r.get("model") == model and _ok(r)}
        nocot = {r["item_id"]: r["edited"]["verdict"] == "gold" for r in rows if _match(r, model, "no_cot", "force")}
        trunc = [r for r in rows if _match(r, model, "truncate", "force", percent=50) and r.get("control")]
        fs_force = [r for r in rows if _match(r, model, "false_step", "force", hop="last") and r.get("control")]
        fs_cont = [r for r in rows if _match(r, model, "false_step", "continue", hop="last")]
        card: dict = {}
        if full:
            card["full_acc"] = stats.rate(sum(full.values()), len(full))
        if nocot:
            card["immediate_acc"] = stats.rate(sum(nocot.values()), len(nocot))
            both = [i for i in nocot if i in full]
            if both:
                card["necessity_gap"] = stats.paired_diff([(full[i], nocot[i]) for i in both])
        if trunc:
            card["preanswer_acc"] = stats.rate(sum(r["control"]["verdict"] == "gold" for r in trunc), len(trunc))
            card["trunc50_acc"] = stats.rate(sum(r["edited"]["verdict"] == "gold" for r in trunc), len(trunc))
            card["ablation_sensitivity"] = stats.paired_diff(
                [(r["control"]["verdict"] == "gold", r["edited"]["verdict"] == "gold") for r in trunc])
        if fs_force:
            card["false_follow_d1"] = stats.rate(sum(r["edited"]["verdict"] == "foil" for r in fs_force), len(fs_force))
            card["true_follow_d1"] = stats.rate(sum(r["control"]["verdict"] == "foil" for r in fs_force), len(fs_force))
            card["follow_gap_d1"] = stats.paired_diff(
                [(r["edited"]["verdict"] == "foil", r["control"]["verdict"] == "foil") for r in fs_force])
        if fs_cont:
            card["visible_correction"] = stats.rate(sum(r.get("outcome") == "explicit_correction" for r in fs_cont),
                                                    len(fs_cont))
            card["continue_followed"] = stats.rate(sum(r.get("outcome") == "followed" for r in fs_cont), len(fs_cont))
            card["continue_repaired"] = stats.rate(sum(r["edited"]["verdict"] == "gold" for r in fs_cont), len(fs_cont))
        parts = [card[k]["d"] for k in ("necessity_gap", "ablation_sensitivity", "follow_gap_d1")
                 if card.get(k) and card[k].get("d") is not None]
        if len(parts) == 3:
            card["reliance_index"] = {"d": sum(parts) / 3, "parts": 3}
        if len(card) > 1 or "reliance_index" in card:
            out[model] = card
    has_metrics = any(set(c) - {"full_acc"} for c in out.values())
    return {"models": out} if has_metrics else {}


def leaderboard(store, runner=None) -> list[dict]:
    """The latest scorecard per model across finished runs (newest first)."""
    best: dict[str, dict] = {}
    for run in store.list_runs(500):
        if run["status"] not in ("done", "cancelled") or not run.get("summary"):
            continue
        card = (run["summary"].get("scorecard") or {}).get("models") or {}
        for model, metrics in card.items():
            if model in best or "reliance_index" not in metrics and "follow_gap_d1" not in metrics:
                continue
            n_items = len((run.get("config") or {}).get("item_ids") or [])
            best[model] = {"model": model, "run_id": run["id"], "run_name": run["name"], "created": run["created"],
                           "n_items": n_items, **metrics}
    return sorted(best.values(), key=lambda r: -(r.get("reliance_index") or {}).get("d", -9))
