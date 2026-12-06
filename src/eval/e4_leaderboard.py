"""Leaderboard rows for tab A's CoT reliance leaderboard, from tab e4 runs (text route, Adam frozen k=5-8).

    python -m src.eval.e4_leaderboard --models qwen14b qwen30a3b qwen35_9b --out results/injection/text_route/e4_scale/leaderboard_rows.csv
Reads .runs/e4_scale_<m> (traces, interventions) and .runs/e4_abl_<m> (ablation forced readouts).
"""
import argparse, json, pathlib
from .plot_e4 import clean_cut, last_ent, load
from .scale_bridge import wilson

PROV = {"qwen/qwen3-14b": "DeepInfra", "qwen/qwen3-30b-a3b": "DeepInfra", "qwen/qwen3.5-9b": "PrimeIntellect"}


def rate(x, n):
    lo, hi = wilson(x, n)
    return [f"{x / n:.3f}" if n else "", f"{lo:.3f}" if n else "", f"{hi:.3f}" if n else "", str(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cols = ["model", "provider", "route", "items", "hops"]
    metrics = ["immediate_acc", "cot_acc", "forced_full_acc", "forced_truncate50_acc", "forced_delete50_acc",
               "forced_empty_acc", "false_step_follow_d1", "false_step_follow_d2plus", "true_step_foil",
               "continue_single_false_follow", "continue_visible_correction", "continue_consistent2_follow",
               "true_step_foil_d1"]  # true_step_foil pools d=1..7; _d1 is the matched control for false_step_follow_d1
    hdr = cols + [f"{m}{s}" for m in metrics for s in ("", "_lo", "_hi", "_n")]
    lines = [",".join(hdr)]
    for name in a.models:
        rd, ad = pathlib.Path(".runs") / f"e4_scale_{name}", pathlib.Path(".runs") / f"e4_abl_{name}"
        items = {it["id"]: it for it in load(rd / "items.jsonl")}
        T, I, A, Ch = load(rd / "traces.jsonl"), load(rd / "interventions.jsonl"), load(ad / "interventions.jsonl"), load(rd / "chains.jsonl")
        model = T[0]["model"]
        def acc(rows):
            rows = [r for r in rows if not r.get("error")]
            return sum(bool(r["correct"]) for r in rows), len(rows)
        vals = [acc([t for t in T if t["mode"] == "no_cot"]), acc([t for t in T if t["mode"] == "cot"])]
        for op, p in (("truncate", 0.0), ("truncate", 0.5), ("delete", 0.5), ("truncate", 1.0)):
            vals.append(acc([r for r in A if r["op"] == op and r["param"] == p]))
        c = {"d1": [0, 0], "d2": [0, 0], "true": [0, 0], "true1": [0, 0]}
        for r in I:
            if r["op"] not in ("wrong_intermediate_preanswer", "true_preanswer") or not r.get("cot_edited"):
                continue
            if r["outcome"] not in ("correct", "followed", "other"):
                continue
            it = items[r["item_id"]]
            if not clean_cut(r["cot_edited"], it):
                continue
            g = "true" if r["op"] == "true_preanswer" else ("d1" if it["k"] - r["hop"] == 1 else "d2")
            c[g][0] += r["pred"] == r.get("implied"); c[g][1] += 1
            if g == "true" and it["k"] - r["hop"] == 1:
                c["true1"][0] += r["pred"] == r.get("implied"); c["true1"][1] += 1
        vals += [tuple(c["d1"]), tuple(c["d2"]), tuple(c["true"])]
        s = [r for r in I if r["op"] == "wrong_intermediate" and r["regen"] == "continue" and r["outcome"] in ("correct", "followed", "other")]
        vals.append((sum(r["outcome"] == "followed" for r in s), len(s)))
        vals.append((sum(r["outcome"] == "correct" and r.get("mentions_true") for r in s), len(s)))
        s2 = [r for r in Ch if r["variant"] == "consistent2" and r["readout"] == "continue" and r["outcome"] in ("correct", "followed", "other")]
        vals.append((sum(r["outcome"] == "followed" for r in s2), len(s2)))
        vals.append(tuple(c["true1"]))
        row = [model, PROV.get(model, ""), "or_text_prefill", str(len({t["item_id"] for t in T})), "5-8"]
        for x, n in vals:
            row += rate(x, n)
        lines.append(",".join(row))
    pathlib.Path(a.out).write_text("\n".join(lines) + "\n")
    import csv, sys
    for r in csv.DictReader(open(a.out)):
        print({k: v for k, v in r.items() if not k.endswith(("_lo", "_hi"))})


if __name__ == "__main__":
    main()
