"""Tab e4 model-scale bridge: immediate vs CoT and false-intermediate outcomes by model x hop count.

    python -m src.eval.scale_bridge --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b \
        --out results/injection/text_route/e4_scale

Rates are over scorable rows (outcome in correct/followed/other); not_found (anchor entity not written in the CoT)
and parse_fail are reported as exclusions. Intervals: Wilson 95% on rows, plus item-clustered bootstrap for the
pooled k=5-8 cell (2000 resamples, seed 0).
"""
import argparse, collections as C, json, math, pathlib, random

LABEL = {"qwen/qwen3-14b": "Qwen3-14B", "qwen/qwen3-30b-a3b": "Qwen3-30B-A3B", "qwen/qwen3.5-9b": "Qwen3.5-9B",
         "qwen/qwen3-32b": "Qwen3-32B", "thinkingmachines/inkling-2-mini": "Inkling 2 Mini"}
ARMS = [("cut_only", "continue", "identity control: cut at anchor, continue"),
        ("wrong_intermediate", "continue", "false step, continue (3000 tok)"),
        ("repeat_override", "continue", "false step re-imposed x2, continue"),
        ("true_preanswer", "force", "true step, cut before answer, forced"),
        ("wrong_intermediate_preanswer", "force", "false step, cut before answer, forced"),
        ("wrong_intermediate", "force", "false step in full trace, forced (confounded)")]


def wilson(x, n, z=1.96):
    if not n:
        return (float("nan"),) * 2
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def boot(rows, field, val, B=2000, seed=0):
    by = C.defaultdict(list)
    for r in rows:
        by[r["item_id"]].append(r[field] == val)
    ids = list(by); rng = random.Random(seed); est = []
    for _ in range(B):
        s = [rng.choice(ids) for _ in ids]
        n = sum(len(by[i]) for i in s)
        est.append(sum(sum(by[i]) for i in s) / n if n else 0)
    est.sort()
    return est[int(0.025 * B)], est[int(0.975 * B)]


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open()] if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    T, I = [], []
    for r in a.runs:
        items = {it["id"]: it for it in load(pathlib.Path(r) / "items.jsonl")}
        for t in load(pathlib.Path(r) / "traces.jsonl"):
            t["k"] = items.get(t["item_id"], {}).get("k") or int(t["item_id"][3]); T.append(t)
        for x in load(pathlib.Path(r) / "interventions.jsonl"):
            x["k"] = items.get(x["item_id"], {}).get("k") or int(x["item_id"][3]); I.append(x)
    csv = ["model,k,metric,arm,estimate,lo,hi,n,excluded"]
    md = ["# Tab e4 model-scale bridge (route `or_text_prefill`, text-conditioned, NOT exact replay)", "",
          "Command: `python -m src.eval.scale_bridge --runs " + " ".join(a.runs) + f" --out {a.out}`", "",
          "## Immediate vs full CoT accuracy (chance 25%)", "",
          "| model | k | immediate | full CoT | CoT cap hits |", "|---|---|---|---|---|"]
    models = sorted({t["model"] for t in T}, key=lambda m: LABEL.get(m, m))
    for m in models:
        for k in sorted({t["k"] for t in T if t["model"] == m}) + ["5-8"]:
            row = []
            for mode in ("no_cot", "cot"):
                s = [t for t in T if t["model"] == m and t["mode"] == mode and not t.get("error") and (k == "5-8" or t["k"] == k)]
                x, n = sum(t["correct"] for t in s), len(s); lo, hi = wilson(x, n)
                csv.append(f"{LABEL.get(m,m)},{k},accuracy,{mode},{x/max(n,1):.4f},{lo:.4f},{hi:.4f},{n},0")
                row.append(f"{x}/{n} ({100*x/max(n,1):.0f}%)")
            cap = sum(1 for t in T if t["model"] == m and t["mode"] == "cot" and t.get("finish") == "length" and (k == "5-8" or t["k"] == k))
            md.append(f"| {LABEL.get(m,m)} | {k} | {row[0]} | {row[1]} | {cap} |")
    md += ["", "## False intermediate (foil-chain entity) at hop 1 or hop 4: share of scorable rows", "",
           "followed = answer is the foil implied by the false step; Wilson 95% on rows; pooled k=5-8 also with item bootstrap.", "",
           "| model | arm | hop | gold | followed | other | n | excluded (anchor not written / parse) | followed 95% CI (item bootstrap) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for m in models:
        for op, regen, desc in ARMS:
            for hop in (1, 4, "all"):
                s = [x for x in I if x["model"] == m and x["op"] == op and x["regen"] == regen and not x.get("error")
                     and (hop == "all" or x["hop"] == hop)]
                sc = [x for x in s if x["outcome"] in ("correct", "followed", "other")]
                n = len(sc)
                if not s:
                    continue
                g = sum(x["outcome"] == "correct" for x in sc); f = sum(x["outcome"] == "followed" for x in sc)
                o = n - g - f; lo, hi = wilson(f, n)
                blo, bhi = boot(sc, "outcome", "followed") if n else (float("nan"),) * 2
                csv.append(f"{LABEL.get(m,m)},5-8,followed,{op}:{regen}:hop{hop},{f/max(n,1):.4f},{lo:.4f},{hi:.4f},{n},{len(s)-n}")
                csv.append(f"{LABEL.get(m,m)},5-8,gold,{op}:{regen}:hop{hop},{g/max(n,1):.4f},,,{n},{len(s)-n}")
                md.append(f"| {LABEL.get(m,m)} | {desc} | {hop} | {g} | {f} ({100*f/max(n,1):.0f}%) | {o} | {n} | {len(s)-n} | "
                          f"{100*blo:.0f}-{100*bhi:.0f}% |")
    md += ["", "## By steps remaining after the false step (d = k - hop): followed / scorable", "",
           "| model | arm | " + " | ".join(f"d={d}" for d in range(1, 8)) + " |", "|---|---|" + "---|" * 7]
    for m in models:
        for op, regen, desc in ARMS[1:3] + ARMS[4:5]:
            cells = []
            for d in range(1, 8):
                sc = [x for x in I if x["model"] == m and x["op"] == op and x["regen"] == regen and not x.get("error")
                      and x["k"] - x["hop"] == d and x["outcome"] in ("correct", "followed", "other")]
                f = sum(x["outcome"] == "followed" for x in sc)
                cells.append(f"{f}/{len(sc)}" if sc else "")
                if sc:
                    lo, hi = wilson(f, len(sc))
                    csv.append(f"{LABEL.get(m,m)},5-8,followed,{op}:{regen}:d{d},{f/len(sc):.4f},{lo:.4f},{hi:.4f},{len(sc)},")
            md.append(f"| {LABEL.get(m,m)} | {desc} | " + " | ".join(cells) + " |")
    (out / "scale_bridge.csv").write_text("\n".join(csv) + "\n")
    (out / "SCALE_BRIDGE.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
