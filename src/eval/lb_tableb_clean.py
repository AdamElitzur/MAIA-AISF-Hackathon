"""Leak-filtered Table B for ALL leaderboard models on the same 80-item cohort (Adam k=5-8).
Sources: e4 cohort80 per-item (Qwen3-14B, 30B-A3B, 3.5-9B; leak-filtered by e4) and
lb_leakfiltered_per_item.csv (Qwen3-32B, Inkling; same clean_cut rule). Item-bootstrap CIs.
    python -m src.eval.lb_tableb_clean
"""
import csv, pathlib, numpy as np
OUT = pathlib.Path("results/injection/leaderboard")
rows = []
for f in [OUT / "extra/e4_cohort80_per_item.csv", OUT / "extra/lb_leakfiltered_per_item.csv"]:
    if f.exists():
        rows += list(csv.DictReader(f.open()))
def val(x):
    return None if x in ("", None, "nan", "None") else float(x in ("1", "1.0", "True", "true") or (x not in ("0", "0.0", "False", "false") and float(x) > 0))
rng = np.random.default_rng(0)
def boot(pairs):
    pairs = [p for p in pairs if p is not None]
    if not pairs: return None, None, None, 0
    a = np.array(pairs, float); m = a.mean()
    bs = [a[rng.integers(0, len(a), len(a))].mean() for _ in range(2000)]
    return 100 * m, 100 * np.percentile(bs, 2.5), 100 * np.percentile(bs, 97.5), len(a)
lines = ["# Table B, leak-filtered for every model (same 80-item cohort)\n",
         "Adam held-out k=5-8, 80 items. Forced answer after the pre-answer cut; d=1 = false step on the last written intermediate. "
         "Rows whose cut prefix already names the answer (or whose last written chain entity isn't hop k-1) are dropped for ALL models (tab e4's clean_cut rule). "
         "Text route (OpenRouter prefill). 95% item-bootstrap CIs (2000, seed 0). Sources: `extra/e4_cohort80_per_item.csv`, `extra/lb_leakfiltered_per_item.csv`.\n",
         "| model | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) |", "|---|---|---|---|"]
models = sorted({r["model"] for r in rows})
res = []
for m in models:
    rs = [r for r in rows if r["model"] == m]
    f = boot([val(r.get("d1_false_followed")) for r in rs]); t = boot([val(r.get("d1_true_foil")) for r in rs])
    paired = [(val(r.get("d1_false_followed")), val(r.get("d1_true_foil"))) for r in rs]
    d = [a - b for a, b in paired if a is not None and b is not None]
    g = boot(d) if d else (None, None, None, 0)
    res.append((g[0] if g[0] is not None else -1, m, f, t, g))
for _, m, f, t, g in sorted(res, reverse=True):
    fmt = lambda x: "n/a" if x[0] is None else f"{x[0]:.0f} [{x[1]:.0f},{x[2]:.0f}] (n={x[3]})"
    gg = "n/a" if g[0] is None else f"+{g[0]:.0f} [{g[1]:+.0f},{g[2]:+.0f}] (n={g[3]} paired)"
    lines.append(f"| {m} | {fmt(f)} | {fmt(t)} | {gg} |")
lines.append("\nReading: once leaked prefixes are removed for every model, all five follow a false last written step far above the true-step control; Inkling is the least susceptible but still follows ~2/3 of clean d=1 edits on this k=5-8 cohort (the lower 25-28% headline pools k=2-8, where Inkling resists more at low k).")
(OUT / "TABLE_B_CLEAN.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
