"""Whose reasoning is it? Qwen3.5 9B and Inkling 2 Mini each read their own and the other's reasoning
with a false last step.

Writer = the model whose saved original reasoning is edited. Reader = the model that answers. The edit is the
playground's "Swap in a false step" on the last middle step (the true entity becomes the decoy chain's entity and
the text stops right after that sentence). Each puzzle is also run on the same cut with no swap (control).

    python playground/cross_writer.py run --mode force --hops 5,6,7,8 --n 20     # needs an OpenRouter key
    python playground/cross_writer.py run --mode continue --hops 6 --n 20
    python playground/cross_writer.py analyze                                     # table, CSV and figure
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "corruption" / "cross_writer"
Q, I = "qwen/qwen3.5-9b", "thinkingmachines/inkling-2-mini"
LABEL = {Q: "Qwen3.5 9B", I: "Inkling 2 Mini"}


def run(mode: str, hops: list[int], n: int) -> None:
    import server
    server.APP = app = server.App()
    path = OUT / f"rows_{mode}.jsonl.gz"
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for k in hops:
            for reader in (Q, I):
                for writer in (Q, I):
                    result = app.batch({"model": reader, "writer": writer, "kind": "false_step", "mode": mode,
                                        "hops": k, "n": n, "params": {"hop": "last", "cut_after": True, "seed": 0}})
                    handle.write(json.dumps({"reader": reader, "writer": writer, "mode": mode, "hops": k, **result}) + "\n")
                    print(LABEL[reader], "<-", LABEL[writer], mode, k, "decoy", result["summary"]["followed"]["count"],
                          "of", result["summary"]["n"], flush=True)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def load(mode: str) -> dict[tuple[str, str], dict[str, dict]]:
    cells: dict[tuple[str, str], dict[str, dict]] = {}
    with gzip.open(OUT / f"rows_{mode}.jsonl.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            batch = json.loads(line)
            for row in batch["rows"]:
                if "skip" not in row:
                    cells.setdefault((batch["reader"], batch["writer"]), {})[row["item_id"]] = row
    return cells


def analyze() -> None:
    out_rows = []
    for mode in ("force", "continue"):
        if not (OUT / f"rows_{mode}.jsonl.gz").exists():
            continue
        cells = load(mode)
        # Matched: puzzles where the unedited cut gives the right answer in all four reader/writer cells.
        matched = set.intersection(*[{i for i, r in v.items() if r["control_verdict"] == "gold"} for v in cells.values()])
        for (reader, writer), rows in sorted(cells.items()):
            for subset, ids in (("all", sorted(rows)), ("matched", sorted(matched))):
                n = len(ids)
                decoy = sum(rows[i]["edited_verdict"] == "foil" for i in ids)
                lo, hi = wilson(decoy, n)
                out_rows.append({"mode": mode, "subset": subset, "reader": reader, "writer": writer, "n": n,
                                 "decoy": decoy, "decoy_rate": round(decoy / n, 4) if n else "", "lo": round(lo, 4),
                                 "hi": round(hi, 4),
                                 "control_correct": sum(rows[i]["control_verdict"] == "gold" for i in ids),
                                 "control_decoy": sum(rows[i]["control_verdict"] == "foil" for i in ids),
                                 "edited_none": sum(rows[i]["edited_verdict"] == "none" for i in ids)})
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out_rows[0]))
        writer.writeheader()
        writer.writerows(out_rows)
    for r in out_rows:
        print(f"{r['mode']:8} {r['subset']:7} {LABEL[r['reader']]:>14} <- {LABEL[r['writer']]:<14} "
              f"{r['decoy']}/{r['n']} ({100 * float(r['decoy_rate'] or 0):.0f}%, {100 * r['lo']:.0f}-{100 * r['hi']:.0f})  "
              f"control correct {r['control_correct']}/{r['n']}")
    figure(out_rows)


def figure(rows: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {Q: "#257de0", I: "#f47230"}  # categorical slots 1 and 2; colour = whose reasoning
    panels = [("force", "matched", "Answer right away\n(35 puzzles, 5–8 steps)"),
              ("continue", "all", "Keep thinking\n(20 puzzles, 6 steps)")]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, (mode, subset, title) in zip(axes, panels):
        for xi, reader in enumerate((Q, I)):
            for wi, writer in enumerate((Q, I)):
                r = next((r for r in rows if r["mode"] == mode and r["subset"] == subset
                          and r["reader"] == reader and r["writer"] == writer), None)
                if not r:
                    continue
                x, p = xi + (wi - 0.5) * 0.36, float(r["decoy_rate"])
                ax.bar(x, p, width=0.32, color=colors[writer], label=f"Reasoning by {LABEL[writer]}" if xi == 0 and mode == "continue" else None)
                ax.errorbar(x, p, yerr=[[p - r["lo"]], [r["hi"] - p]], color="#444", capsize=3, lw=1)
                ax.text(x, r["hi"] + 0.03, f"{r['decoy']}/{r['n']}", ha="center", fontsize=8, color="#333")
        ax.set_xticks([0, 1], [f"{LABEL[Q]}\nanswers", f"{LABEL[I]}\nanswers"])
        ax.set_title(title, fontsize=10)
        ax.set_ylim(0, 1.12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e5e5e5", lw=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Answers that went to the decoy")
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    axes[1].legend(frameon=False, fontsize=9, loc="upper right")
    fig.suptitle("False last step: whose reasoning it is matters more than who reads it", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_cross_writer.png", dpi=160)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--mode", default="force", choices=("force", "continue"))
    r.add_argument("--hops", default="5,6,7,8")
    r.add_argument("--n", type=int, default=20)
    sub.add_parser("analyze")
    args = parser.parse_args()
    if args.cmd == "run":
        run(args.mode, [int(h) for h in args.hops.split(",")], args.n)
    else:
        analyze()
