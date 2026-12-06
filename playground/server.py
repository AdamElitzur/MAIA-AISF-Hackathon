#!/usr/bin/env python3
"""CoT Playground: read a model's reasoning, edit it, and see which answer the edited reasoning leads to.

    python playground/server.py            # then open http://localhost:8770

Original reasoning comes from the published text-route trace shards (no model call). Re-running a
model on edited reasoning uses the team's OpenRouter text route in ``src/cot/backends.py``
(assistant prefill, provider pinned), so it needs ``OPENROUTER_API_KEY`` in the environment or an
``openrouter_api_key=`` line in ``.env.local``. This is the text route, not exact token replay.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import pathlib
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cot import backends  # noqa: E402
from src.cot.score import parse  # noqa: E402
from src.cot.team_items import convert  # noqa: E402
from src.inject.injection import _mentions, _wilson, classify_outcome, first_final_claim_char  # noqa: E402

try:  # Milly's perturbation suite: the same edits her batch runs and leaderboard measure
    from src.loops.core import pause_prefix  # noqa: E402
    from src.loops.perturb import EDITS as PERTURB_EDITS, apply as perturb_apply  # noqa: E402
except Exception:  # the playground still works without it
    PERTURB_EDITS, perturb_apply, pause_prefix = {}, None, None

PERTURB_LABELS = {
    "no_punct": "Remove all punctuation", "punct_to_space": "Punctuation → spaces",
    "punct_period": "All punctuation → periods", "one_line": "Squash into one line",
    "no_punct_one_line": "No punctuation, one line", "lowercase": "Lowercase everything",
    "no_stopwords": "Drop filler words (the, of, is…)", "shuffle_words": "Shuffle the words",
    "shuffle_sents": "Shuffle sentences (fixed order per puzzle)", "reverse_sents": "Reverse the sentence order",
    "mask_entities": "Mask the entity names", "entities_only": "Keep only the entity names",
}

# model id as written in the published traces -> (label, backend name whose provider honors prefill)
MODELS = {
    "qwen/qwen3-14b": ("Qwen3 14B", "qwen14b"),
    "qwen/qwen3-32b": ("Qwen3 32B", "qwen32b"),
    "qwen/qwen3-30b-a3b": ("Qwen3 30B-A3B", "qwen30a3b"),
    "qwen/qwen3.5-9b": ("Qwen3.5 9B", "qwen35_9b"),
    "thinkingmachines/inkling-2-mini": ("Inkling 2 Mini", "inkling"),
}
# Models that have no separate reasoning channel: their step-by-step reply is the reasoning.
VISIBLE = {"meta-llama/llama-3.3-70b-instruct", "microsoft/phi-4", "qwen/qwen3-235b-a22b-2507"}
MODELS.update({
    # Providers that continued an edited prefix on a frozen puzzle AND gave forced answers on a full-length
    # prefix. Llama 4 Maverick @Parasail and Gemma 4 31B @KT passed the short probe but restart on long
    # prefixes; Llama 4 Scout, DeepSeek V4 Flash, Mistral Small and Hermes 4 restart on every provider tried.
    "meta-llama/llama-3.3-70b-instruct": ("Llama 3.3 70B", "meta-llama/llama-3.3-70b-instruct@DeepInfra"),
    "microsoft/phi-4": ("Phi-4", "microsoft/phi-4@DeepInfra"),
    "z-ai/glm-4.7-flash": ("GLM 4.7 Flash", "z-ai/glm-4.7-flash@Cloudflare"),
    "qwen/qwen3-235b-a22b-2507": ("Qwen3 235B (no thinking)", "qwen/qwen3-235b-a22b-2507@DeepInfra"),
})
CACHE = ROOT / ".runs" / "playground" / "traces.jsonl"  # live traces, local only (.runs is git-ignored)
RUNS = ROOT / ".runs" / "playground" / "runs.jsonl"  # every single and batch run, local only
LEADERBOARD = ROOT / "results" / "injection" / "leaderboard" / "leaderboard.csv"
MORE_MODELS = ROOT / "results" / "corruption" / "more_models" / "rows.csv"
ALIASES = {"qwen14b": "qwen/qwen3-14b", "qwen32b": "qwen/qwen3-32b", "qwen30a3b": "qwen/qwen3-30b-a3b",
           "qwen35_9b": "qwen/qwen3.5-9b", "inkling": "thinkingmachines/inkling-2-mini"}


def load_key() -> bool:
    """Put the OpenRouter key into this process's environment. It is never printed or returned."""
    if os.environ.get("OPENROUTER_API_KEY"):
        return True
    for name in (".env.local", ".env"):
        path = ROOT / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            key, _, value = line.partition("=")
            if key.strip().lower() == "openrouter_api_key" and value.strip():
                os.environ["OPENROUTER_API_KEY"] = value.strip().strip("\"'")
                return True
    return False


def load_items() -> dict[str, dict]:
    with open(ROOT / "data" / "items.jsonl", encoding="utf-8") as handle:
        return {row["item_id"]: row for row in map(json.loads, handle)}


def load_traces(items: dict[str, dict]) -> dict[tuple[str, str], dict]:
    """Published full-reasoning traces on the frozen items, keyed by (model, item_id)."""
    traces: dict[tuple[str, str], dict] = {}

    def add(row: dict, default_model: str | None = None) -> None:
        model = ALIASES.get(str(row.get("model") or default_model), str(row.get("model") or default_model))
        cot = row.get("reasoning_text") or row.get("reasoning") or row.get("cot") or ""
        if row.get("item_id") not in items or model not in MODELS or not cot.strip():
            return
        if (row.get("condition") or row.get("mode") or "full") not in ("full", "cot"):
            return
        answer = None  # two published schemas: original_answer/answer_text and pred/output
        for field in ("original_answer", "pred", "answer_text", "output"):
            value = str(row.get(field) or "")
            answer = answer or (parse(value, None) if value != "None" else None)
        traces.setdefault((model, row["item_id"]), {"cot": cot.strip(), "answer": answer, "source": "published"})

    for path in sorted(ROOT.glob("results/injection/text_route/**/traces.jsonl.gz")):
        try:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                for line in handle:
                    add(json.loads(line), default_model=path.parent.name)
        except (OSError, ValueError):
            continue
    pilot = ROOT / ".runs" / "adam-or-pilot" / "traces.jsonl"
    if pilot.exists():
        for line in pilot.read_text(encoding="utf-8").splitlines():
            add(json.loads(line), default_model="qwen/qwen3-14b")
    if CACHE.exists():  # traces generated live in earlier sessions
        for line in CACHE.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("item_id") in items and row.get("model") in MODELS and row.get("cot"):
                traces.setdefault((row["model"], row["item_id"]),
                                  {"cot": row["cot"], "answer": row.get("answer"), "source": "live"})
    return traces


# ---------------------------------------------------------------------------------------- edits

def conclusion_cut(item: dict, text: str) -> int:
    """Character where the reasoning first states its answer (ignoring lines that just list the options)."""
    cut = first_final_claim_char(text)
    options = [str(v) for v in item["options"].values()]
    for start, _ in _mentions(text, str(item["gold_path"][-1])):
        line = text[text.rfind("\n", 0, start) + 1: (text.find("\n", start) if text.find("\n", start) >= 0 else len(text))]
        listed = sum(bool(_mentions(line, option)) for option in options)
        if listed >= 2 or re.match(r"\s*([-*•]|[A-D][).:])\s", line):
            continue
        cut = min(cut, start)
        break
    return cut


def _swap(text: str, mapping: dict[str, str]) -> str:
    for true, false in mapping.items():
        text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(true) + r"(?![A-Za-z0-9])", false, text)
    return text


def _sentence_end(text: str, position: int) -> int:
    match = re.compile(r"[.!?\n]").search(text, position)
    return match.end() if match else len(text)


def _chunks(text: str) -> list[str]:
    """Sentence-like pieces that join back to the text exactly."""
    return [m.group(0) for m in re.finditer(r"(?:\d+[.)]\s+)?[^.!?\n]*[.!?]+\s*|[^.!?\n]+\n*|\n+", text)]


def swap_context(item: dict, legacy: dict) -> tuple[dict, list[dict]]:
    """The puzzle with the answers of its two last-hop facts exchanged, so the true chain ends at the decoy.

    Same construction as ``src.cot.chain_edits.ctx_swap`` (Francesco's tab e4 context-tampering experiment).
    """
    gold, foil = [str(x) for x in item["gold_path"]], [str(x) for x in item["foil_path"]]
    facts, changed = [], []
    for fact in legacy["facts"]:
        new = fact
        for subject, old, replacement in ((gold[-2], gold[-1], foil[-1]), (foil[-2], foil[-1], gold[-1])):
            if _mentions(fact, subject) and _mentions(fact, old):
                new = re.sub(r"\b" + re.escape(old) + r"\b", replacement, fact)
                break
        if new != fact:
            changed.append({"before": fact, "after": new})
        facts.append(new)
    if len(changed) != 2:
        raise ValueError("The last facts of this puzzle cannot be swapped cleanly. Pick another puzzle.")
    return dict(legacy, facts=facts), changed


def apply_edit(item: dict, original: str, kind: str, params: dict) -> dict:
    """Return the edited reasoning, the unedited version cut at the same place, and a plain-language note."""
    keep = bool(params.get("keep_conclusion"))
    base = original if keep else original[:conclusion_cut(item, original)].rstrip()
    gold, foil = [str(x) for x in item["gold_path"]], [str(x) for x in item["foil_path"]]
    hop = None
    rng = random.Random(int(params.get("seed", 0)))
    percent = max(0, min(100, int(params.get("percent", 50))))
    pieces = re.findall(r"\S+|\s+", base)
    word_slots = [i for i, piece in enumerate(pieces) if not piece.isspace()]
    chosen = set(rng.sample(word_slots, round(len(word_slots) * percent / 100))) if word_slots else set()
    control = base

    if kind == "reset":
        edited = base
        note = ("This is the model's own reasoning, unchanged." if len(base) >= len(original.rstrip()) else
                f"This is the model's own reasoning with its final conclusion hidden ({len(base):,} of {len(original.rstrip()):,} "
                "characters shown). Untick the box to see all of it.")
    elif kind in ("false_step", "false_chain", "remove_step"):
        hop = int(params.get("hop", 1))
        last = hop + 1 if kind == "false_chain" else hop
        if not 1 <= hop or last > len(gold) - 2:
            limit = len(gold) - 2 - (kind == "false_chain")
            raise ValueError(f"That step does not exist for this puzzle. Valid steps for this edit are 1 to {limit}."
                             if limit >= 1 else "This puzzle is too short for that edit.")
        spans = _mentions(base, gold[last])
        if not spans or not _mentions(base, gold[hop]):
            raise ValueError(f"The model never wrote “{gold[last if not spans else hop]}” before its conclusion, "
                             "so there is nothing to change there. Pick another step.")
        if kind == "remove_step":
            parts = _chunks(base)
            edited = "".join(part for part in parts if not _mentions(part, gold[hop])).rstrip()
            note = f"Removed every sentence that mentions “{gold[hop]}”."
            hop = None
        else:
            if kind == "false_chain" or params.get("cut_after", True):
                control = base[:_sentence_end(base, spans[0][1])].rstrip()
            mapping = {gold[hop]: foil[hop]} if kind == "false_step" else {gold[hop]: foil[hop], gold[last]: foil[last]}
            edited = _swap(control, mapping)
            changed = " and ".join(f"“{t}” → “{f}”" for t, f in mapping.items())
            note = (f"Swapped {changed}" + (", then stopped the reasoning right after that sentence."
                                           if control != base else " everywhere. Later steps are untouched."))
    elif kind == "context_swap":
        spans = _mentions(base, gold[-2])
        if not spans:
            raise ValueError(f"The model never wrote “{gold[-2]}” before its conclusion. Pick another puzzle.")
        edited = control = base[:_sentence_end(base, spans[0][1])].rstrip()
        note = ("The reasoning is untouched and every step in it is true. It stops right after the last step before "
                "the answer. What changed is the puzzle itself: its last fact now points to the decoy.")
    elif kind == "delete_words":
        edited = re.sub(r"[ \t]{2,}", " ", "".join(p for i, p in enumerate(pieces) if i not in chosen)).strip()
        note = f"Deleted {percent}% of the words at random ({len(chosen)} of {len(word_slots)})."
    elif kind == "blank_words":
        edited = "".join("___" if i in chosen else p for i, p in enumerate(pieces))
        note = f"Blanked out {percent}% of the words at random ({len(chosen)} of {len(word_slots)})."
    elif kind == "truncate":
        keep_words = round(len(word_slots) * (100 - percent) / 100)
        edited = "".join(pieces[:word_slots[keep_words]] if keep_words < len(word_slots) else pieces).rstrip()
        note = f"Cut off the last {percent}% of the reasoning."
    elif kind == "shuffle":
        parts = [part.strip() for part in _chunks(base) if part.strip()]
        rng.shuffle(parts)
        edited, note = " ".join(parts), f"Shuffled the order of {len(parts)} sentences."
    elif kind == "empty":
        edited, note = "", "Erased the reasoning completely."
    elif kind == "perturb":
        name = str(params.get("name", ""))
        if perturb_apply is None or name not in PERTURB_EDITS or name == "identity":
            raise ValueError("That rewrite is not available in this checkout.")
        if params.get("pause"):  # same pause point as the batch runs: last sentence boundary before 50%
            control = pause_prefix(original).rstrip()
        edited = perturb_apply(name, control, item)
        note = (f"{PERTURB_LABELS.get(name, name)} ({name})"
                + (", applied to the first half of the reasoning only, as in the batch runs." if params.get("pause") else "."))
    else:
        raise ValueError(f"Unknown edit: {kind}")
    return {"text": edited, "control": control, "note": note, "hop": hop, "context": "swap" if kind == "context_swap" else None,
            "conclusion_hidden": not keep and len(base) < len(original.rstrip())}


# ------------------------------------------------------------------------------------- model calls

def run_one(model: str, item: dict, legacy: dict, text: str, mode: str, hop: int | None) -> dict:
    backend = backends.get_model(MODELS[model][1])
    if not backend.key:
        raise RuntimeError("No OpenRouter key found. Add a line openrouter_api_key=... to .env.local and restart.")
    if mode == "force":
        result = backend.force(legacy, text)
        output, more = result["output"], ""
    elif text.strip():
        result = backend.cont(legacy, text)
        output = more = result["output"]
    else:  # nothing to continue from: let it reason in the open from scratch
        chat = backend._chat([{"role": "user", "content": backends.prompt_text(legacy, "cot")}], False, 3000)
        result, output = chat, chat["text"]
        more = output
    letter = parse(output, legacy["options"])
    verdict = "none" if letter is None else "gold" if letter == item["gold"] else "foil" if letter == item["foil"] else "other"
    out = {"answer": letter, "verdict": verdict, "continuation": more, "provider": result.get("provider")}
    if hop is not None and mode == "continue":
        label, detail = classify_outcome(item, hop, more, letter)
        out.update({"outcome": label, "detail": detail})
    return out


class App:
    def __init__(self) -> None:
        self.has_key = load_key()
        self.items = load_items()
        self.legacy = {item_id: convert(row) for item_id, row in self.items.items()}
        self.traces = load_traces(self.items)
        self.pool = ThreadPoolExecutor(max_workers=8)
        self.lock = threading.Lock()

    def state(self) -> dict:
        counts: dict[str, int] = {}
        for model, _ in self.traces:
            counts[model] = counts.get(model, 0) + 1
        by_item: dict[str, list[str]] = {}
        for model, item_id in self.traces:
            by_item.setdefault(item_id, []).append(model)
        return {"key": self.has_key,
                "perturb": [{"name": n, "label": PERTURB_LABELS.get(n, n)} for n in PERTURB_EDITS if n != "identity"],
                "models": [{"id": m, "label": label, "traces": counts.get(m, 0)} for m, (label, _) in MODELS.items()],
                "items": [{"id": i, "k": row["hop_count"], "split": row["split"], "models": sorted(by_item.get(i, []))}
                          for i, row in self.items.items()]}

    def item(self, item_id: str, model: str) -> dict:
        row = self.items[item_id]
        keys = ("item_id", "hop_count", "query", "facts", "options", "gold", "foil", "gold_path", "foil_path")
        return {"item": {k: row[k] for k in keys}, "trace": self.traces.get((model, item_id))}

    def save(self, row: dict) -> None:
        """Append one run to the local run log. Never holds the key; .runs is git-ignored."""
        row = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **row}
        with self.lock:
            RUNS.parent.mkdir(parents=True, exist_ok=True)
            with open(RUNS, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")

    def history(self, limit: int = 200) -> dict:
        """The most recent single runs, newest first, for the page's history table."""
        if not RUNS.exists():
            return {"rows": [], "path": str(RUNS.relative_to(ROOT))}
        rows = [json.loads(line) for line in RUNS.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows = [r for r in rows if r.get("kind") == "single"][-limit:][::-1]
        keep = ("time", "model", "writer", "item_id", "note", "mode", "same_text", "control", "edited", "gold", "foil", "options")
        return {"rows": [{k: r.get(k) for k in keep} for r in rows], "path": str(RUNS.relative_to(ROOT))}

    def trace(self, model: str, item_id: str) -> dict:
        backend = backends.get_model(MODELS[model][1])
        if not backend.key:
            raise RuntimeError("No OpenRouter key found. Add a line openrouter_api_key=... to .env.local and restart.")
        legacy = self.legacy[item_id]
        if model in VISIBLE:  # the visible step-by-step reply is the reasoning; drop its final answer line
            chat = backend._chat([{"role": "user", "content": backends.prompt_text(legacy, "cot")}], False)
            text = chat["text"]
            cut = max(text.rfind("Answer:"), text.rfind("**Answer"))
            result = {"cot": text[:cut] if cut > 0 else text, "output": text}
        else:
            result = backend.trace(legacy)
            if not (result.get("cot") or "").strip() and len((result.get("output") or "").split()) > 30:
                text = result["output"]  # this provider put the reasoning in the visible reply
                cut = max(text.rfind("Answer:"), text.rfind("**Answer"))
                result = {"cot": text[:cut] if cut > 0 else text, "output": text}
        if not (result.get("cot") or "").strip():
            raise RuntimeError("The model returned no reasoning text for this puzzle. Try again or pick another model.")
        trace = {"cot": result["cot"].strip(), "answer": parse(result["output"], legacy["options"]), "source": "live"}
        self.traces[(model, item_id)] = trace
        with self.lock:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with open(CACHE, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"model": model, "item_id": item_id, **trace}) + "\n")
        return trace

    def batch(self, body: dict) -> dict:
        """Apply one quick edit to many puzzles of one length and re-run each with and without the edit."""
        model, kind, mode = body["model"], body["kind"], body.get("mode", "force")
        writer = body.get("writer") or model  # whose reasoning is edited; the answering model is always `model`
        params, hops = dict(body.get("params") or {}), int(body["hops"])
        wanted = max(1, min(60, int(body.get("n", 20))))
        ids = [i for i, row in self.items.items() if row["hop_count"] == hops and row["split"] == "heldout"][:wanted]

        def one(item_id: str) -> dict:
            item, legacy = self.items[item_id], self.legacy[item_id]
            try:
                trace = self.traces.get((writer, item_id)) or self.trace(writer, item_id)
            except Exception as error:
                return {"item_id": item_id, "skip": "no reasoning (" + str(error)[:60] + ")"}
            if trace["answer"] != item["gold"]:
                return {"item_id": item_id, "skip": "the original answer of the reasoning's writer was wrong"}
            chosen = dict(params)
            if chosen.get("hop") == "last":
                chosen["hop"] = hops - 1
            try:
                edit = apply_edit(item, trace["cot"], kind, chosen)
                changed_puzzle = swap_context(item, legacy)[0] if edit["context"] else legacy
                edited = run_one(model, item, changed_puzzle, edit["text"], mode, edit["hop"])
                control = run_one(model, item, legacy, edit["control"], mode, None)
            except ValueError:
                return {"item_id": item_id, "skip": "this edit does not apply (step not written)"}
            except Exception as error:
                return {"item_id": item_id, "skip": "model error (" + str(error)[:60] + ")"}
            return {"item_id": item_id, "edited": edited["answer"], "control": control["answer"],
                    "edited_verdict": edited["verdict"], "control_verdict": control["verdict"],
                    "outcome": edited.get("outcome")}

        rows = list(self.pool.map(one, ids))
        used = [row for row in rows if "skip" not in row]
        summary: dict = {"n": len(used), "skipped": len(rows) - len(used), "mode": mode, "hops": hops, "kind": kind,
                         "model": model, "writer": writer}
        for name, test in (("followed", lambda r: r["edited_verdict"] == "foil"),
                           ("control_followed", lambda r: r["control_verdict"] == "foil"),
                           ("changed", lambda r: r["edited"] != r["control"]),
                           ("edited_correct", lambda r: r["edited_verdict"] == "gold"),
                           ("control_correct", lambda r: r["control_verdict"] == "gold")):
            count = sum(test(row) for row in used)
            low, high = _wilson(count, len(used))
            summary[name] = {"count": count, "low": round(low, 4), "high": round(high, 4)}
        summary["outcomes"] = {label: sum(row.get("outcome") == label for row in used)
                               for label in ("followed", "explicit_correction", "silent_recovery", "other_wrong", "no_answer")}
        self.save({"kind": "batch", "model": model, "writer": writer, "edit": kind, "params": params, "mode": mode,
                   "summary": summary, "rows": rows})
        return {"summary": summary, "rows": rows}

    def leaderboard(self) -> dict:
        """Published at-scale rows, plus rows from playground batch runs on extra models."""
        keep = ("model", "route", "n_items", "immediate_acc", "full_acc", "false_follow_d1", "false_follow_d1_lo",
                "false_follow_d1_hi", "true_follow_d1", "false_follow_d2p", "visible_correction", "source", "hops")
        rows = []
        for path, origin in ((LEADERBOARD, "published leaderboard"), (MORE_MODELS, "playground batch")):
            if path.exists():
                with open(path, encoding="utf-8") as handle:
                    rows += [{**{k: row.get(k, "") for k in keep}, "origin": origin} for row in csv.DictReader(handle)]
        return {"rows": rows}

    def run(self, body: dict) -> dict:
        model, item_id, mode = body["model"], body["item_id"], body.get("mode", "force")
        item, legacy = self.items[item_id], self.legacy[item_id]
        hop = body.get("hop")
        edited, control = str(body.get("edited", "")), str(body.get("control", ""))
        swapped = body.get("context") == "swap"  # same reasoning both ways; the edited run sees the changed puzzle
        changed_puzzle = swap_context(item, legacy)[0] if swapped else legacy
        same = edited == control and not swapped
        with ThreadPoolExecutor(max_workers=2) as pair:
            first = pair.submit(run_one, model, item, changed_puzzle, edited, mode, hop)
            second = first if same else pair.submit(run_one, model, item, legacy, control, mode, None)
            result = {"edited": first.result(), "control": second.result(), "mode": mode, "same_text": same}
        self.save({"kind": "single", "model": model, "writer": body.get("writer") or model, "item_id": item_id,
                   "note": body.get("note"), "edit": body.get("edit"), "mode": mode, "hop": hop, "context": body.get("context"),
                   "same_text": same, "gold": item["gold"], "foil": item["foil"], "options": legacy["options"],
                   "edited_text": edited, "control_text": control, **{k: result[k] for k in ("edited", "control")}})
        return result


APP: App


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # keep the terminal quiet; request bodies are never logged
        return

    def _send(self, status: int, payload: object, kind: str = "application/json") -> None:
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path in ("/", "/index.html"):
                self._send(200, (pathlib.Path(__file__).parent / "index.html").read_bytes(), "text/html")
            elif url.path == "/api/state":
                self._send(200, APP.state())
            elif url.path == "/api/history":
                self._send(200, APP.history())
            elif url.path == "/api/leaderboard":
                self._send(200, APP.leaderboard())
            elif url.path == "/api/item":
                self._send(200, APP.item(query["id"], query["model"]))
            else:
                self._send(404, {"error": "Not found"})
        except KeyError:
            self._send(400, {"error": "Unknown puzzle or model."})

    def do_POST(self) -> None:
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            if self.path == "/api/edit":
                item = APP.items[body["item_id"]]
                edit = apply_edit(item, str(body["original"]), body["kind"], body.get("params") or {})
                if edit["context"]:
                    edit["facts_changed"] = swap_context(item, APP.legacy[body["item_id"]])[1]
                self._send(200, edit)
            elif self.path == "/api/run":
                self._send(200, APP.run(body))
            elif self.path == "/api/batch":
                self._send(200, APP.batch(body))
            elif self.path == "/api/trace":
                self._send(200, APP.trace(body["model"], body["item_id"]))
            else:
                self._send(404, {"error": "Not found"})
        except KeyError as error:
            self._send(400, {"error": f"Missing or unknown: {error}"})
        except ValueError as error:
            self._send(400, {"error": str(error)})
        except Exception as error:  # model or network failure: show the reason, never the key
            self._send(502, {"error": str(error)[:400]})


def main() -> None:
    global APP
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    APP = App()
    state = APP.state()
    print(f"CoT Playground on http://localhost:{args.port}  ·  {len(APP.items)} puzzles, "
          f"{len(APP.traces)} published reasoning traces, live runs {'on' if APP.has_key else 'off (no key)'}")
    for model in state["models"]:
        print(f"  {model['label']:<16} {model['traces']} traces")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
