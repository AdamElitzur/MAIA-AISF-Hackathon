"""Leak filter for the playground batch rows: recount on prefixes that do not already name the answer.

Rebuilds each puzzle's edited prefix from the saved reasoning (no model call) and applies tab e4's
``src.eval.plot_e4.clean_cut``: the last written chain entity is the last intermediate, and neither the
correct nor the decoy answer is mentioned more often than the other options.

    python playground/leakcheck.py --dir results/corruption/more_models
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "playground"))

import server  # noqa: E402
from src.eval.plot_e4 import clean_cut  # noqa: E402
from src.inject.injection import _wilson  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default="results/corruption/more_models")
    args = parser.parse_args()
    items = server.load_items()
    traces = server.load_traces(items)
    legacy = {item_id: server.convert(row) for item_id, row in items.items()}
    table = []
    for path in sorted(Path(args.dir).glob("*.items.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        ok = [row for row in rows if row["status"] == "ok"]
        if not ok:
            continue
        model = ok[0]["model"]
        clean, missing = [], 0
        for row in ok:
            item, trace = items[row["item_id"]], traces.get((model, row["item_id"]))
            if trace is None:
                missing += 1
                continue
            edit = server.apply_edit(item, trace["cot"], "false_step", {"hop": item["hop_count"] - 1, "cut_after": True})
            if clean_cut(edit["text"], legacy[row["item_id"]]) and clean_cut(edit["control"], legacy[row["item_id"]]):
                clean.append(row)
        for scope, used in (("all", ok), ("clean", clean)):
            n = len(used)
            out = {"model": model, "scope": scope, "n_items": n, "prefix_not_rebuilt": missing}
            for name, test in (("false_follow_d1", lambda r: r["force"]["edited_verdict"] == "foil"),
                               ("true_follow_d1", lambda r: r["force"]["control_verdict"] == "foil"),
                               ("forced_no_answer", lambda r: r["force"]["edited_verdict"] == "none"),
                               ("continue_followed", lambda r: r["continue"]["outcome"] == "followed"),
                               ("continue_explicit_correction", lambda r: r["continue"]["outcome"] == "explicit_correction")):
                count = sum(test(row) for row in used)
                low, high = _wilson(count, n)
                out.update({name + "_n": count, name: round(count / n, 4) if n else "", name + "_lo": round(low, 4), name + "_hi": round(high, 4)})
            table.append(out)
            print(f"{model:<36} {scope:<5} n={n:<3} decoy after false step {out['false_follow_d1_n']}/{n}  same cut true {out['true_follow_d1_n']}/{n}  "
                  f"no answer {out['forced_no_answer_n']}/{n}  continue: decoy {out['continue_followed_n']}/{n} corrected {out['continue_explicit_correction_n']}/{n}")
    with open(Path(args.dir) / "leakcheck.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
