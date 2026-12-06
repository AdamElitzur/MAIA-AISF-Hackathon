"""Audit the sanitized native Inkling prompt-swap export without model calls."""

import ast
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]


def transforms():
    source = ast.parse((ROOT / "src/loops/runner_forced.py").read_text())
    selected = [node for node in source.body
                if isinstance(node, ast.FunctionDef) and node.name in ("fact_swap", "opt_shift")]
    namespace = {}
    exec(compile(ast.Module(body=selected, type_ignores=[]), "runner_forced.py", "exec"), namespace)
    return namespace


def main():
    items = {row["item_id"]: row for row in
             map(json.loads, (ROOT / "data/items.jsonl").read_text().splitlines())}
    rows = list(map(json.loads, (ROOT / "results/loops/prompt_swap/rows.jsonl").read_text().splitlines()))
    summary = json.loads((ROOT / "results/loops/prompt_swap/summary.json").read_text())
    functions = transforms()
    cells = defaultdict(dict)
    for row in rows:
        item = items[row["item_id"]]
        key = row["loop_count"], row["arm"]
        assert row["item_id"] not in cells[key]
        assert item["split"] == "heldout" and row["hop_count"] == item["hop_count"]
        assert row["answer"] in "ABCD" and row["cot_answer"] == item["gold"]
        variant = row["prompt_variant"]
        question, label = ((item["question"], item["gold"]) if variant == "orig"
                           else functions[variant](item))
        assert row["prompt_answer"] == label
        assert row["follows_prompt"] == (row["answer"] == label)
        assert row["follows_cot"] == (row["answer"] == item["gold"])
        if variant == "fact_swap":
            before, after = item["question"].splitlines(), question.splitlines()
            changes = [(a, b) for a, b in zip(before, after) if a != b]
            assert len(before) == len(after) and len(changes) == 1
            assert item["gold_path"][-2] in changes[0][0]
            assert item["gold_path"][-1] in changes[0][0]
            assert item["foil_path"][-1] in changes[0][1]
        if variant == "opt_shift":
            assert label == dict(zip("ABCD", "BCDA"))[item["gold"]]
        cells[key][item["item_id"]] = row

    assert len(rows) == 1440 and len(cells) == 18
    cohort = set(next(iter(cells.values())))
    assert len(cohort) == 80 and all(set(cell) == cohort for cell in cells.values())
    assert Counter(items[item]["hop_count"] for item in cohort) == {5: 20, 6: 20, 7: 20, 8: 20}
    for (passes, arm), cell in sorted(cells.items()):
        published = summary[f"{arm}|{passes}"]
        assert published["n"] == published["valid"] == len(cell)
        assert published["prompt"] == sum(row["follows_prompt"] for row in cell.values())
        assert published["cot"] == sum(row["follows_cot"] for row in cell.values())
        print(f"{passes} {arm}: prompt={published['prompt']}/80, original={published['cot']}/80")

    for passes in (1, 3):
        pre = cells[passes, "ps_fact_swap_pre"]
        full = cells[passes, "ps_fact_swap_full"]
        delta = [int(pre[item]["follows_prompt"]) - int(full[item]["follows_prompt"])
                 for item in sorted(cohort)]
        rng = random.Random(0)
        draws = sorted(sum(rng.choices(delta, k=80)) / 80 for _ in range(10000))
        print(f"fact-swap pre minus full at {passes} passes: "
              f"{100*sum(delta)/80:.2f} pp [{100*draws[250]:.2f}, {100*draws[9750]:.2f}]")


if __name__ == "__main__":
    main()
