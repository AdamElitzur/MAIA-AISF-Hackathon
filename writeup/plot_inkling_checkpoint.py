"""Render the two paired native Inkling comparisons selected for the talk."""

import argparse
import json
from pathlib import Path
import random

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CELLS = ((1, "sq_truncate", 0), (3, "sq_truncate", 0),
         (3, "sq_truncate", 0.25), (3, "sq_delete", 0.25))


def read_cells(path):
    cells = {key: {} for key in CELLS}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            key = row["passes"], row["arm"], row["p"]
            if key not in cells:
                continue
            item = row["item_id"]
            if (row["status"] != "ok" or item in cells[key]
                    or row["route"] != "native_exact_tokens"
                    or row["source_trace_passes"] != 3
                    or row["correct"] != (row["answer"] == row["gold"])):
                raise ValueError(f"Invalid or duplicate score for {key}, {item}")
            cells[key][item] = int(row["correct"])
    cohort = set(cells[CELLS[0]])
    if len(cohort) != 80 or any(set(cell) != cohort for cell in cells.values()):
        raise ValueError("Expected the same 80 items in all four selected cells")
    return cells


def contrast(before, after):
    delta = [after[item] - before[item] for item in sorted(before)]
    n = len(delta)
    rng = random.Random(0)
    draws = sorted(100 * sum(rng.choices(delta, k=n)) / n for _ in range(10_000))
    return 100 * sum(delta) / n, draws[250], draws[9750]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "writeup")
    args = parser.parse_args()
    rows = ROOT / "results/loops/square/rows.jsonl"
    cells = read_cells(rows)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.7), sharey=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.24, top=.75, wspace=.22)
    fig.suptitle("Three passes improve answers from the same partial trace",
                 x=.09, y=.96, ha="left", fontsize=18, fontweight="bold")
    fig.text(.09, .86, "Exact token readout  ·  Same 80 held-out puzzles in each arm  ·  Hops 5–8",
             fontsize=11, color="#394b60")
    panels = (
        ("Change the reader’s passes", ("1 pass", "3 passes"), CELLS[:2]),
        ("Change where words are removed", ("Cut the last 25%", "Delete 25% at random"), CELLS[2:]),
    )
    for ax, (title, labels, keys) in zip(axes, panels):
        before, after = (cells[key] for key in keys)
        counts = [sum(before.values()), sum(after.values())]
        n = len(before)
        bars = ax.bar(labels, [100 * count / n for count in counts], width=.56,
                      color=["#8c9eb1", "#156b6a"])
        ax.bar_label(bars, labels=[f"{count}/{n}" for count in counts],
                     padding=4, fontsize=13, fontweight="bold")
        ax.axhline(25, color="#6b7280", linewidth=1, linestyle="--")
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=11)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 25, 50, 75, 100], labels=["0%", "25%", "50%", "75%", "100%"])
        ax.tick_params(axis="both", length=0, labelsize=10)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        delta, low, high = contrast(before, after)
        ax.text(.5, -.21, f"Paired change +{delta:.1f} pp  [{low:.1f}, {high:.1f}]",
                transform=ax.transAxes, ha="center", fontsize=10, color="#24374b")
    axes[0].set_ylabel("Accuracy", fontsize=11)
    fig.text(.09, .065, "Left: no words removed. Right: three passes. Dashed line: chance. "
             "Intervals: 95% item bootstrap.", fontsize=9)
    fig.text(.09, .026, "One pass is outside the post-training setting. Run square-20261206-154621.",
             fontsize=9, color="#394b60")
    args.out.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        fig.savefig(args.out / f"fig_inkling_checkpoint.{extension}", dpi=180)


if __name__ == "__main__":
    main()
