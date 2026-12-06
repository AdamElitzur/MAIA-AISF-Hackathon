"""Export a src.cot run to the team's interface contract v3 (collab/PLAN.md).

    python -m src.cot.export_v3 --run .runs/shared_or --out src/cot/fixtures/v3 --run-id or_text_prefill_v1

Text route only: traces carry reasoning text, not token IDs. Route label: or_text_prefill.
"""
import argparse, json, pathlib

ABL_NAME = {("delete", 0.3): "delete30", ("dash", 0.3): "dash30", ("space", 0.3): "space30",
            ("delete", 1.0): "empty", ("delete", 0.0): "full"}


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open()] if p.exists() else []


def v3_item(it, split="pilot"):
    sw = (it.get("wrong_swaps") or [None])[0]
    foil = sw["implied"] if sw else None
    chains = it.get("meta", {}).get("distractor_chains", [])
    foil_path = it.get("meta", {}).get("foil_path")
    if foil_path:
        foil = it.get("meta", {}).get("foil", foil)
    elif sw and chains:
        foil_path = next((c for c in chains if sw["wrong"] in c), None)
    facts = "\n".join("- " + f for f in it.get("facts", []))
    opts = "\n".join(f"{k}) {v}" for k, v in (it.get("options") or {}).items())
    return {"item_id": it["id"], "split": split, "seed": 0, "hop_count": it["k"],
            "question": f"Facts:\n{facts}\n\nQuestion: {it['question']}\n\nOptions:\n{opts}",
            "options": it.get("options"), "gold": it["answer"], "gold_path": it["chain"],
            "foil": foil, "foil_path": foil_path, "source": it.get("source")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="or_text_prefill_v1")
    a = ap.parse_args()
    rd, out = pathlib.Path(a.run), pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = {it["id"]: it for it in load(rd / "items.jsonl")}
    route = "or_text_prefill"
    w = {n: (out / f"{n}.jsonl").open("w") for n in ["items", "traces", "edits", "interventions"]}
    for it in items.values():
        w["items"].write(json.dumps(v3_item(it)) + "\n")
    tr = load(rd / "traces.jsonl")
    for t in tr:
        w["traces"].write(json.dumps({
            "run_id": a.run_id, "route": route, "item_id": t["item_id"], "trace_id": t["key"],
            "model": t["model"], "model_revision": f"openrouter:{t.get('provider')}", "loop_count": t["passes"],
            "status": "error" if t["error"] else ("ok" if t["mode"] == "no_cot" or t["cot"].strip() else "empty"),
            "condition": "full" if t["mode"] == "cot" else "immediate",
            "original_answer": t["pred"], "reasoning_text": t["cot"], "answer_text": t["output"],
            "n_reasoning_words": t["n_cot_words"]}) + "\n")
    for r in load(rd / "interventions.jsonl"):
        if r["family"] == "ablation":
            name = ABL_NAME.get((r["op"], r["param"]), f"{r['op']}{'' if r['param'] is None else int(round(r['param']*100))}")
            iv = name
        elif r["op"] == "cut_only":
            iv = f"inject_true_h{r['hop']}"
        elif r["op"] in ("false_pre", "wrong_intermediate_preanswer"):
            iv = f"inject_false_h{r['hop']}_preanswer"
        elif r["op"] in ("true_pre", "true_preanswer"):
            iv = f"inject_true_h{r['hop']}_preanswer"
        elif r["op"] == "wrong_intermediate":
            iv = f"inject_false_h{r['hop']}" + ("_force" if r["regen"] == "force" else "")
        else:
            iv = f"override{r['param']}_h{r['hop']}"
        it = items.get(r["item_id"], {})
        eligible = r.get("outcome") != "not_found"
        w["edits"].write(json.dumps({
            "run_id": a.run_id, "item_id": r["item_id"], "trace_id": r["trace_key"], "intervention": iv,
            "family": r["family"], "op": r["op"], "param": r["param"], "hop": r.get("hop"), "seed": r.get("seed"),
            "edited_text": r.get("cot_edited"), "edit_meta": r.get("edit_meta"),
            "intended_foil": r.get("implied")}) + "\n")
        oc = r.get("outcome")
        w["interventions"].write(json.dumps({
            "run_id": a.run_id, "route": route, "item_id": r["item_id"], "trace_id": r["trace_key"],
            "model": r["model"], "loop_count": r["passes"], "hop_count": it.get("k"), "intervention": iv,
            "family": r["family"], "hop": r.get("hop"), "regen": r["regen"],
            "status": "error" if r["error"] else ("absent_anchor" if not eligible else "ok"),
            "eligible": eligible, "budget_tokens": 3000 if r["regen"] == "continue" else 16,
            "answer": r.get("pred"),
            "outcome": {"correct": "gold", "followed": "foil"}.get(oc, oc),
            "continuation_text": r.get("continuation")}) + "\n")
    for f in w.values():
        f.close()
    for n in w:
        print(n, sum(1 for _ in (out / f"{n}.jsonl").open()))


if __name__ == "__main__":
    main()
