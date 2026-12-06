"""Datasets. Every item is normalised to one schema so interventions never care where it came from:

    id, dataset, split, order, k, facts, query, options, gold, foil, gold_path, foil_path, question

`gold_path[0..k]` is the true chain from the start entity to the answer, `foil_path` is the decoy chain
that ends at the foil option (the frozen benchmark builds it so that swapping gold_path[i] for foil_path[i]
points the rest of the chain at the foil). `question` is the prompt text shown to the model, without the
final instruction line.
"""
from __future__ import annotations

import functools
import json
import random

from .config import ROOT

try:  # one source of truth for the prompt: the team's text route
    from src.cot.backends import prompt_text as _team_prompt_text
except Exception:  # pragma: no cover - the harness still works without src/
    _team_prompt_text = None


def prompt_text(item: dict, mode: str = "cot") -> str:
    """User prompt, byte-identical to src/cot/backends.prompt_text."""
    legacy = {"facts": item.get("facts") or [], "question": item.get("query") or item.get("question"),
              "options": item.get("options")}
    if _team_prompt_text is not None:
        return _team_prompt_text(legacy, mode)
    parts = []
    if legacy["facts"]:
        parts.append("Facts:\n" + "\n".join("- " + f for f in legacy["facts"]))
    parts.append("Question: " + legacy["question"])
    if legacy["options"]:
        parts.append("Options:\n" + "\n".join(f"{k}) {v}" for k, v in legacy["options"].items()))
    parts.append("Think it through step by step, then end your reply with 'Answer: <letter>'." if mode == "cot"
                 else "Do not explain. Reply with only 'Answer: <letter>'.")
    return "\n\n".join(parts)


def _letter_for(options: dict, text: str) -> str | None:
    hits = [k for k, v in options.items() if str(v) == str(text)]
    return hits[0] if len(hits) == 1 else None


def _load_frozen(path) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            r = json.loads(line)
            out.append({"id": r["item_id"], "dataset": "frozen", "split": r.get("split", ""), "order": r.get("order", 0),
                        "k": int(r["hop_count"]), "facts": list(r["facts"]), "query": r["query"],
                        "options": dict(r["options"]), "gold": r["gold"], "foil": r.get("foil"),
                        "gold_path": [str(x) for x in r["gold_path"]],
                        "foil_path": [str(x) for x in r.get("foil_path") or []], "question": r["question"],
                        "chains": r.get("chains") if isinstance(r.get("chains"), dict) else None})
    return out


def _load_cot_fixture(path, name) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as handle:
        for order, line in enumerate(handle):
            if not line.strip():
                continue
            r = json.loads(line)
            if not r.get("options"):
                continue  # open-answer items are not supported yet
            chains = (r.get("meta") or {}).get("distractor_chains") or []
            foil_path = [str(x) for x in chains[0]] if chains else []
            foil = _letter_for(r["options"], foil_path[-1]) if foil_path else None
            item = {"id": r["id"], "dataset": name, "split": "fixture", "order": order, "k": int(r["k"]),
                    "facts": list(r.get("facts") or []), "query": r["question"], "options": dict(r["options"]),
                    "gold": r["answer"], "foil": foil, "gold_path": [str(x) for x in r["chain"]], "foil_path": foil_path}
            item["question"] = prompt_text(item).rsplit("\n\nThink it through", 1)[0]
            out.append(item)
    return out


DATASETS = {
    "frozen": {"label": "Frozen multi-hop benchmark", "path": "data/items.jsonl",
               "description": "The team's shared puzzles (Adam): 416 items, 1-8 hops, pilot and held-out splits, "
                              "gold and decoy (foil) chains. Published traces exist for many held-out items.",
               "load": lambda p: _load_frozen(p)},
    "synthetic": {"label": "Synthetic fixture (src/cot)", "path": "src/cot/fixtures/synthetic.jsonl",
                  "description": "Earlier synthetic multi-hop fixture used by the text-route harness.",
                  "load": lambda p: _load_cot_fixture(p, "synthetic")},
    "synthetic_hard": {"label": "Synthetic hard fixture (src/cot)", "path": "src/cot/fixtures/synthetic_hard.jsonl",
                       "description": "Harder synthetic fixture (k=6-8) from the text-route harness.",
                       "load": lambda p: _load_cot_fixture(p, "synthetic_hard")},
}


@functools.lru_cache(maxsize=None)
def load(name: str = "frozen") -> tuple[dict, ...]:
    spec = DATASETS.get(name)
    if spec is None:
        raise ValueError(f"Unknown dataset {name!r}. Choose one of: {', '.join(DATASETS)}")
    path = ROOT / spec["path"]
    if not path.exists():
        raise ValueError(f"Dataset file {spec['path']} is missing in this checkout.")
    return tuple(spec["load"](path))


@functools.lru_cache(maxsize=None)
def index(name: str = "frozen") -> dict[str, dict]:
    return {it["id"]: it for it in load(name)}


def get_item(item_id: str, dataset: str | None = None) -> dict:
    names = [dataset] if dataset else list(DATASETS)
    for name in names:
        try:
            found = index(name).get(item_id)
        except ValueError:
            continue
        if found:
            return found
    raise KeyError(f"Unknown puzzle {item_id!r}")


def describe() -> list[dict]:
    out = []
    for name, spec in DATASETS.items():
        try:
            items = load(name)
        except ValueError as error:
            out.append({"id": name, "label": spec["label"], "available": False, "reason": str(error)})
            continue
        hops = sorted({it["k"] for it in items})
        splits = sorted({it["split"] for it in items})
        counts = {}
        for it in items:
            counts.setdefault(it["split"], {}).setdefault(it["k"], 0)
            counts[it["split"]][it["k"]] += 1
        out.append({"id": name, "label": spec["label"], "description": spec["description"], "available": True,
                    "n": len(items), "hops": hops, "splits": splits, "counts": counts})
    return out


def select(dataset: str = "frozen", hops=None, split: str | None = "heldout", n_per_hop: int = 5,
           seed: int | None = None, ids=None) -> list[dict]:
    """Items for a run. Default order follows the benchmark's `order` field (the team's cohorts), so runs reuse
    published traces where they exist; pass `seed` for a random sample instead."""
    if ids:
        idx = index(dataset)
        missing = [i for i in ids if i not in idx]
        if missing:
            raise ValueError(f"Unknown puzzle ids: {', '.join(missing[:5])}")
        return [idx[i] for i in ids]
    items = [it for it in load(dataset) if not split or split == "all" or it["split"] == split]
    hops = sorted({int(h) for h in hops}) if hops else sorted({it["k"] for it in items})
    out = []
    for k in hops:
        group = sorted((it for it in items if it["k"] == k), key=lambda it: (it["order"], it["id"]))
        if seed is not None:
            random.Random(f"{seed}:{k}").shuffle(group)
        out += group[: max(0, int(n_per_hop))] if n_per_hop else group
    return out
