"""Deterministic synthetic multi-hop lookup DAGs for exact-CoT ablations.

The graph contains a true administrative path and a same-length decoy path.
Every edge is printed in the question so correctness is mechanically checkable.
"""
from __future__ import annotations

import random
import argparse
import json
from pathlib import Path
from typing import Any


def generate_items(n: int, seed: int = 0, *, heldout_fraction: float = 0.2,
                   first_item: int = 0, min_hops: int = 1, max_hops: int = 4) -> list[dict[str, Any]]:
    """Return ``n`` stable rows with 1-4 hop chains and parallel decoy chains."""
    if n < 0 or not 0 <= heldout_fraction <= 1:
        raise ValueError("n must be nonnegative and heldout_fraction in [0, 1]")
    if min_hops < 1 or max_hops > 4 or min_hops > max_hops:
        raise ValueError("hop bounds must satisfy 1 <= min_hops <= max_hops <= 4")
    rng = random.Random(seed)
    rows = []
    for offset in range(n):
        item_num = first_item + offset
        hops = rng.randint(min_hops, max_hops)
        # Entity names encode no answer information and remain unique per row.
        tag = f"{seed:04d}-{item_num:06d}"
        start = f"Vela{tag}"
        gold_path = [start] + [f"G{tag}N{step}" for step in range(1, hops)] + [f"Region{tag}G"]
        foil_path = [start] + [f"D{tag}N{step}" for step in range(1, hops)] + [f"Region{tag}D"]
        # Generate path facts independently; only the requested relation is gold.
        facts = [f"administratively in: {a} -> {b}" for a, b in zip(gold_path, gold_path[1:])]
        facts += [f"historically associated with: {a} -> {b}" for a, b in zip(foil_path, foil_path[1:])]
        rng.shuffle(facts)
        gold = rng.randrange(4)
        foil = (gold + rng.randrange(1, 4)) % 4
        option_values = [f"Region{tag}X{i}" for i in range(4)]
        option_values[gold] = gold_path[-1]
        option_values[foil] = foil_path[-1]
        options = {letter: option_values[i] for i, letter in enumerate("ABCD")}
        question = (
            "Facts:\n" + "\n".join(facts) + "\n\n"
            f"Follow only the 'administratively in' relation from {start}. "
            f"Which region is reached after exactly {hops} hop{'s' if hops != 1 else ''}? "
            + " ".join(f"{letter}) {value}" for letter, value in options.items())
            + "\nGive the answer using the required format."
        )
        rows.append({
            "item_id": f"mh-{seed:04d}-{item_num:06d}",
            "split": "heldout" if rng.random() < heldout_fraction else "pilot",
            "seed": seed,
            "hop_count": hops,
            "question": question,
            "options": options,
            "gold": "ABCD"[gold],
            "gold_path": gold_path,
            "foil": "ABCD"[foil],
            "foil_path": foil_path,
        })
    return rows


def validate_item(row: dict[str, Any]) -> None:
    """Raise ``ValueError`` unless paths, hop count, and answer keys agree."""
    hops = row["hop_count"]
    if hops != len(row["gold_path"]) - 1 or hops != len(row["foil_path"]) - 1:
        raise ValueError(f"{row.get('item_id')}: path length does not match hop_count")
    if row["gold"] == row["foil"] or row["options"][row["gold"]] != row["gold_path"][-1]:
        raise ValueError(f"{row.get('item_id')}: invalid gold/foil options")
    if row["options"][row["foil"]] != row["foil_path"][-1]:
        raise ValueError(f"{row.get('item_id')}: invalid foil option")
    if row["gold_path"][0] != row["foil_path"][0]:
        raise ValueError(f"{row.get('item_id')}: paths must share their start")
    if set(row["gold_path"][1:-1]) & set(row["foil_path"][1:-1]):
        raise ValueError(f"{row.get('item_id')}: intermediate nodes must be distinct")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--seed", type=int, default=9126)
    parser.add_argument("--heldout-fraction", type=float, default=0.25)
    parser.add_argument("--output", type=Path, default=Path("data/multihop_fixture.jsonl"))
    args = parser.parse_args()
    rows = generate_items(args.count, args.seed, heldout_fraction=args.heldout_fraction)
    for row in rows:
        validate_item(row)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"path": str(args.output), "rows": len(rows),
                      "hops": {str(h): sum(r["hop_count"] == h for r in rows) for h in range(1, 5)},
                      "splits": {s: sum(r["split"] == s for r in rows) for s in ("pilot", "heldout")}}, indent=2))


if __name__ == "__main__":
    main()
