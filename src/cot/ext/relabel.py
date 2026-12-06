"""Re-read the regenerated dynamics labels (full shards) as a repair taxonomy,
per model x cohort x arm x k, with Wilson intervals. No model calls.

    python -m src.cot.ext.relabel --out results/injection/extensions/relabel
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.cot.ext import dynamics as dy

DYN = Path("results/injection/extensions/dynamics/row_labels.csv")
CATS = ["explicit_correction", "silent_correction", "follows_foil", "other"]
COHORTS = ["shared_or", "hard", "adam_heldout", "musique"]


def wilson(x, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def tab(df, by):
    out = []
    for key, g in df.groupby(by):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(by, key))
        n = len(g)
        r["n_rows"], r["n_items"] = n, g["item_id"].nunique()
        for c in CATS:
            x = int((g["category"] == c).sum())
            lo, hi = wilson(x, n)
            r[c] = x
            r[c + "_pct"] = round(100 * x / n, 1)
            r[c + "_lo"], r[c + "_hi"] = round(100 * lo, 1), round(100 * hi, 1)
        gold = g[g["outcome"] == "gold"]
        xs = int((gold["category"] == "silent_correction").sum())
        lo, hi = wilson(xs, len(gold))
        r["n_gold"], r["silent_among_gold"] = len(gold), xs
        r["silent_among_gold_pct"] = round(100 * xs / len(gold), 1) if len(gold) else np.nan
        r["silent_among_gold_lo"], r["silent_among_gold_hi"] = round(100 * lo, 1), round(100 * hi, 1)
        out.append(r)
    return pd.DataFrame(out)


def figure(t, out):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    cols = {"explicit_correction": "#4C78A8", "silent_correction": "#F2B701", "follows_foil": "#E45756", "other": "#999999"}
    for ax, m in zip(axes, ["Inkling-2-Mini(3p)", "Qwen3-32B"]):
        s = t[t.model == m]
        labels, x = [], 0
        for coh in COHORTS:
            for arm in ["inject_false", "override2"]:
                r = s[(s.dataset == coh) & (s.arm == arm)]
                if r.empty:
                    continue
                r = r.iloc[0]
                bottom = 0
                for c in CATS:
                    v = r[c + "_pct"]
                    ax.bar(x, v, bottom=bottom, color=cols[c], label=c if x == 0 else None)
                    bottom += v
                ax.text(x, 101, f"n={r.n_rows}", ha="center", fontsize=7)
                labels.append(f"{coh}\n{'single' if arm == 'inject_false' else 're-imposed'}")
                x += 1
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, fontsize=7, rotation=30)
        ax.set_title(f"{m} @ text route, false step + free continuation")
        ax.set_ylim(0, 108)
        ax.set_xlabel("cohort / false-step arm")
    axes[0].set_ylabel("% of rows (all k pooled within cohort)")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Repair taxonomy after a false step (rule labels, full shards; musique has no foil)")
    fig.tight_layout()
    fig.savefig(out / "fig_relabel.png", dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/injection/extensions/relabel")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DYN)
    df = df[df.regen == "continue"]
    t_all = tab(df, ["model", "dataset", "arm"])
    t_k = tab(df, ["model", "dataset", "arm", "k"])
    t_all.to_csv(out / "taxonomy_by_model_cohort_arm.csv", index=False)
    t_k.to_csv(out / "taxonomy_by_model_cohort_arm_k.csv", index=False)
    figure(t_all, out)
    # hand-check sample: rebuild continuation text from shards with dynamics functions
    raw = dy.label(dy.build()[0])
    raw = raw[(raw.regen == "continue") & raw.has_text & (raw.family == "incorrect")]
    syn = raw[(raw.model == "Inkling-2-Mini(3p)") & raw.dataset.isin(dy.SYNTH)]
    rng = np.random.default_rng(0)
    samp = []
    for c in ["explicit_correction", "silent_correction", "follows_foil"]:
        g = syn[syn.category == c]
        idx = rng.choice(len(g), size=min(20, len(g)), replace=False)
        samp.append(g.iloc[idx])
    s = pd.concat(samp)[["dataset", "item_id", "trace_id", "k", "arm", "hop", "true_ent", "wrong_ent", "answer", "gold",
                         "intended_foil", "category", "prefix_tail", "cont"]]
    s.to_csv(out / "handcheck_sample.csv", index=False)
    # consistency check vs regenerated CSV
    chk = raw[raw.dataset.isin(COHORTS)].groupby(["model", "arm", "category"]).size()
    print(chk)
    print(t_all.to_string())


if __name__ == "__main__":
    main()
