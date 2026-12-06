"""Import the team's published full-reasoning traces (results/injection/text_route/**/traces.jsonl.gz).

Runs reuse them when "reuse saved traces" is on, so the trace step costs nothing on those puzzles. They were
produced on the same text route with the same prompt (src/cot/team_items.convert checks the prompt byte for
byte), with the providers recorded in each shard. Models outside the cotbench registry are stored under
their OpenRouter id, so a custom model spec with that id finds them too.
"""
from __future__ import annotations

import gzip
import hashlib
import json

from . import data
from .config import ROOT
from .models import ALIASES
from .scoring import parse_answer

SHORT = {"qwen14b": "qwen14b", "qwen32b": "qwen32b", "qwen30a3b": "qwen30a3b", "qwen35_9b": "qwen35_9b",
         "inkling": "inkling"}


def _files():
    # Only the canonical text-route shards (as the playground does): extension shards may use other prompts.
    return sorted(ROOT.glob("results/injection/text_route/**/traces.jsonl.gz"))


def _signature(files) -> str:
    h = hashlib.sha1()
    for f in files:
        st = f.stat()
        h.update(f"{f.relative_to(ROOT)}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()


def _model_key(raw: str | None) -> str | None:
    if not raw:
        return None
    raw = str(raw)
    return ALIASES.get(raw) or SHORT.get(raw) or (raw if "/" in raw else None)


def import_published(store, force: bool = False) -> dict:
    """Load every published full trace on the frozen items. Cheap no-op when nothing changed."""
    files = _files()
    sig = _signature(files)
    if not force and store.meta("published_traces_sig") == sig:
        return {"skipped": True, "files": len(files)}
    items = data.index("frozen")
    rows, seen = [], set()
    for path in files:
        try:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                lines = handle.readlines()
        except (OSError, EOFError):
            continue
        default_model = path.parent.name if path.parent.name != "shards" else None
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            item = items.get(r.get("item_id"))
            if item is None:
                continue
            if (r.get("condition") or r.get("mode") or "full") not in ("full", "cot") or r.get("status") == "error":
                continue
            cot = (r.get("reasoning_text") or r.get("reasoning") or r.get("cot") or "").strip()
            model = _model_key(r.get("model") or default_model)
            if not cot or not model or (model, item["id"]) in seen:
                continue
            letter = None
            for field in ("original_answer", "pred", "answer_text", "output"):
                value = r.get(field)
                if value not in (None, "", "None"):
                    letter = parse_answer(str(value), item["options"])
                    if letter:
                        break
            seen.add((model, item["id"]))
            rows.append((model, item["id"], "published",
                         {"cot": cot, "letter": letter, "correct": letter == item["gold"], "finish": r.get("finish"),
                          "file": str(path.relative_to(ROOT)), "provider": r.get("provider")}))
    store.put_traces(rows)
    store.meta("published_traces_sig", sig)
    return {"skipped": False, "files": len(files), "traces": len(rows)}
