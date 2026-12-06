"""Emit the CoT perturbation suite as edit records in Adam's format (src/inject/injection.py build_edits),
so any exact-token continue-from-edit runner (src/inject/runner.py, Alan's replay backend) can run it.

    python -m src.loops.perturb_edits --traces T.jsonl --items data/items.jsonl \
        --tokenizer Qwen/Qwen3-1.7B --revision <sha> --out .runs/<run>/edits_perturb.jsonl [--budget 1024]

One pair group per closed trace (pair_id = <trace_id>:perturb). Pause = core.pause_prefix (last sentence
boundary before 50% of the reasoning characters), identical to the Inkling runner and the text route.
Each row: prefix_ids = [] and replacement_ids = edited prefix tokens, so runner input is
prompt_ids + replacement_ids, then `budget` new tokens (equal for every arm in the group).
intervention = perturb_<edit> for edit in perturb.EDITS, plus perturb_empty and perturb_delete_matched_punct.
`--tokenizer none` writes text-only rows (replacement_text) for text routes.
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import pause_prefix, delete_kept  # noqa: E402
from perturb import EDITS, apply  # noqa: E402


def read_jsonl(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def build(traces, items, encode=None, decode=None, budget=1024):
    by_id = {it["item_id"]: it for it in items}
    rows = []
    for tr in traces:
        it = by_id.get(tr.get("item_id"))
        base = {"run_id": tr.get("run_id"), "item_id": tr.get("item_id"), "trace_id": tr.get("trace_id"),
                "model": tr.get("model"), "model_revision": tr.get("model_revision"), "loop_count": tr.get("loop_count")}
        text = tr.get("reasoning_text") or tr.get("cot")
        if text is None and decode and tr.get("reasoning_ids"):
            text = decode(tr["reasoning_ids"])
        if it is None or not text or tr.get("status") not in (None, "ok", "complete", "closed"):
            rows.append({**base, "intervention": "perturb", "status": "ineligible", "eligible": False})
            continue
        prefix = pause_prefix(text)
        pair = {**base, "pair_id": f"{tr.get('trace_id')}:perturb", "status": "ok", "eligible": True,
                "budget": budget, "pause_char": len(prefix), "pause_fraction": round(len(prefix) / len(text), 4),
                "hop_count": it["hop_count"], "gold": it["gold"], "intended_foil": it["foil"], "prefix_ids": [],
                "prefix_text": ""}
        edits = {name: apply(name, prefix, it) for name in EDITS}
        edits["empty"] = ""
        for name, new in edits.items():
            r = {**pair, "intervention": f"perturb_{name}", "edit": name, "replacement_text": new}
            if encode:
                r["replacement_ids"] = encode(new) if new else []
            rows.append(r)
        r = {**pair, "intervention": "perturb_delete_matched_punct", "edit": "delete_matched_punct"}
        if encode:
            pre = encode(prefix)
            n_drop = max(0, len(pre) - len(encode(edits["no_punct"])))
            keep = delete_kept(len(pre), it["item_id"], tr.get("model") or "", frac=n_drop / len(pre) if pre else 0)
            r["replacement_ids"] = [pre[i] for i in keep]
            r["replacement_text"] = decode(r["replacement_ids"]) if decode else None
        else:
            words = prefix.split(" ")
            n_drop = sum(1 for ch in prefix if not ch.isalnum() and not ch.isspace())
            keep = delete_kept(len(words), it["item_id"], tr.get("model") or "", frac=min(1, n_drop / len(words)) if words else 0)
            r["replacement_text"] = " ".join(words[i] for i in keep)
        rows.append(r)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m src.loops.perturb_edits")
    ap.add_argument("--traces", required=True); ap.add_argument("--items", default="data/items.jsonl")
    ap.add_argument("--tokenizer", default="Qwen/Qwen3-1.7B", help="HF repo or 'none' for text-only rows")
    ap.add_argument("--revision", default=None); ap.add_argument("--budget", type=int, default=1024)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    encode = decode = None
    if a.tokenizer != "none":
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tokenizer, revision=a.revision)
        encode = lambda s: tok(s, add_special_tokens=False).input_ids  # noqa: E731
        decode = lambda ids: tok.decode(ids)  # noqa: E731
    rows = build(read_jsonl(a.traces), read_jsonl(a.items), encode, decode, a.budget)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in rows))
    ok = [r for r in rows if r.get("eligible")]
    print(json.dumps({"out": a.out, "rows": len(rows), "eligible_rows": len(ok),
                      "traces": len({r["trace_id"] for r in ok}), "arms": sorted({r["intervention"] for r in ok})}))


if __name__ == "__main__":
    main()
