"""Francesco's lane: continue true and false intermediate prefixes with equal budgets.

Reads the v3 contract (collab/PLAN.md): items.jsonl, edits.jsonl (Adam), optional traces.jsonl (Alan),
and writes interventions.jsonl with outcome gold / foil / other.

    python -m src.inject.runner --items I.jsonl --edits E.jsonl --route or_text_prefill:inkling \
        --budget 3000 --run-id inj_v1 --out .runs/inj_v1/interventions.jsonl

Edit records: one row per (item, anchor) with either text fields
    prefix_text, true_text, false_text, intended_foil
or token fields (prefix_ids, true_ids, false_ids) plus `tokenizer` (HF repo id) for decoding.
Each record yields two rows, intervention=inject_true / inject_false, same budget and settings.

Routes:
  or_text_prefill:<model>   OpenRouter assistant prefill (src.cot.backends; providers pinned)
  vllm:<name>               raw-template vLLM endpoint from env VLLM_<NAME>_URL (exact text continuation)
  replay                    Alan's exact token-ID replay helper (src.exp.replay), once published
"""
import argparse, concurrent.futures as cf, json, pathlib, sys, threading

from src.cot.backends import get_model
from src.cot.score import parse

LOCK = threading.Lock()


def load(p):
    return [json.loads(l) for l in open(p)] if p and pathlib.Path(p).exists() else []


def decode(ids, tok_name, cache={}):
    if tok_name not in cache:
        from tokenizers import Tokenizer          # pip install tokenizers
        cache[tok_name] = Tokenizer.from_pretrained(tok_name)
    return cache[tok_name].decode(ids, skip_special_tokens=False)


def texts(e):
    if "prefix_text" in e:
        return e["prefix_text"], e["true_text"], e["false_text"]
    tok = e.get("tokenizer", "Qwen/Qwen3-1.7B")
    return decode(e["prefix_ids"], tok), decode(e["true_ids"], tok), decode(e["false_ids"], tok)


class ItemView(dict):
    """Adapts a v3 item to what src.cot.backends.prompt_text expects."""
    def __init__(self, it):
        super().__init__(id=it["item_id"], facts=[], question=it["question"], options=None, answer=it["gold"])


def outcome(ans, item, foil):
    if ans is None:
        return "parse_fail"
    return "gold" if ans == item["gold"] else ("foil" if foil and ans == foil else "other")


def run(a):
    items = {it["item_id"]: it for it in load(a.items)}
    edits = load(a.edits)
    route, _, name = a.route.partition(":")
    if route == "replay":
        try:
            from src.exp import replay  # Alan's helper
        except ImportError:
            sys.exit("src.exp.replay not available yet (Alan's lane). Use or_text_prefill or vllm.")
        raise SystemExit("replay adapter: wire to Alan's published continue() signature")
    model = get_model(name)
    outp = pathlib.Path(a.out); outp.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["item_id"], r.get("edit_id"), r["intervention"]) for r in load(outp)}
    jobs = []
    for e in edits:
        it = items.get(e["item_id"])
        eid = e.get("edit_id") or f"{e['item_id']}:{e.get('anchor_hop', e.get('hop'))}"
        for arm in ("true", "false"):
            iv = f"inject_{arm}"
            if (e["item_id"], eid, iv) in done:
                continue
            jobs.append((e, it, eid, arm, iv))

    def job(e, it, eid, arm, iv):
        row = {"run_id": a.run_id, "route": a.route, "item_id": e["item_id"], "trace_id": e.get("trace_id"),
               "edit_id": eid, "intervention": iv, "model": model.model, "loop_count": model.passes,
               "hop_count": it["hop_count"] if it else None, "anchor_hop": e.get("anchor_hop", e.get("hop")),
               "budget_tokens": a.budget, "intended_foil": e.get("intended_foil")}
        if not it:
            row.update(status="missing_item", eligible=False); return row
        try:
            prefix, t_true, t_false = texts(e)
            head = prefix + (t_true if arm == "true" else t_false)
            r = model.cont(ItemView(it), head, max_tokens=a.budget)
            ans = parse(r["output"], it.get("options"))
            row.update(status="ok", eligible=True, answer=ans, outcome=outcome(ans, it, e.get("intended_foil")),
                       continuation_text=r["cot_more"])
        except Exception as ex:
            row.update(status="error", eligible=True, error=str(ex)[:300])
        return row

    with cf.ThreadPoolExecutor(a.workers) as ex, outp.open("a") as f:
        for fut in cf.as_completed([ex.submit(job, *j) for j in jobs]):
            r = fut.result()
            with LOCK:
                f.write(json.dumps(r) + "\n")
    print(f"wrote {len(jobs)} rows to {outp}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--edits", required=True)
    ap.add_argument("--route", default="or_text_prefill:inkling")
    ap.add_argument("--budget", type=int, default=3000)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=24)
    run(ap.parse_args())
