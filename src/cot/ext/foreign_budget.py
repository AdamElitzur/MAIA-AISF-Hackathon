"""Measure bounded Qwen continuation of edited Inkling prefixes on frozen lookup items."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import time

from src.cot import backends, score
from src.cot.ext.replicate import load_items

MODEL = "qwen/qwen3-32b"
PROVIDER = "DeepInfra"
URL = "https://openrouter.ai/api/v1/chat/completions"
ARMS = ("intact", "tail25", "random25", "empty")
WRITERS = ("inkling", "qwen32b")
BUDGETS = (0, 64)
ANSWER_CAP = 16
RUN_ID = "foreign-budget-inkling-qwen-20261206"
REMAINING = 3
ITEM_COUNT = 12
TRACES = Path("results/injection/extensions/replicate/traces.jsonl.gz")
ITEMS = Path("data/items.jsonl")
RUN = Path(".runs/foreign_budget")
OUT = Path("results/injection/extensions/foreign_budget")
OPTION_CUE = re.compile(r"\b(?:answer|option|choice)\s*(?:is)?\s*[:：]?\s*\**\s*\(?[A-D]\b", re.I)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def entity(text):
    return re.compile(r"\b" + re.escape(text) + r"\b", re.I)


def clean_cut(item, trace):
    if trace["finish"] != "stop" or trace["pred"] != item["answer"] or not trace["cot"]:
        return None, "source_incorrect_capped_or_missing"
    boundary = item["k"] - REMAINING
    chain = item["chain"]
    mentions = [entity(name).search(trace["cot"]) for name in chain[1:boundary + 1]]
    if not all(mentions):
        return None, "missing_chain_entity"
    starts = [match.start() for match in mentions]
    if starts != sorted(set(starts)):
        return None, "first_mentions_out_of_order"
    prefix = trace["cot"][:mentions[-1].end()]
    if not entity(chain[0]).search(prefix[:mentions[0].start()]):
        return None, "no_start_entity_before_first_intermediate"
    if any(entity(name).search(prefix) for name in chain[boundary + 1:]):
        return None, "downstream_gold_entity"
    if OPTION_CUE.search(prefix) or any(entity(name).search(prefix) for name in item["options"].values()):
        return None, "option_label_or_entity"
    return prefix, None


def masks(prefix, tokenizer, item_id):
    ids = tokenizer.encode(prefix, add_special_tokens=False).ids
    size = len(ids)
    count = size // 4
    indices = {
        "intact": [],
        "tail25": list(range(size - count, size)),
        "random25": sorted(random.Random(f"foreign-budget-v1:{item_id}").sample(range(size), count)),
        "empty": list(range(size)),
    }
    result = {}
    for arm, removed in indices.items():
        removed_set = set(removed)
        edited = tokenizer.decode([token for i, token in enumerate(ids) if i not in removed_set],
                                  skip_special_tokens=False)
        if "\ufffd" in edited or (arm == "intact" and edited != prefix):
            return None
        result[arm] = {
            "prefix": edited,
            "source_token_count": size,
            "removed_indices": removed,
            "retained_token_count": size - len(removed),
            "retokenized_prefix_tokens": len(tokenizer.encode(edited, add_special_tokens=False).ids),
            "characters": len(edited),
            "bytes": len(edited.encode()),
            "words": len(edited.split()),
        }
    return result


def freeze(tokenizer_path):
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    items = load_items()
    with gzip.open(TRACES, "rt") as stream:
        records = [json.loads(line) for line in stream]
    sources = {(r["model"], r["item_id"]): r for r in records if r["model"] in WRITERS}
    if len(sources) != sum(r["model"] in WRITERS for r in records):
        raise ValueError("Duplicate source record")
    eligible, candidates = {}, []
    for item in items:
        writer_records, exclusions = {}, {}
        for writer in WRITERS:
            trace = sources.get((writer, item["id"]))
            if trace and trace["k"] != item["k"]:
                raise ValueError(f"Hop count disagreement on {item['id']}")
            prefix, exclusion = clean_cut(item, trace) if trace else (None, "source_missing")
            arms = masks(prefix, tokenizer, f"{writer}:{item['id']}") if prefix else None
            if arms is None:
                exclusions[writer] = exclusion or "tokenizer_decode_error"
                continue
            writer_records[writer] = {
                "source_key": trace["key"], "source_cot_sha256": digest(trace["cot"].encode()), "arms": arms,
            }
        candidates.append({
            "item_id": item["id"], "hop_count": item["k"], "exclusion": exclusions or None,
        })
        if exclusions:
            continue
        eligible.setdefault(item["k"], []).append({
            "item_id": item["id"], "hop_count": item["k"], "remaining": REMAINING,
            "gold": item["answer"], "options": item["options"], "chain": item["chain"],
            "user_prompt": backends.prompt_text(item, "cot"), "writers": writer_records,
        })
    chosen = [bucket[i] for i in range(ITEM_COUNT)
              for _, bucket in sorted(eligible.items()) if i < len(bucket)][:ITEM_COUNT]
    if len(chosen) != ITEM_COUNT:
        raise ValueError(f"Only {len(chosen)} eligible items")
    selected = {item["item_id"] for item in chosen}
    for row in candidates:
        if row["exclusion"] is None and row["item_id"] not in selected:
            row["exclusion"] = "eligible_after_cohort_quota"
    return {
        "run_id": RUN_ID, "source_models": {
            "inkling": "thinkingmachines/inkling-2-mini@PrimeIntellect",
            "qwen32b": "qwen/qwen3-32b@DeepInfra",
        },
        "source_revisions": None, "source_archive": str(TRACES), "source_archive_sha256": digest(TRACES.read_bytes()),
        "items_sha256": digest(ITEMS.read_bytes()), "tokenizer_sha256": digest(tokenizer_path.read_bytes()),
        "mask_tokenizer": "Qwen/Qwen3-32B/tokenizer.json",
        "reader_model": MODEL, "reader_provider": PROVIDER, "reader_revision": None,
        "route": "or_text_prefill", "temperature": 0, "seed": 0, "provider_fallbacks": False,
        "hidden_reasoning": False, "answer_cap": ANSWER_CAP, "answer_prompt": backends.ANSWER_PROMPT,
        "budgets": BUDGETS, "candidate_audit": candidates, "items": chosen,
    }


def request(key, prompt, prefix, cap):
    messages = [{"role": "user", "content": prompt}]
    if prefix:
        messages.append({"role": "assistant", "content": prefix})
    body = {
        "model": MODEL, "provider": {"order": [PROVIDER], "allow_fallbacks": False},
        "temperature": 0, "seed": 0, "reasoning": {"enabled": False},
        "max_tokens": cap, "messages": messages,
    }
    started = time.monotonic()
    res = backends._post(URL, body, {"Authorization": "Bearer " + key}, timeout=18, tries=1)
    choice = res["choices"][0]
    message = choice["message"]
    usage = res.get("usage") or {}
    generated = usage.get("completion_tokens")
    reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
    logged = {
        "id": res.get("id"), "model": res.get("model"), "provider": res.get("provider"),
        "max_tokens": cap, "finish_reason": choice.get("finish_reason"),
        "native_finish_reason": choice.get("native_finish_reason"), "usage": usage,
        "generated_tokens": generated, "reasoning_tokens": reasoning,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "text": message.get("content") or "",
    }
    valid = (
        logged["provider"] == PROVIDER
        and logged["model"] == MODEL
        and type(generated) is int and 0 <= generated <= cap
        and reasoning in (0, None) and not message.get("reasoning") and not message.get("reasoning_details")
        and logged["finish_reason"] in ("length", "stop")
    )
    return logged, valid


def run_cell(job, key):
    item, writer, arm, budget = job
    row = {name: item[name] for name in ("item_id", "hop_count", "remaining", "gold")}
    row.update(run_id=RUN_ID, writer=writer, arm=arm, budget=budget,
               continuation=None, answer=None, prediction=None)
    prefix = ""
    if writer is not None:
        source = item["writers"][writer]
        prefix = source["arms"][arm]["prefix"]
        row["source_key"] = source["source_key"]
    try:
        if budget:
            row["continuation"], valid = request(key, item["user_prompt"], prefix, budget)
            if not valid:
                row["status"] = "invalid_continuation_metadata"
                return row
            continuation = row["continuation"]["text"]
            row["continuation_option_cue"] = bool(OPTION_CUE.search(continuation))
            row["continuation_option_entities"] = [
                label for label, value in item["options"].items() if entity(value).search(continuation)
            ]
            row["continuation_mentions"] = [
                i for i, value in enumerate(item["chain"]) if entity(value).search(continuation)
            ]
            prefix += continuation
        row["answer"], valid = request(key, item["user_prompt"], prefix.rstrip() + backends.ANSWER_PROMPT, ANSWER_CAP)
        if not valid:
            row["status"] = "invalid_answer_metadata"
            return row
        row["prediction"] = score.parse("Answer:" + row["answer"]["text"])
        row["status"] = "ok" if row["prediction"] else "parse_fail"
    except (RuntimeError, ValueError, KeyError, IndexError) as error:
        row.update(status="request_failed", error=str(error)[:240])
    return row


def probe():
    key = backends._env("OPENROUTER_API_KEY")
    prompt = (
        "Continue the unfinished sentence. Repeat the uppercase codeword from the sentence "
        "as many times as possible, separated by spaces. Start with the codeword only."
    )
    jobs = [("ZEBRA", 3), ("TIGER", 64)]

    def one(job):
        codeword, cap = job
        prefix = f"I will repeat the codeword {codeword}. The repeated codewords are:"
        response, valid = request(key, prompt, prefix, cap)
        return {
            "prompt": prompt, "prefix": prefix, "codeword": codeword, "response": response,
            "passed": (valid and response["text"].lstrip().startswith(codeword)
                       and response["generated_tokens"] == cap and response["finish_reason"] == "length"),
        }

    with ThreadPoolExecutor(len(jobs)) as pool:
        rows = list(pool.map(one, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "gate.json").write_text(json.dumps(rows, indent=2) + "\n")
    if not all(row["passed"] for row in rows):
        raise ValueError("Prefill/cap gate did not pass")


def run(manifest, workers):
    key = backends._env("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("OPENROUTER_API_KEY is missing")
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    with path.open("x") as stream, ThreadPoolExecutor(workers) as pool:
        for item in manifest["items"]:
            jobs = [(item, writer, arm, budget) for writer in WRITERS
                    for arm in ARMS if arm != "empty" for budget in BUDGETS]
            jobs.extend((item, None, "empty", budget) for budget in BUDGETS)
            rows = list(pool.map(lambda job: run_cell(job, key), jobs))
            for row in rows:
                stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(rows[0]["item_id"], dict(Counter(row["status"] for row in rows)), flush=True)
            if any(row["status"] not in ("ok", "parse_fail") for row in rows):
                raise ValueError(f"Provider/cap failure on {rows[0]['item_id']}; raw rows saved in {path}")


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def paired_interval(values):
    if not values:
        return {"n": 0, "difference_pp": None, "interval_pp": None}
    rng = random.Random(20261206)
    draws = sorted(sum(rng.choices(values, k=len(values))) * 100 / len(values) for _ in range(5000))
    return {
        "n": len(values), "difference_pp": round(sum(values) * 100 / len(values), 2),
        "interval_pp": [round(draws[125], 2), round(draws[4874], 2)],
    }


def analyze(manifest, raw_path):
    raw = [json.loads(line) for line in raw_path.read_text().splitlines()] if raw_path.exists() else []
    rows = []
    for original in raw:
        row = {name: value for name, value in original.items() if name != "error"}
        row.setdefault("run_id", RUN_ID)
        for phase in ("continuation", "answer"):
            if row[phase] is not None:
                row[phase] = {name: value for name, value in row[phase].items()
                              if name not in ("text", "id")}
        rows.append(row)
    with (OUT / "rows.jsonl").open("w") as stream:
        for row in rows:
            stream.write(json.dumps(row) + "\n")

    public_manifest = {name: value for name, value in manifest.items() if name != "items"}
    public_manifest["items"] = []
    for item in manifest["items"]:
        record = {name: item[name] for name in ("item_id", "hop_count", "remaining", "gold")}
        record["prompt_sha256"] = digest(item["user_prompt"].encode())
        record["writers"] = {}
        for writer, source in item["writers"].items():
            arms = {}
            for arm, edited in source["arms"].items():
                attrs = {name: value for name, value in edited.items() if name != "prefix"}
                attrs["prefix_sha256"] = digest(edited["prefix"].encode())
                attrs["bytes"] = len(edited["prefix"].encode())
                arms[arm] = attrs
            record["writers"][writer] = dict(source, arms=arms)
        public_manifest["items"].append(record)
    write_json(OUT / "cohort.json", public_manifest)

    item_ids = [item["item_id"] for item in manifest["items"]]
    conditions = [(writer, arm, budget) for writer in WRITERS
                  for arm in ARMS if arm != "empty" for budget in BUDGETS]
    conditions.extend((None, "empty", budget) for budget in BUDGETS)
    by_condition = {}
    for row in rows:
        key = row["writer"], row["arm"], row["budget"]
        data = by_condition.setdefault(key, {})
        if key not in conditions or row["item_id"] not in item_ids or row["item_id"] in data:
            raise ValueError("Unexpected or duplicate condition and item")
        data[row["item_id"]] = row

    cells = []
    for condition in conditions:
        writer, arm, budget = condition
        data = list(by_condition.get(condition, {}).values())
        statuses = Counter(row["status"] for row in data)
        continuations = [row["continuation"] for row in data if row["continuation"]]
        answers = [row["answer"] for row in data if row["answer"]]
        cells.append({
            "writer": writer, "arm": arm, "budget": budget, "attempted": len(data),
            "missing": len(item_ids) - len(data), "statuses": statuses,
            "correct": sum(row["status"] == "ok" and row["prediction"] == row["gold"] for row in data),
            "continued_token_counts": [r["generated_tokens"] for r in continuations],
            "continuation_finishes": Counter(r["finish_reason"] for r in continuations),
            "answer_finishes": Counter(r["finish_reason"] for r in answers),
            "continuation_option_cues": sum(row.get("continuation_option_cue", False) for row in data),
            "continuation_gold_mentions": sum(
                row["gold"] in row.get("continuation_option_entities", []) for row in data
            ),
            "continuation_start_entity_mentions": sum(0 in row.get("continuation_mentions", []) for row in data),
        })

    def accuracy(condition, item_id):
        row = by_condition.get(condition, {}).get(item_id)
        if row is None or row["status"] != "ok":
            return None
        return int(row["prediction"] == row["gold"])

    def contrast(positive, negative):
        values = []
        for item_id in item_ids:
            left = [accuracy(condition, item_id) for condition in positive]
            right = [accuracy(condition, item_id) for condition in negative]
            if None not in left + right:
                values.append(sum(left) - sum(right))
        return paired_interval(values)

    stats = {"cells": cells, "paired": {}}
    paired = stats["paired"]
    for budget in BUDGETS:
        for arm in ARMS[:-1]:
            paired[f"inkling_minus_qwen_{arm}_{budget}"] = contrast(
                [("inkling", arm, budget)], [("qwen32b", arm, budget)]
            )
        for writer in WRITERS:
            for arm in ARMS[1:]:
                compare_writer = None if arm == "empty" else writer
                paired[f"{writer}_intact_minus_{arm}_{budget}"] = contrast(
                    [(writer, "intact", budget)], [(compare_writer, arm, budget)]
                )
    for writer in WRITERS:
        for arm in ARMS[:-1]:
            paired[f"{writer}_{arm}_budget_gain_minus_empty"] = contrast(
                [(writer, arm, 64), (None, "empty", 0)], [(writer, arm, 0), (None, "empty", 64)]
            )
    write_json(OUT / "summary.json", stats)
    return cells


def plot(cells):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {0: "#9ba9bb", 64: "#17646f"}
    labels = {"intact": "Intact", "tail25": "Tail 25%", "random25": "Random 25%", "empty": "Empty"}
    panels = [("inkling", "Inkling → Qwen"), ("qwen32b", "Qwen → Qwen"), (None, "No prefix → Qwen")]
    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(10, 3.6),
                             gridspec_kw={"width_ratios": [3, 3, 1.5]}, layout="constrained")
    for axis, (writer, title) in zip(axes, panels):
        conditions = [cell for cell in cells if cell["writer"] == writer]
        arms = list(dict.fromkeys(cell["arm"] for cell in conditions))
        for cell in conditions:
            arm, budget = cell["arm"], cell["budget"]
            correct, parsed = cell["correct"], cell["statuses"].get("ok", 0)
            if parsed:
                position = arms.index(arm) + (-0.17 if budget == 0 else 0.17)
                axis.bar(position, correct / parsed, width=0.3, color=colors[budget], zorder=3)
                axis.annotate(f"{correct}/{parsed}", (position, correct / parsed), xytext=(0, 4),
                              textcoords="offset points", ha="center", fontsize=8)
        axis.set(title=title, ylim=(0, 1.13),
                 xticks=range(len(arms)), xticklabels=[labels[arm] for arm in arms])
        axis.set_yticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
        axis.grid(axis="y", color="#dfe3e8", zorder=0)
        axis.spines[["right", "top"]].set_visible(False)
    axes[0].set_ylabel("Correct among parsed answers")
    fig.legend(handles=[plt.Line2D([], [], linewidth=7, color=color, label=f"{budget}-token budget")
                        for budget, color in colors.items()], loc="outside upper center", ncols=2, frameon=False)
    fig.savefig(OUT / "accuracy.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "probe", "run", "analyze"))
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--figure", action="store_true")
    parser.add_argument("--rows", type=Path, default=RUN / "rows.jsonl")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    RUN.mkdir(parents=True, exist_ok=True)
    manifest_path = RUN / "manifest.json"
    if args.action == "freeze":
        if args.tokenizer is None:
            parser.error("--tokenizer is required for freeze")
        write_json(manifest_path, freeze(args.tokenizer))
    elif args.action == "probe":
        probe()
    elif args.action == "analyze":
        cells = analyze(json.loads(manifest_path.read_text()), args.rows)
        if args.figure:
            plot(cells)
    else:
        gate = json.loads((OUT / "gate.json").read_text())
        if not gate or not all(row["passed"] for row in gate):
            raise ValueError("Prefill/cap gate has not passed")
        run(json.loads(manifest_path.read_text()), args.workers)


if __name__ == "__main__":
    main()
