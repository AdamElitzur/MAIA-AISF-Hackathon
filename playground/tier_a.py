"""Counts for the Tier A text-route batch (context tampering, false chains, quoted vs own, last-step deletion).

Reads the rows Francesco's runners wrote under .runs/adam_x_<model>/ and writes counts with Wilson intervals,
for all rows and for clean pre-answer cuts (``src.eval.plot_e4.clean_cut`` on both the unedited and the edited prefix).

    python playground/tier_a.py --models inkling qwen32b --out results/corruption/adam_x
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.cot.chain_edits import build  # noqa: E402
from src.eval.plot_e4 import clean_cut  # noqa: E402
from src.inject.injection import _wilson  # noqa: E402

FILES = (("context_swap", "chains_ctx.jsonl"), ("false_chain", "chains.jsonl"), ("quote", "e4_quote.jsonl"), ("last_step_deletion", "e4_lastdel.jsonl"))


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", nargs="+", default=["inkling", "qwen32b"])
    parser.add_argument("--out", default="results/corruption/adam_x")
    args = parser.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    table, flat = [], []
    for short in args.models:
        run = ROOT / ".runs" / f"adam_x_{short}"
        items = {row["id"]: row for row in load(run / "items.jsonl")}
        traces = {row["item_id"]: row for row in load(run / "traces.jsonl") if row.get("mode") == "cot"}
        clean: dict[tuple[str, int, str], bool] = {}
        for experiment, name in FILES:
            rows = load(run / name)
            cells: dict[tuple, list[dict]] = {}
            for row in rows:
                arm = row.get("variant") or row.get("arm")
                readout = row.get("readout") or ("continue" if experiment == "quote" else "force")
                is_clean = None
                if "variant" in row and row["item_id"] in traces and row.get("outcome") != "not_found":
                    variant = row["variant"] if row["variant"] != "ctx_swap" else "true2"  # context swap leaves the text true
                    key = (row["item_id"], int(row["j"]), variant)
                    if key not in clean:  # clean on both the unedited and the edited prefix
                        built = build(traces[row["item_id"]]["cot"], items[row["item_id"]], int(row["j"]))
                        clean[key] = bool(built) and all(clean_cut(built[0][name], items[row["item_id"]]) for name in ("true2", variant))
                    is_clean = clean[key]
                flat.append({"experiment": experiment, "model": row.get("model"), "item_id": row["item_id"], "k": row.get("k"),
                             "arm": arm, "readout": readout, "clean_cut": "" if is_clean is None else int(is_clean),
                             "pred": row.get("pred"), "outcome": row.get("outcome")})
                if row.get("outcome") == "not_found" or row.get("error") not in (None, "None"):
                    continue
                for scope in ("all",) + (("clean",) if is_clean else ()):
                    cells.setdefault((arm, readout, scope), []).append(row)
            for (arm, readout, scope), used in sorted(cells.items()):
                counts, n = Counter(row["outcome"] for row in used), len(used)
                parsed = n - counts["parse_fail"]
                entry = {"experiment": experiment, "model": used[0]["model"], "arm": arm, "readout": readout, "scope": scope,
                         "n_rows": n, "n_items": len({row["item_id"] for row in used}), "followed": counts["followed"],
                         "correct": counts["correct"], "other": counts["other"], "parse_fail": counts["parse_fail"]}
                for name_, count, denom in (("followed_rate", counts["followed"], n), ("correct_rate", counts["correct"], n),
                                            ("followed_of_parsed", counts["followed"], parsed)):
                    low, high = _wilson(count, denom)
                    entry.update({name_: round(count / denom, 4) if denom else "", name_ + "_lo": round(low, 4), name_ + "_hi": round(high, 4)})
                table.append(entry)
                print(f"{experiment:<19} {short:<8} {str(arm):<12} {readout:<9} {scope:<5} n={n:<4} followed {counts['followed']:<4} "
                      f"correct {counts['correct']:<4} other {counts['other']:<3} parse_fail {counts['parse_fail']}")
    for name, rows in (("summary.csv", table), ("rows.csv", flat)):
        with open(out / name, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
