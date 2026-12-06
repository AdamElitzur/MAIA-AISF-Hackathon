"""Cut-vs-fresh on non-Qwen/Inkling reasoning models; thin wrapper over thirdmodel.py (same design, items, arms).

    python -m src.cot.ext.otherfam run --models z-ai/glm-4.5-air --threads 6
    python -m src.cot.ext.otherfam analyze --models z-ai/glm-4.5-air
"""
import sys
from src.cot.ext import thirdmodel as T
from src.cot.ext.remaining_hops import ROOT
T.RUN = ROOT / ".runs" / "otherfam"
T.OUT = ROOT / "results" / "injection" / "extensions" / "otherfam"
_orig = T.R.load_items
T.R.load_items = lambda per_k=10: _orig(10)   # n=40 per model
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "analyze"])
    ap.add_argument("--models", nargs="+", default=["z-ai/glm-4.5-air"])
    ap.add_argument("--rs", nargs="+", type=int, default=[3, 2])
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args()
    {"run": T.run, "analyze": T.analyze}[a.cmd](a)
