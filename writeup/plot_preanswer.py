#!/usr/bin/env python3
"""Plot exact Qwen pre-answer foil choices with pair and item denominators."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import matplotlib.pyplot as plt


DEFAULT_INPUT = Path("results/replay/qwen17-heldout-preanswer/scores.jsonl")
DEFAULT_OUTPUT = Path("results/replay/qwen17-heldout-preanswer/fig_preanswer")


def summarize(path: Path) -> dict[int, dict[str, dict[str, float | int]]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    pairs: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    for row in rows:
        pair = str(row["pair_id"])
        arm = row["intervention"]
        if arm not in {"true_preanswer", "false_preanswer"} or arm in pairs[pair]:
            raise ValueError(f"unexpected or duplicate arm in {pair}: {arm}")
        pairs[pair][arm] = row

    bins: dict[int, list[dict]] = collections.defaultdict(list)
    for pair, arms in pairs.items():
        if set(arms) != {"true_preanswer", "false_preanswer"}:
            raise ValueError(f"incomplete pair: {pair}")
        true, false = arms["true_preanswer"], arms["false_preanswer"]
        if true["item_id"] != false["item_id"] or true["steps_remaining"] != false["steps_remaining"]:
            raise ValueError(f"pair mismatch: {pair}")
        bins[1 if int(true["steps_remaining"]) == 1 else 2].append({"true": true, "false": false})

    result: dict[int, dict[str, dict[str, float | int]]] = {}
    for position, pair_rows in bins.items():
        n = len(pair_rows)
        items = {pair["true"]["item_id"] for pair in pair_rows}
        result[position] = {"items": {"n": len(items)}}
        for arm in ("true", "false"):
            foil = sum(pair[arm]["answer"] == pair[arm]["intended_foil"] for pair in pair_rows)
            result[position][arm] = {"n": n, "foil": foil, "rate": foil / n if n else 0.0}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT.with_suffix(".png"))
    args = parser.parse_args()

    data = summarize(args.input)
    expected = {1: (22, 22), 2: (36, 18)}
    for position, (pairs, items) in expected.items():
        if position not in data or data[position]["true"]["n"] != pairs or data[position]["items"]["n"] != items:
            raise ValueError(f"unexpected coverage for position bin {position}: {data.get(position)}")

    labels = ["Last written\nintermediate", "Earlier\nintermediates"]
    positions = [1, 2]
    colors = {"true": "#4C78A8", "false": "#E45756"}
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.4), sharey=True)
    for ax, label, position in zip(axes, labels, positions):
        width = 0.34
        for offset, arm in ((-width / 2, "true"), (width / 2, "false")):
            cell = data[position][arm]
            x = 0.5 + offset
            rate = float(cell["rate"])
            ax.bar(x, rate, width=width, color=colors[arm], edgecolor="white", linewidth=0.8)
            ax.text(x, rate + 0.025, f"{cell['foil']}/{cell['n']}\n{rate:.0%}",
                    ha="center", va="bottom", fontsize=11, fontweight="bold")
        item_n = data[position]["items"]["n"]
        pair_n = data[position]["true"]["n"]
        ax.set_title(f"{label}\n{item_n} items · {pair_n} matched reads", fontsize=13, pad=12)
        ax.set_xlim(0, 1)
        ax.set_xticks([0.5], ["Foil-choice rate"])
        ax.set_ylim(0, 0.72)
        ax.grid(axis="y", color="#d9dde3", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_ylabel("Forced answer readouts selecting the foil")
    axes[0].set_yticks([0, .2, .4, .6], ["0%", "20%", "40%", "60%"])
    legend_handles = [plt.Rectangle((0, 0), 1, 1, color=colors[arm]) for arm in ("true", "false")]
    fig.legend(legend_handles, ["Unmodified cut", "Matched false edit"],
               loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.91), fontsize=11)
    fig.suptitle("A last-step edit shifts foil choices in a forced readout",
                 x=0.5, y=1.01, fontsize=17, fontweight="bold")
    fig.text(0.5, 0.015,
             "Qwen3-1.7B exact replay; puzzle facts remain visible. Earlier bins overlap the last-step cohort. "
             "Four unedited cuts already mention the foil answer; none of those four false-edit reads chose it. "
             "Forced A–D readout, not generated continuation.",
             ha="center", va="bottom", fontsize=8.4, color="#4c5563", wrap=True)
    fig.tight_layout(rect=(0.02, 0.08, 0.98, 0.84))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=220, bbox_inches="tight")
    fig.savefig(args.out.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)
    print(args.out)
    print(args.out.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
