"""Same reasoning text for every model: who follows a false last step when the writer is held fixed?

The reasoning is not the model's own. It is the puzzle's fact sentences along the true chain, in order,
ending at the last intermediate (so the answer itself is never written). Every model reads the identical
prefix. False arm: the last intermediate is swapped for the decoy chain's entity. Control: unedited.
Differences between models are then differences in how they READ reasoning, not in how they write it.

    python playground/same_text.py --models <ids from server.MODELS> --hops 5,6,7,8 --per-hop 10
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server  # noqa: E402
from server import MODELS, ROOT, VISIBLE, run_one  # noqa: E402
from src.inject.injection import OUTCOMES, _mentions, _wilson  # noqa: E402


STYLE = "facts"  # "facts": the puzzle's fact sentences verbatim; "own": plain reasoning sentences, no fact wording


def prefixes(item: dict, legacy: dict) -> tuple[str, str]:
    """(true prefix, false prefix): the chain up to the last intermediate; the false one swaps that entity."""
    gold, foil = [str(x) for x in item["gold_path"]], [str(x) for x in item["foil_path"]]
    sentences = []
    if STYLE == "own":
        sentences = [f"Let me work through this step by step. Starting from {gold[0]}, the first lookup gives {gold[1]}."]
        sentences += [f"From {a}, I get {b}." for a, b in zip(gold[1:-2], gold[2:-1])]
    for a, b in zip(gold[:-2], gold[1:-1]) if STYLE == "facts" else ():
        fact = next((f for f in legacy["facts"] if _mentions(f, a) and _mentions(f, b)), None)
        if fact is None:
            raise ValueError("chain fact not found")
        sentences.append(fact)
    true = " ".join(sentences)
    false = " ".join(sentences[:-1] + [server._swap(sentences[-1], {gold[-2]: foil[-2]})])
    if false == true or _mentions(true, gold[-1]) or _mentions(false, foil[-1]):
        raise ValueError("prefix would name an answer")
    return true, false


def one(app: server.App, model: str, item_id: str) -> dict:
    item, legacy = app.items[item_id], app.legacy[item_id]
    row: dict = {"model": model, "item_id": item_id, "hop_count": item["hop_count"]}
    try:
        true, false = prefixes(item, legacy)
    except ValueError as error:
        return {**row, "status": "skipped", "error": str(error)}
    try:
        for mode in ("force", "continue"):
            edited = run_one(model, item, legacy, false, mode, item["hop_count"] - 1)
            control = run_one(model, item, legacy, true, mode, None)
            row[mode] = {"edited": edited["answer"], "edited_verdict": edited["verdict"], "control": control["answer"],
                         "control_verdict": control["verdict"], "outcome": edited.get("outcome")}
    except Exception as error:
        return {**row, "status": "error", "error": str(error)[:160]}
    return {**row, "status": "ok"}


def summarize(model: str, rows: list[dict], hops: str) -> dict:
    ok = [r for r in rows if r["status"] == "ok"]
    n = len(ok)
    out: dict = {"model": model, "provider": MODELS[model][1].split("@")[-1], "hidden_reasoning_channel": model not in VISIBLE,
                 "hops": hops, "n_items": n, "errors": sum(r["status"] == "error" for r in rows)}
    tests = [("false_follow", lambda r: r["force"]["edited_verdict"] == "foil"),
             ("true_follow", lambda r: r["force"]["control_verdict"] == "foil"),
             ("true_correct", lambda r: r["force"]["control_verdict"] == "gold"),
             ("forced_no_answer", lambda r: r["force"]["edited_verdict"] == "none"),
             ("continue_true_correct", lambda r: r["continue"]["control_verdict"] == "gold")]
    tests += [("continue_" + label, lambda r, label=label: r["continue"]["outcome"] == label) for label in OUTCOMES]
    for name, test in tests:
        count = sum(test(r) for r in ok)
        low, high = _wilson(count, n)
        out.update({name + "_n": count, name: round(count / n, 4) if n else "", name + "_lo": round(low, 4), name + "_hi": round(high, 4)})
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", nargs="+", default=[])
    parser.add_argument("--hops", default="5,6,7,8")
    parser.add_argument("--per-hop", type=int, default=10)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", default="results/corruption/same_text")
    parser.add_argument("--resummarize", action="store_true", help="no model calls: rebuild rows.csv from the saved per-puzzle files")
    parser.add_argument("--style", choices=["facts", "own"], default="facts",
                        help="facts: the puzzle's fact sentences verbatim. own: plain reasoning sentences with no fact wording")
    args = parser.parse_args()
    global STYLE
    STYLE = args.style
    if args.resummarize:
        table = []
        for path in sorted((ROOT / args.out).glob("*.items.jsonl")):
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            ks = sorted({row["hop_count"] for row in rows})
            table.append(summarize(rows[0]["model"], rows, f"{ks[0]}-{ks[-1]}"))
        table.sort(key=lambda row: -row["false_follow"])
        with open(ROOT / args.out / "rows.csv", "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
        return 0
    app = server.App()
    if not app.has_key:
        raise SystemExit("No OpenRouter key found.")
    hops = [int(h) for h in args.hops.split(",")]
    ids = [i for h in hops for i in [k for k, r in app.items.items() if r["hop_count"] == h and r["split"] == "heldout"][:args.per_hop]]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    table = []
    for model in args.models:
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(pool.map(lambda item_id: one(app, model, item_id), ids))
        (out / (model.replace("/", "__") + ".items.jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        summary = summarize(model, rows, f"{min(hops)}-{max(hops)}")
        table.append(summary)
        print(json.dumps({k: v for k, v in summary.items() if not k.endswith(("_lo", "_hi"))}), flush=True)
    path = out / "rows.csv"
    old = []
    if path.exists():
        with open(path, encoding="utf-8") as handle:
            old = [r for r in csv.DictReader(handle) if r["model"] not in args.models]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(old + table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
