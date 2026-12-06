"""Build routes.csv: text-route vs exact-route table from numbers already in the repo (no model calls).
Run: python -m src.cot.ext.routes"""
import csv, math, pathlib
OUT = pathlib.Path("results/injection/extensions/routes/routes.csv")

def wil(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h), 1), round(100 * (c + h), 1)

# claim, route, model, cohort, k, n, est_pct, lo, hi, interval_method, source
R = []
def cell(claim, route, model, cohort, k, n, src):
    lo, hi = wil(k, n); R.append([claim, route, model, cohort, f"{k}/{n}", round(100*k/n,1), lo, hi, "Wilson95", src])
def given(claim, route, model, cohort, cnt, est, lo, hi, meth, src):
    R.append([claim, route, model, cohort, cnt, est, lo, hi, meth, src])

C1 = "no reasoning (empty) vs full reasoning, forced A-D readout, accuracy"
cell(C1+" [full]", "exact", "Qwen3-1.7B", "frozen heldout k1-5, 6/hop", 29, 30, "results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv")
cell(C1+" [empty]", "exact", "Qwen3-1.7B", "frozen heldout k1-5, 6/hop", 15, 30, "same")
given(C1+" [empty-full]", "exact", "Qwen3-1.7B", "frozen heldout k1-5", "30 items", -46.7, -63.3, -30.0, "item bootstrap95", "same")
cell(C1+" [full]", "text", "Qwen3-32B@DeepInfra", "synthetic shared_or k1-5, 30/k", 148, 150, "results/ablation/cross-task-robustness/metrics.csv")
cell(C1+" [empty]", "text", "Qwen3-32B@DeepInfra", "synthetic shared_or k1-5, 30/k", 119, 150, "same")
cell(C1+" [empty]", "text", "Inkling 2 Mini@PrimeIntellect", "synthetic shared_or k1-5, 30/k (35/150 unparsed in some arm; anomalous: empty 142 > full 135)", 142, 150, "same")
C2 = "random deletion of 30% of reasoning (tokens exact / words text), accuracy"
cell(C2, "exact", "Qwen3-1.7B", "frozen heldout k1-5", 29, 30, "paired.csv (labels identical to full 30/30)")
cell(C2, "text", "Qwen3-32B@DeepInfra", "synthetic shared_or k1-5", 149, 150, "cross-task-robustness/metrics.csv (0/148 labels changed)")
C3 = "false LAST intermediate then forced answer: answer = foil"
cell(C3, "exact", "Qwen3-1.7B", "heldout k3-5, 22 items (edits every occurrence, length-matched)", 12, 22, "results/replay/qwen17-heldout-preanswer/README.md")
cell(C3+" [true-step control]", "exact", "Qwen3-1.7B", "same", 0, 22, "same")
given(C3, "text", "Qwen3-32B@DeepInfra", "synthetic+heldout k1-8, pooled3", "350 items", 81.7, 77.4, 85.7, "item bootstrap95", "results/injection/headline/headline.csv")
given(C3, "text", "Inkling 2 Mini@PrimeIntellect", "synthetic+heldout k1-8, pooled3", "331 items", 25.4, 20.9, 30.2, "item bootstrap95", "same")
given(C3+" [true-step control]", "text", "Qwen3-32B / Inkling", "pooled3", "1101 / 1014 rows", 0.4, 0.0, 1.0, "item bootstrap95", "same")
C4 = "false EARLIER intermediate (>=2 steps back) then forced answer: answer = foil"
cell(C4, "exact", "Qwen3-1.7B", "36 pairs over 18 items (pairs share items; Wilson too narrow)", 1, 36, "replay/qwen17-heldout-preanswer/README.md")
given(C4, "text", "Qwen3-32B@DeepInfra", "pooled3", "749 rows/276 items", 0.9, 0.1, 2.1, "item bootstrap95", "headline.csv")
given(C4, "text", "Inkling 2 Mini@PrimeIntellect", "pooled3", "660 rows/266 items", 0.5, 0.0, 1.0, "item bootstrap95", "headline.csv")
C5 = "truncating the end of the reasoning (last 25% of pre-answer CoT) then forced answer: accuracy"
given(C5, "exact", "-", "NOT RUN", "-", "", "", "", "", "")
given(C5, "text", "Qwen3-32B@DeepInfra", "frozen k5-8, 80 items", "38/79", 48.1, 36.7, 59.5, "item bootstrap95", "headline.csv (no-CoT floor 32.5 [22.5,42.5], full 97.4)")
given(C5, "text", "Inkling 2 Mini@PrimeIntellect", "frozen k5-8, 80 items", "39/76", 51.3, 40.8, 63.2, "item bootstrap95", "headline.csv (no-CoT floor 43.8 [33.8,55.0], full 97.2)")
given("truncate tail 90% of reasoning, accuracy (k1-5, easier)", "text", "Qwen3-32B@DeepInfra", "shared_or k1-5", "150", 79.3, 72.6, 85.3, "bootstrap95", "cross-task-robustness/metrics.csv (equals empty 79.3)")
with OUT.open("w", newline="") as f:
    w = csv.writer(f); w.writerow(["claim","route","model","cohort","count_or_n","estimate_pct","lo","hi","interval","source"]); w.writerows(R)
print(len(R), "rows ->", OUT)
