"""Summaries for tab e4 experiments 8 (quote) and 9 (lastdel).

    python -m src.eval.e4_more_summary --models qwen14b qwen35_9b --out results/injection/text_route/e4_scale/QUOTE_LASTDEL.md
"""
import argparse, collections as C, json, pathlib
from .scale_bridge import wilson, LABEL


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    md = ["# Quoted-fact injection (#5) and last-step deletion (#2), route `or_text_prefill`", ""]
    for exp, arms, metric in (("quote", ["own", "quoted"], "followed"), ("lastdel", ["intact", "drop_random", "drop_last"], "correct")):
        md += [f"## {exp}", "", "| model | " + " | ".join(arms) + " | paired items |", "|---|" + "---|" * (len(arms) + 1)]
        for m in a.models:
            p = pathlib.Path(".runs") / f"e4_scale_{m}" / f"e4_{exp}.jsonl"
            if not p.exists():
                continue
            R = [json.loads(l) for l in p.open() if '"error": null' in l]
            if not R:
                continue
            cells = []
            for arm in arms:
                s = [r for r in R if r["arm"] == arm]
                x = sum(r["outcome"] == metric for r in s); lo, hi = wilson(x, len(s))
                cells.append(f"{metric} {x}/{len(s)} ({100*x/max(1,len(s)):.0f}%, {100*lo:.0f}-{100*hi:.0f})")
            pairs = C.Counter((r["item_id"], r["hop"]) for r in R)
            md.append(f"| {LABEL.get(R[0]['model'], m)} | " + " | ".join(cells) + f" | {sum(v == len(arms) for v in pairs.values())} |")
        md.append("")
    pathlib.Path(a.out).write_text("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    main()
