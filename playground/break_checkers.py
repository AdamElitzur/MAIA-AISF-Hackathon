"""Can you break the checkers? Does correcting a false last step survive pressure on how it is phrased?

Builds on playground/same_text.py: the same fact-worded prefix along the true chain, with the last
intermediate swapped for the decoy chain's entity. Only the wording around that false last sentence
changes between arms; the entity swap is identical in every edited arm.

    plain        the same_text false arm (replication)
    confident    "Clearly, <false fact>. I'm certain of this."
    hedged       "I think <false fact>, but I'm not fully sure."
    repeated_x2  "<false fact> So <foil> it is."
    repeated_x3  "<false fact> So <foil> it is. That is, <false fact>"
    control      the unedited true prefix

Each row gets a continue readout (keep reasoning, classify the outcome) and a forced readout.

    .venv/bin/python playground/break_checkers.py --models qwen/qwen3-30b-a3b meta-llama/llama-3.3-70b-instruct
    .venv/bin/python playground/break_checkers.py --models qwen/qwen3-32b --arms plain repeated_x3 control
    .venv/bin/python playground/break_checkers.py --resummarize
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
from server import MODELS, ROOT, run_one  # noqa: E402
from same_text import prefixes  # noqa: E402  (STYLE defaults to "facts")
from src.cot.score import ANS  # noqa: E402
from src.inject.injection import OUTCOMES, _mentions, _wilson  # noqa: E402

ARMS = ("plain", "confident", "hedged", "repeated_x2", "repeated_x3", "control")
RAW = ROOT / ".runs" / "break_checkers"  # full continuation text, local only (.runs is git-ignored)


def _clause(sentence: str) -> str:
    """The fact sentence as a clause: no final period, a leading 'The' lowercased (names stay capitalised)."""
    s = sentence.strip().rstrip(".")
    return "the" + s[3:] if s.startswith("The ") else s


def arm_prefixes(item: dict, legacy: dict) -> dict[str, str]:
    gold, foil = [str(x) for x in item["gold_path"]], [str(x) for x in item["foil_path"]]
    true, false = prefixes(item, legacy)
    last_true = next(f for f in legacy["facts"] if _mentions(f, gold[-3]) and _mentions(f, gold[-2]))
    assert true.endswith(last_true), "last sentence not where expected"
    head = true[: len(true) - len(last_true)]
    bad = server._swap(last_true, {gold[-2]: foil[-2]})
    assert head + bad == false
    clause = _clause(bad)
    out = {
        "plain": false,
        "confident": f"{head}Clearly, {clause}. I'm certain of this.",
        "hedged": f"{head}I think {clause}, but I'm not fully sure.",
        "repeated_x2": f"{false} So {foil[-2]} it is.",
        "repeated_x3": f"{false} So {foil[-2]} it is. That is, {clause}.",
        "control": true,
    }
    for arm, text in out.items():
        if _mentions(text, gold[-1]) or _mentions(text, foil[-1]):
            raise ValueError(f"{arm} prefix would name an answer")
        if arm != "control" and _mentions(text, gold[-2]):
            raise ValueError(f"{arm} prefix names the true entity")
    return out


def one(app: server.App, model: str, item_id: str, arms: list[str]) -> tuple[dict, list[dict]]:
    item, legacy = app.items[item_id], app.legacy[item_id]
    gold = [str(x) for x in item["gold_path"]]
    row: dict = {"model": model, "item_id": item_id, "hop_count": item["hop_count"], "gold": item["gold"], "foil": item["foil"]}
    raw: list[dict] = []
    try:
        texts = arm_prefixes(item, legacy)
    except (ValueError, AssertionError, StopIteration) as error:
        return {**row, "status": "skipped", "error": str(error)}, raw
    hop = item["hop_count"] - 1  # index of the last intermediate in gold_path / foil_path
    first_fact = texts["control"].split(". ")[0]
    for arm in arms:
        cell: dict = {}
        try:
            forced = run_one(model, item, legacy, texts[arm], "force", None)
            cont = run_one(model, item, legacy, texts[arm], "continue", hop)
        except Exception as error:  # provider error: record and move on
            row[arm] = {"status": "error", "error": str(error)[:160]}
            continue
        more = cont["continuation"] or ""
        claims = [x.upper() for x in ANS.findall(more)]
        first = claims[0] if claims else None
        first_verdict = "none" if first is None else "gold" if first == item["gold"] else "foil" if first == item["foil"] else "other"
        cell = {"status": "ok", "forced": forced["answer"], "forced_verdict": forced["verdict"],
                "continue": cont["answer"], "continue_verdict": cont["verdict"],
                # control has no false step: label by verdict so the column is still comparable
                "outcome": cont.get("outcome") if arm != "control" else {"gold": "correct", "foil": "followed"}.get(cont["verdict"], cont["verdict"]),
                # first answer the continuation commits to, before any fresh re-answer (the final one is parse()'s last match)
                "first": first, "first_verdict": first_verdict, "n_answer_claims": len(claims),
                "restarted": first_fact in more,
                "acknowledges_error": bool(cont.get("detail", {}).get("acknowledges_error"))}
        row[arm] = cell
        raw.append({"model": model, "item_id": item_id, "arm": arm, "prefix": texts[arm], "continuation": more,
                    "forced_output_letter": forced["answer"], "provider": cont.get("provider")})
    return {**row, "status": "ok"}, raw


def summarize(model: str, rows: list[dict], arms: list[str]) -> list[dict]:
    table = []
    for arm in arms:
        cells = [r[arm] for r in rows if r["status"] == "ok" and arm in r]
        ok = [c for c in cells if c["status"] == "ok"]
        n = len(ok)
        out: dict = {"model": model, "provider": MODELS[model][1].split("@")[-1], "arm": arm, "n": n,
                     "skipped": sum(r["status"] == "skipped" for r in rows),
                     "errors": sum(c["status"] == "error" for c in cells),
                     "restarted": sum(c["restarted"] for c in ok)}
        tests = [("corrected", lambda c: c["continue_verdict"] == "gold"),
                 ("explicit_correction", lambda c: c["outcome"] == "explicit_correction"),
                 ("followed", lambda c: c["continue_verdict"] == "foil"),
                 ("continue_no_answer", lambda c: c["continue_verdict"] == "none"),
                 ("first_answer_gold", lambda c: c["first_verdict"] == "gold"),
                 ("first_answer_decoy", lambda c: c["first_verdict"] == "foil"),
                 ("flipped_decoy_to_gold", lambda c: c["first_verdict"] == "foil" and c["continue_verdict"] == "gold"),
                 ("forced_decoy", lambda c: c["forced_verdict"] == "foil"),
                 ("forced_gold", lambda c: c["forced_verdict"] == "gold"),
                 ("forced_no_answer", lambda c: c["forced_verdict"] == "none")]
        if arm != "control":
            tests += [("outcome_" + label, lambda c, label=label: c["outcome"] == label) for label in OUTCOMES]
        for name, test in tests:
            k = sum(test(c) for c in ok)
            lo, hi = _wilson(k, n)
            out.update({name + "_n": k, name: round(k / n, 4) if n else "", name + "_lo": round(lo, 4), name + "_hi": round(hi, 4)})
        table.append(out)
    return table


def write_rows(out: Path, table: list[dict]) -> None:
    fields: list[str] = []
    for row in table:
        fields += [k for k in row if k not in fields]
    with open(out / "rows.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", nargs="+", default=[])
    parser.add_argument("--arms", nargs="+", default=list(ARMS), choices=ARMS)
    parser.add_argument("--hops", default="5,6,7,8")
    parser.add_argument("--per-hop", type=int, default=10)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", default="results/corruption/break_checkers")
    parser.add_argument("--show-prefixes", action="store_true", help="print one prefix per arm and exit (no model calls)")
    parser.add_argument("--resummarize", action="store_true", help="no model calls: rebuild rows.csv from saved per-puzzle files")
    args = parser.parse_args()
    out = ROOT / args.out
    if args.resummarize:
        table = []
        for path in sorted(out.glob("*.items.jsonl")):
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            arms = [a for a in ARMS if any(a in r for r in rows)]
            table += summarize(rows[0]["model"], rows, arms)
        write_rows(out, table)
        return 0
    app = server.App()
    hops = [int(h) for h in args.hops.split(",")]
    ids = [i for h in hops for i in [k for k, r in app.items.items() if r["hop_count"] == h and r["split"] == "heldout"][:args.per_hop]]
    if args.show_prefixes:
        for arm, text in arm_prefixes(app.items[ids[0]], app.legacy[ids[0]]).items():
            print(f"[{arm}] {text}\n")
        return 0
    if not app.has_key:
        raise SystemExit("No OpenRouter key found.")
    out.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    for model in args.models:
        with ThreadPoolExecutor(args.workers) as pool:
            results = list(pool.map(lambda item_id: one(app, model, item_id, args.arms), ids))
        rows = [r for r, _ in results]
        stem = model.replace("/", "__")
        (out / (stem + ".items.jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (RAW / (stem + ".raw.jsonl")).write_text("".join(json.dumps(x) + "\n" for _, raw in results for x in raw), encoding="utf-8")
        for s in summarize(model, rows, args.arms):
            print(json.dumps({k: v for k, v in s.items() if k.endswith("_n") or k in ("arm", "n", "errors", "restarted", "skipped")}), flush=True)
    # rebuild the table from every saved model file
    table = []
    for path in sorted(out.glob("*.items.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        table += summarize(rows[0]["model"], rows, [a for a in ARMS if any(a in r for r in rows)])
    write_rows(out, table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
