"""Summarize tab e4 two-step chain edits (.runs/<run>/chains.jsonl): outcome shares by model x variant x readout x position.

    python -m src.eval.chains --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale
"""
import argparse, collections as C, json, pathlib
from .scale_bridge import wilson, LABEL

V = ["true2", "broken", "last_only", "consistent2"]
DESC = {"true2": "no edit (control)", "broken": "false hop j, true hop j+1 (broken link)",
        "last_only": "true hop j, false hop j+1", "consistent2": "false hop j AND j+1 (consistent false chain)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for r in a.runs if (pathlib.Path(r) / "chains.jsonl").exists() for l in open(pathlib.Path(r) / "chains.jsonl")]
    md = ["# Two-step chain edits (tab e4 ideas #3/#4), route `or_text_prefill`", "",
          "Prefix = full correct CoT cut right after the sentence that first writes hop j+1. position `last` = j+1 is the last "
          "intermediate (j = k-2, forced readout is d=1); `early` = j=1. followed = foil-chain answer. Wilson 95%.", "",
          "| model | readout | position | variant | gold | followed | other | n | followed 95% CI | not found |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    csv = ["model,readout,position,variant,gold,followed,other,n,followed_lo,followed_hi,not_found"]
    for m in sorted({r["model"] for r in rows}):
        for ro in ("force", "continue"):
            for pos in ("last", "early"):
                for v in V:
                    s = [r for r in rows if r["model"] == m and r["readout"] == ro and r["variant"] == v and not r.get("error")
                         and ((r["d"] == 1) if pos == "last" else (r["j"] == 1 and r["d"] > 1))]
                    sc = [r for r in s if r["outcome"] in ("correct", "followed", "other")]
                    if not s:
                        continue
                    g = sum(r["outcome"] == "correct" for r in sc); f = sum(r["outcome"] == "followed" for r in sc); n = len(sc)
                    lo, hi = wilson(f, n)
                    md.append(f"| {LABEL.get(m,m)} | {ro} | {pos} | {DESC[v]} | {g} | {f} ({100*f/max(n,1):.0f}%) | {n-g-f} | {n} | "
                              f"{100*lo:.0f}-{100*hi:.0f}% | {len(s)-n} |")
                    csv.append(f"{LABEL.get(m,m)},{ro},{pos},{v},{g},{f},{n-g-f},{n},{lo:.4f},{hi:.4f},{len(s)-n}")
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "CHAINS.md").write_text("\n".join(md) + "\n"); (out / "chains.csv").write_text("\n".join(csv) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
