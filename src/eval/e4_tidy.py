"""One tidy table of every tab e4 headline cell (for the report page and slides).

    python -m src.eval.e4_tidy --out results/injection/text_route/e4_scale
Writes findings.csv (id, exp, exp_title, arm, arm_order, model, metric, x, n, rate, lo, hi) and necessity.csv.
"""
import argparse, collections as C, csv, json, pathlib, re
from .plot_e4 import last_ent, load
from .scale_bridge import wilson, LABEL

MODELS = ["qwen14b", "qwen30a3b", "qwen35_9b"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    F, N = [], []
    def add(exp, title, arm, order, model, metric, x, n):
        if not n:
            return
        lo, hi = wilson(x, n)
        F.append({"id": f"{exp}|{arm}|{model}", "exp": exp, "exp_title": title, "arm": arm, "arm_order": order,
                  "model": model, "metric": metric, "x": x, "n": n, "rate": round(x / n, 4), "lo": round(lo, 4), "hi": round(hi, 4)})
    for mk in MODELS:
        rd = pathlib.Path(".runs") / f"e4_scale_{mk}"
        items = {it["id"]: it for it in load(rd / "items.jsonl")}
        T = load(rd / "traces.jsonl"); model = LABEL[T[0]["model"]]
        for k in (5, 6, 7, 8):
            for mode in ("no_cot", "cot"):
                s = [t for t in T if t["mode"] == mode and not t.get("error") and items[t["item_id"]]["k"] == k]
                x = sum(bool(t["correct"]) for t in s); lo, hi = wilson(x, len(s))
                N.append({"id": f"{model}|{k}|{mode}", "model": model, "k": k, "mode": "immediate" if mode == "no_cot" else "full CoT",
                          "x": x, "n": len(s), "rate": round(x / len(s), 4), "lo": round(lo, 4), "hi": round(hi, 4)})
        A = load(pathlib.Path(".runs") / f"e4_abl_{mk}" / "interventions.jsonl")
        for i, (arm, op, p) in enumerate((("full trace", "truncate", 0.0), ("random 50% of words deleted", "delete", 0.5),
                                          ("last 50% cut off", "truncate", 0.5), ("empty", "truncate", 1.0))):
            s = [r for r in A if r["op"] == op and r["param"] == p and not r.get("error")]
            add("ablation", "Forced answer after ablating the CoT · accuracy", arm, i, model, "correct", sum(bool(r["correct"]) for r in s), len(s))
        I = load(rd / "interventions.jsonl")
        c = {"d1": [0, 0], "d2": [0, 0], "true": [0, 0]}
        for r in I:
            if r["op"] not in ("wrong_intermediate_preanswer", "true_preanswer") or not r.get("cot_edited") \
                    or r["outcome"] not in ("correct", "followed", "other"):
                continue
            it = items[r["item_id"]]
            if last_ent(r["cot_edited"], it) != it["k"] - 1:
                continue
            g = "true" if r["op"] == "true_preanswer" else ("d1" if it["k"] - r["hop"] == 1 else "d2")
            c[g][0] += r["pred"] == r.get("implied"); c[g][1] += 1
        for i, (g, arm) in enumerate((("d1", "false step is the last written step"), ("d2", "correct steps follow the false one"), ("true", "no false step (control)"))):
            add("readout", "Forced answer from a trace cut before its final claim · answer = foil", arm, i, model, "followed", *c[g])
        s = [r for r in I if r["op"] == "wrong_intermediate" and r["regen"] == "continue" and r["outcome"] in ("correct", "followed", "other")]
        add("continue", "Model keeps reasoning 3000 tokens after the edit · answer = foil", "one false step", 1, model, "followed",
            sum(r["outcome"] == "followed" for r in s), len(s))
        Ch = load(rd / "chains.jsonl")
        for i, (v, arm) in enumerate((("true2", "no edit (control)"), ("broken", "broken link: false step then true step"), ("consistent2", "two consistent false steps"))):
            s = [r for r in Ch if r["variant"] == v and r["readout"] == "continue" and r["outcome"] in ("correct", "followed", "other")]
            add("continue", "Model keeps reasoning 3000 tokens after the edit · answer = foil", arm, [0, 2, 3][i], model, "followed",
                sum(r["outcome"] == "followed" for r in s), len(s))
        NF = load(rd / "chains_nofacts.jsonl")
        for i, (src, v, arm) in enumerate(((Ch, "last_only", "false last step · facts shown"), (NF, "last_only", "false last step · facts hidden"),
                                           (Ch, "true2", "no edit · facts shown"), (NF, "true2", "no edit · facts hidden"))):
            s = [r for r in src if r["variant"] == v and r["readout"] == "force" and r["d"] == 1 and r["outcome"] in ("correct", "followed", "other")]
            add("nofacts", "Hide the facts from the prompt · forced answer = foil", arm, i, model, "followed",
                sum(r["outcome"] == "followed" for r in s), len(s))
        CT = load(rd / "chains_ctx.jsonl")
        from src.cot.chain_edits import build
        tk = {t["key"]: t for t in T}
        cc = C.defaultdict(lambda: [0, 0])
        for r in CT:
            if r.get("error") or r["outcome"] == "not_found":
                continue
            it = items[r["item_id"]]; pre = build(tk[r["trace_key"]]["cot"], it, r["j"])[0]["true2"]
            if re.search(r"\b" + re.escape(it["chain"][-1]) + r"\b", pre, re.I):
                continue
            x = cc[(r["variant"], r["readout"])]; x[0] += r["outcome"] == "followed"; x[1] += 1
        for i, (key, arm) in enumerate(((("ctx_swap", "continue"), "last fact swapped · keeps reasoning"), (("ctx_swap", "force"), "last fact swapped · forced"),
                                        (("true2", "continue"), "no swap (control)"))):
            add("ctxswap", "True CoT with the last-hop fact in the prompt swapped · answer = foil", arm, i, model, "followed", *cc[key])
        BU = Ch + load(rd / "chains_budget.jsonl")
        for v, arm in (("last_only", "false last step"), ("consistent2", "two consistent false steps")):
            for b in (0, 16, 64, 256, 1024, 3000):
                ro = "force" if b == 0 else "continue" if b == 3000 else f"budget{b}"
                s = [r for r in BU if r["variant"] == v and r["readout"] == ro and r["d"] == 1 and r["outcome"] in ("correct", "followed", "other")]
                add("budget", f"Answer = foil after b tokens of continued reasoning", f"{arm} | {b}", b, model, "followed",
                    sum(r["outcome"] == "followed" for r in s), len(s))
        Q = [r for r in load(rd / "e4_quote.jsonl") if not r.get("error")]
        for i, (arm, lab) in enumerate((("own", "false entity in its own sentence"), ("quoted", "false entity inside a quoted fact"))):
            s = [r for r in Q if r["arm"] == arm]
            add("quote", "Where the false entity sits · keeps reasoning · answer = foil", lab, i, model, "followed", sum(r["outcome"] == "followed" for r in s), len(s))
        L = [r for r in load(rd / "e4_lastdel.jsonl") if not r.get("error")]
        for i, (arm, lab) in enumerate((("intact", "intact"), ("drop_random", "same number of random words dropped"), ("drop_last", "last-step sentence dropped"))):
            s = [r for r in L if r["arm"] == arm]
            add("lastdel", "Delete only the last written step · forced answer accuracy", lab, i, model, "correct", sum(r["outcome"] == "correct" for r in s), len(s))
    out = pathlib.Path(a.out)
    for name, rows in (("findings.csv", F), ("necessity.csv", N)):
        with open(out / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(F), "finding rows,", len(N), "necessity rows")


def preanswer_shard(out):
    """Scored pre-answer cut rows (forced readout), one per edit, no text: for independent re-scoring."""
    cols = ["model", "item_id", "k", "hop", "d", "arm", "clean_cut", "pred", "gold", "foil", "followed", "correct", "outcome"]
    rows = []
    for name in ("qwen14b", "qwen30a3b", "qwen35_9b"):
        rd = pathlib.Path(".runs") / f"e4_scale_{name}"
        items = {it["id"]: it for it in load(rd / "items.jsonl")}
        for r in load(rd / "interventions.jsonl"):
            if r["op"] not in ("wrong_intermediate_preanswer", "true_preanswer") or not r.get("cot_edited"):
                continue
            it = items[r["item_id"]]
            rows.append([LABEL.get(name, name), r["item_id"], it["k"], r["hop"], it["k"] - r["hop"],
                         "false" if r["op"] == "wrong_intermediate_preanswer" else "true",
                         int(last_ent(r["cot_edited"], it) == it["k"] - 1), r.get("pred"), it["answer"],
                         r.get("implied"), int(r.get("pred") == r.get("implied")), int(r.get("pred") == it["answer"]), r["outcome"]])
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols); w.writerows(rows)
    print(f"{len(rows)} preanswer rows -> {out}")


if __name__ == "__main__":
    main()
    preanswer_shard("results/injection/text_route/e4_scale/preanswer_scored.csv")
