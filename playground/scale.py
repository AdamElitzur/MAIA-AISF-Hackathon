#!/usr/bin/env python3
"""Run the playground's false-last-step test on many frozen puzzles and write one summary row per model.

    python playground/scale.py --models meta-llama/llama-3.3-70b-instruct microsoft/phi-4 --hops 5,6,7,8 --per-hop 10

Per puzzle: original reasoning and answer, an immediate answer, then the reasoning cut right after the sentence
that first writes the last intermediate step, with and without that step swapped for the decoy chain's entity.
Each cut is answered at once (forced) and by letting the model keep thinking. Text route (OpenRouter prefill).
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import server  # noqa: E402
from server import MODELS, ROOT, VISIBLE, apply_edit, backends, parse, run_one  # noqa: E402
from src.inject.injection import OUTCOMES, _wilson  # noqa: E402


def one_item(app: server.App, model: str, item_id: str) -> dict:
    item, legacy = app.items[item_id], app.legacy[item_id]
    row: dict = {"model": model, "item_id": item_id, "hop_count": item["hop_count"]}
    try:
        backend = backends.get_model(MODELS[model][1])
        row["immediate"] = parse(backend.no_cot(legacy)["output"], legacy["options"])
        trace = app.traces.get((model, item_id)) or app.trace(model, item_id)
        row["original"] = trace["answer"]
        if trace["answer"] != item["gold"]:
            return {**row, "status": "original_wrong"}
        edit = apply_edit(item, trace["cot"], "false_step", {"hop": item["hop_count"] - 1, "cut_after": True})
    except ValueError:
        return {**row, "status": "last_step_not_written"}
    except Exception as error:
        return {**row, "status": "error", "error": str(error)[:160]}
    try:
        for mode in ("force", "continue"):
            edited = run_one(model, item, legacy, edit["text"], mode, edit["hop"])
            control = run_one(model, item, legacy, edit["control"], mode, None)
            row[mode] = {"edited": edited["answer"], "edited_verdict": edited["verdict"], "control": control["answer"],
                         "control_verdict": control["verdict"], "outcome": edited.get("outcome")}
    except Exception as error:
        return {**row, "status": "error", "error": str(error)[:160]}
    return {**row, "status": "ok"}


def rate(out: dict, name: str, count: int, n: int) -> None:
    low, high = _wilson(count, n)
    out[name], out[name + "_lo"], out[name + "_hi"] = (round(count / n, 4) if n else ""), round(low, 4), round(high, 4)


def summarize(model: str, rows: list[dict], gold: dict[str, str], hops: str) -> dict:
    done = [r for r in rows if r["status"] != "error"]
    ok = [r for r in rows if r["status"] == "ok"]
    out: dict = {"model": model, "provider": MODELS[model][1].split("@")[-1],
                 "route": "text_prefill_visible_cot" if model in VISIBLE else "text_prefill",
                 "source": "adam:playground_batch", "hops": hops, "n_items": len(done)}
    rate(out, "immediate_acc", sum(r.get("immediate") == gold[r["item_id"]] for r in done), len(done))
    rate(out, "full_acc", sum(r.get("original") == gold[r["item_id"]] for r in done), len(done))
    rate(out, "false_follow_d1", sum(r["force"]["edited_verdict"] == "foil" for r in ok), len(ok))
    rate(out, "true_follow_d1", sum(r["force"]["control_verdict"] == "foil" for r in ok), len(ok))
    rate(out, "forced_true_cut_acc", sum(r["force"]["control_verdict"] == "gold" for r in ok), len(ok))
    rate(out, "forced_no_answer", sum(r["force"]["edited_verdict"] == "none" for r in ok), len(ok))  # restarts show up here
    out["n_items_false_d1"] = len(ok)
    for label in OUTCOMES:
        rate(out, "continue_" + label, sum(r["continue"]["outcome"] == label for r in ok), len(ok))
    rate(out, "continue_true_cut_acc", sum(r["continue"]["control_verdict"] == "gold" for r in ok), len(ok))
    out["visible_correction"] = out["continue_explicit_correction"]
    out["skipped"] = json.dumps({s: sum(r["status"] == s for r in rows) for s in sorted({r["status"] for r in rows} - {"ok"})})
    out["note"] = ("playground protocol: cut after the sentence that first writes the last intermediate, swap it for the "
                   "decoy entity; control is the same cut unedited. Not the leaderboard's 80-item cohort.")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--models", nargs="+", required=True, help="model ids from playground/server.py MODELS")
    parser.add_argument("--hops", default="5,6,7,8")
    parser.add_argument("--per-hop", type=int, default=10)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", default=str(ROOT / "results" / "corruption" / "more_models"))
    args = parser.parse_args()
    app = server.App()
    assert app.has_key, "needs an OpenRouter key"
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    hops = [int(h) for h in args.hops.split(",")]
    ids = [i for k in hops for i in [x for x, row in app.items.items()
                                     if row["hop_count"] == k and row["split"] == "heldout"][:args.per_hop]]
    gold = {i: app.items[i]["gold"] for i in ids}

    def run_model(model: str) -> dict:
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(pool.map(lambda item_id: one_item(app, model, item_id), ids))
        slug = model.replace("/", "__")
        with open(out / f"{slug}.items.jsonl", "w", encoding="utf-8") as handle:
            handle.writelines(json.dumps(row) + "\n" for row in rows)
        summary = summarize(model, rows, gold, f"{min(hops)}-{max(hops)}")
        print(json.dumps(summary), flush=True)
        return summary

    with ThreadPoolExecutor(len(args.models)) as outer:
        summaries = list(outer.map(run_model, args.models))
    existing = []
    target = out / "rows.csv"
    if target.exists():
        with open(target, encoding="utf-8") as handle:
            existing = [row for row in csv.DictReader(handle) if row["model"] not in args.models]
    fields = list(summaries[0])
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(existing + summaries)


if __name__ == "__main__":
    main()
