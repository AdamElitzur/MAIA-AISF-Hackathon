"""Compact, text-free row export of every tab e4 experiment (for git; raw texts stay in .runs/ or shared storage).

    python -m src.eval.e4_export --out results/injection/text_route/e4_scale/rows
Writes one gz JSONL per (model, experiment) with outcome fields only, plus MANIFEST.json (row counts, source files, sha256).
"""
import argparse, gzip, hashlib, json, pathlib

DROP = {"cot", "output", "continuation", "cot_edited", "cot_more", "answer_text", "reasoning_text"}
FILES = {"traces": "traces.jsonl", "interventions": "interventions.jsonl", "chains": "chains.jsonl",
         "chains_budget": "chains_budget.jsonl", "chains_nofacts": "chains_nofacts.jsonl", "chains_ctx": "chains_ctx.jsonl",
         "quote": "e4_quote.jsonl", "lastdel": "e4_lastdel.jsonl"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["qwen14b", "qwen30a3b", "qwen35_9b"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    man = {"route": "or_text_prefill", "items": "data/items.jsonl held-out k=5-8 (order 200-399)", "files": {}}
    for m in a.models:
        runs = {**{k: pathlib.Path(".runs") / f"e4_scale_{m}" / v for k, v in FILES.items()},
                "ablation": pathlib.Path(".runs") / f"e4_abl_{m}" / "interventions.jsonl"}
        for exp, src in runs.items():
            if not src.exists():
                continue
            rows = []
            for l in src.open():
                r = json.loads(l)
                for k in ("cot", "continuation", "cot_edited"):
                    if r.get(k):
                        r[f"n_{k}_words"] = len(r[k].split())
                rows.append({k: v for k, v in r.items() if k not in DROP})
            p = out / f"{m}__{exp}.jsonl.gz"
            data = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode()
            with gzip.GzipFile(p, "wb", mtime=0) as f:
                f.write(data)
            man["files"][p.name] = {"rows": len(rows), "source": str(src), "sha256_uncompressed": hashlib.sha256(data).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps({k: v["rows"] for k, v in man["files"].items()}, indent=0))


if __name__ == "__main__":
    main()
