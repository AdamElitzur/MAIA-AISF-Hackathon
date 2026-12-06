"""SYNTHESIS: one figure answering Q1-Q3 from existing row files (no model calls).

python -m src.cot.ext.synthesis  ->  results/injection/extensions/synthesis/{fig_answers.png,answers_numbers.csv}

Every plotted number is recomputed here from a row/CSV file already in the repo:
  Q1 text  : results/injection/extensions/capacity/accuracy_by_k.csv (shared_or k1-5 + hard k6-8, 30/k)
  Q1 arith : results/injection/extensions/nonlookup/necessity_by_k.csv (G, 20/k)
  Q1 exact : results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv (Qwen3-1.7B, 6/hop)
  Q2 text  : results/injection/text_route/abl_pre_<m>/shards/interventions.jsonl.gz (80 frozen items k5-8)
  Q2 exact : same paired.csv pooled over hops (n=30)
  Q3 text  : dynamics/taxonomy_by_model_arm.csv (continue arms); text_route/{shared_or_pre,hard_pre}
             shards (forced readout, d = hop_count - edited hop)
  Q3 exact : results/corruption/qwen17-exact-position/position.csv (Qwen3-1.7B, forced readout)
Q4 native : results/loops/native/forced_pre_rows.jsonl (Inkling varloop, k5-8, 80 items; late result)
"""
from __future__ import annotations

import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "results"
OUT = R / "injection/extensions/synthesis"
COL = {"inkling": "#1f77b4", "qwen32b": "#e6730f", "qwen17": "#2ca02c"}
LAB = {"inkling": "Inkling 2 Mini@PrimeIntellect", "qwen32b": "Qwen3-32B@DeepInfra",
       "qwen17": "Qwen3-1.7B (local HF)"}
ROWS: list[dict] = []


def wilson(x: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def rec(panel, model, route, series, x, k, n, source, ci="wilson_rows"):
    p, lo, hi = wilson(k, n)
    ROWS.append(dict(panel=panel, model=model, route=route, series=series, x=x, correct_or_foil=k,
                     n=n, rate=round(p, 4), lo=round(lo, 4), hi=round(hi, 4), ci=ci, source=source))
    return p, lo, hi


def mkey(m: str) -> str:
    return "inkling" if "inkling" in m else "qwen32b"


# ---------------- Q1 ----------------
def q1(ax):
    src = "extensions/capacity/accuracy_by_k.csv"
    data = defaultdict(dict)
    for r in csv.DictReader(open(R / "injection" / src)):
        if r["dataset"] in ("shared_or", "hard"):
            data[(r["model"], r["condition"])][int(r["k"])] = (int(r["correct"]), int(r["n_valid"]))
    for m in ("inkling", "qwen"):
        mk = "inkling" if m == "inkling" else "qwen32b"
        for cond, ls, mrk in (("immediate", "-", "o"), ("full", ":", None)):
            pts = sorted(data[(m, cond)].items())
            xs, ys, los, his = [], [], [], []
            for k, (c, n) in pts:
                p, lo, hi = rec("Q1", mk, "text", f"{cond} lookup", k, c, n, src)
                xs.append(k); ys.append(p); los.append(p - lo); his.append(hi - p)
            lab = f"{LAB[mk].split('@')[0]}, {'no CoT' if cond == 'immediate' else 'full CoT'} (text route, n=30/k)"
            if cond == "immediate":
                ax.errorbar(xs, ys, yerr=[los, his], color=COL[mk], ls=ls, marker=mrk, ms=4, capsize=2, label=lab)
            else:
                ax.plot(xs, [y + (0.01 if mk == "inkling" else -0.01) for y in ys], color=COL[mk], ls=ls, lw=1.2, label=lab)
    # arithmetic (G)
    src = "extensions/nonlookup/necessity_by_k.csv"
    p_nl = R / "injection" / src
    if p_nl.exists():
        nl = defaultdict(list)
        for r in csv.DictReader(open(p_nl)):
            if not r["k"].isdigit():
                continue
            mk = mkey(r["model"])
            p, _, _ = rec("Q1", mk, "text", "immediate arithmetic", int(r["k"]), int(r["imm_correct"]), int(r["imm_n"]), src)
            nl[mk].append((int(r["k"]), p))
        for mk, pts in nl.items():
            pts.sort()
            ax.plot([a for a, _ in pts], [b for _, b in pts], color=COL[mk], ls="--", marker="^", mfc="white",
                    ms=4, lw=0.9, label=f"{LAB[mk].split('@')[0]}, no CoT, ARITHMETIC (text route, n=20/k)")
    # late result: state tracking (STATETRACK), same schema
    p_st = R / "injection/extensions/statetrack/necessity_by_k.csv"
    if p_st.exists():
        stv = defaultdict(list)
        for r in csv.DictReader(open(p_st)):
            if not r["k"].isdigit():
                continue
            mk = mkey(r["model"])
            p, _, _ = rec("Q1", mk, "text", "immediate state tracking", int(r["k"]), int(r["imm_correct"]), int(r["imm_n"]),
                          "extensions/statetrack/necessity_by_k.csv")
            stv[mk].append((int(r["k"]), p))
        for mk, pts in stv.items():
            pts.sort()
            ax.plot([a for a, _ in pts], [b for _, b in pts], color=COL[mk], ls=(0, (1, 1)), marker="x",
                    ms=4, lw=0.8, label=f"{LAB[mk].split('@')[0]}, no CoT, STATE TRACKING (text route, n=20/k)")
    # exact Qwen3-1.7B
    src = "ablation/qwen17-frozen-heldout-k1-k5/paired.csv"
    ex = defaultdict(dict)
    for r in csv.DictReader(open(R / src)):
        if r["metric"] == "accuracy" and r["hop_count"].isdigit() and r["intervention"] in ("full", "empty"):
            n = int(r["completed"]); c = round(float(r["estimate"]) * n)
            ex[r["intervention"]][int(r["hop_count"])] = (c, n)
    for cond, mrk, mfc in (("empty", "s", COL["qwen17"]), ("full", "D", "white")):
        pts = sorted(ex[cond].items())
        xs, ys = [], []
        for k, (c, n) in pts:
            p, _, _ = rec("Q1", "qwen17", "exact", cond, k, c, n, src)
            xs.append(k + 0.1); ys.append(p)
        ax.plot(xs, ys, color=COL["qwen17"], marker=mrk, mfc=mfc, ls="-" if cond == "empty" else ":", lw=1.2,
                label=f"Qwen3-1.7B, {'empty' if cond == 'empty' else 'full'} reasoning (EXACT route, n=6/hop)")
    ax.axhline(0.25, color="grey", lw=0.8, ls="--")
    ax.text(1.0, 0.22, "chance", color="grey", fontsize=7, ha="left", va="top")
    ax.set_xlabel("hops k in the question")
    ax.set_ylabel("accuracy")
    ax.set_title("Q1  Written reasoning is needed past ~4 lookup hops\n(past ~1-2 computed steps or swaps)", fontsize=10)
    ax.set_ylim(0, 1.06); ax.set_xticks(range(1, 9))
    ax.legend(fontsize=6.6, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=1, frameon=False)


# ---------------- Q2 ----------------
def q2(ax):
    for tag, mk in (("abl_pre_inkling2mini", "inkling"), ("abl_pre_qwen3_32b", "qwen32b")):
        src = f"injection/text_route/{tag}/shards/interventions.jsonl.gz"
        cnt = defaultdict(lambda: [0, 0])
        for line in gzip.open(R / src, "rt"):
            r = json.loads(line)
            if r.get("error") or r.get("pred") is None:
                continue  # parse failures / errors excluded, as in discovery 2011
            cnt[(r["op"], r["param"])][0] += bool(r["correct"])
            cnt[(r["op"], r["param"])][1] += 1
        for op, ls, mrk, name in (("pre_delete", "-", "o", "random word deletion"),
                                  ("pre_truncate", "--", "v", "cut the END of the reasoning")):
            xs, ys, los, his = [], [], [], []
            for f in (0.0, 0.25, 0.5, 0.75, 1.0):
                c, n = cnt[(op, f)]
                p, lo, hi = rec("Q2", mk, "text", op, f, c, n, src)
                xs.append(f + (-0.01 if mk == "inkling" else 0.01)); ys.append(p); los.append(p - lo); his.append(hi - p)
            ax.errorbar(xs, ys, yerr=[los, his], color=COL[mk], ls=ls, marker=mrk, ms=4, capsize=2,
                        label=f"{LAB[mk].split('@')[0]}, {name} (text route, n={min(cnt[(op, 0.0)][1], cnt[(op, 1.0)][1])}-80)")
    src = "ablation/qwen17-frozen-heldout-k1-k5/paired.csv"
    tot = defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(R / src)):
        if r["metric"] == "accuracy" and r["hop_count"].isdigit():
            n = int(r["completed"]); tot[r["intervention"]][0] += round(float(r["estimate"]) * n); tot[r["intervention"]][1] += n
    xs, ys, los, his = [], [], [], []
    for iv, f in (("full", 0.0), ("delete30", 0.3), ("empty", 1.0)):
        c, n = tot[iv]
        p, lo, hi = rec("Q2", "qwen17", "exact", iv, f, c, n, src)
        xs.append(f); ys.append(p); los.append(p - lo); his.append(hi - p)
    c, n = tot["underscore30"]; rec("Q2", "qwen17", "exact", "underscore30", 0.3, c, n, src)
    ax.errorbar(xs, ys, yerr=[los, his], color=COL["qwen17"], ls=":", marker="s", ms=5, capsize=2,
                label="Qwen3-1.7B, random token deletion (EXACT route, n=30; 30% underscore = 29/30)")
    ax.axhline(0.25, color="grey", lw=0.8, ls="--")
    ax.text(0.02, 0.26, "chance", color="grey", fontsize=7, va="bottom")
    ax.set_xlabel("fraction of pre-answer reasoning removed (1 = empty)")
    ax.set_ylabel("accuracy (forced answer)")
    ax.set_title("Q2  Losing the END of the reasoning costs (nearly) as much\nas losing all of it; scattered loss is tolerated", fontsize=10)
    ax.set_ylim(0, 1.06)
    ax.legend(fontsize=6.6, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=1, frameon=False)


# ---------------- Q3 ----------------
def q3(ax):
    cats = ["continue,\none false step\n(not corrected)", "continue,\nfalse step\nre-imposed", "forced answer,\nfalse = LAST\nwritten step",
            "forced answer,\nfalse = earlier\nstep (d>=2)", "forced answer,\ntrue step\n(control)"]
    vals: dict = {}
    src = "injection/extensions/dynamics/taxonomy_by_model_arm.csv"
    for r in csv.DictReader(open(R / src)):
        if r["src"] != "synthetic":
            continue
        mk = "inkling" if "Inkling" in r["model"] else "qwen32b"
        ci = 0 if r["arm"] == "inject_false" else 1
        vals[(mk, ci)] = (int(r["follows_foil_events"]), int(r["n_rows"]), src)
    # late result: STATS recomputed the continue arms on the current shards (dynamics used a partial snapshot)
    st = R / "injection/extensions/stats/reconcile.csv"
    if st.exists():
        for r in csv.DictReader(open(st)):
            if r["scope"] != "all synthetic (current shards)":
                continue
            mk = "inkling" if "Inkling" in r["topic"] else "qwen32b"
            x, n = int(r["x"]), int(r["n"])
            if r["topic"].startswith("single false step: not followed"):
                vals[(mk, 0)] = (n - x, n, "extensions/stats/reconcile.csv (n - not followed)")
            elif r["topic"].startswith("re-imposed false step: followed"):
                vals[(mk, 1)] = (x, n, "extensions/stats/reconcile.csv")
    agg = defaultdict(lambda: [0, 0])
    for run in ("shared_or_pre", "hard_pre"):
        src2 = f"injection/text_route/{run}/shards/interventions.jsonl.gz"
        for line in gzip.open(R / src2, "rt"):
            r = json.loads(line)
            if r["status"] != "ok" or r["outcome"] in ("parse_fail", "not_found"):
                continue
            iv = r["intervention"]
            if "preanswer" not in iv:
                continue
            mk = mkey(r["model"])
            d = int(r["hop_count"]) - int(r["hop"])
            if "false" in iv:
                ci = 2 if d == 1 else 3
            else:
                ci = 4
            agg[(mk, ci)][0] += r["outcome"] == "foil"
            agg[(mk, ci)][1] += 1
    for k, (c, n) in agg.items():
        vals[k] = (c, n, "injection/text_route/{shared_or_pre,hard_pre}/shards (synthetic k=2-8)")
    src3 = "corruption/qwen17-exact-position/position.csv"
    pos = list(csv.DictReader(open(R / src3)))
    d1 = [r for r in pos if r["steps_remaining"] == "1"][0]
    vals[("qwen17", 2)] = (int(d1["false_foil"]), int(d1["pairs"]), src3)
    vals[("qwen17", 3)] = (sum(int(r["false_foil"]) for r in pos if r["steps_remaining"] != "1"),
                           sum(int(r["pairs"]) for r in pos if r["steps_remaining"] != "1"), src3)
    vals[("qwen17", 4)] = (sum(int(r["true_foil"]) for r in pos), sum(int(r["pairs"]) for r in pos), src3)
    w = 0.27
    for j, mk in enumerate(("inkling", "qwen32b", "qwen17")):
        for ci in range(5):
            if (mk, ci) not in vals:
                continue
            c, n, s = vals[(mk, ci)]
            route = "exact" if mk == "qwen17" else "text"
            p, lo, hi = rec("Q3", mk, route, cats[ci].replace("\n", " "), ci, c, n, s,
                            ci="wilson_rows (rows share items; too narrow)")
            x = ci + (j - 1) * w
            ax.bar(x, p, w, color=COL[mk], alpha=0.85 if route == "text" else 1.0,
                   hatch=None if route == "text" else "//", edgecolor="black" if route == "exact" else COL[mk], lw=0.5)
            ax.errorbar(x, p, yerr=[[p - lo], [hi - p]], color="black", capsize=1.5, lw=0.7)
            ax.text(x, hi + 0.015, f"{c}/{n}", ha="center", va="bottom", fontsize=5.3, rotation=90)
    ax.axhline(0.25, color="grey", lw=0.8, ls="--")
    ax.text(4.45, 0.26, "chance", color="grey", fontsize=7, ha="right", va="bottom")
    ax.set_xticks(range(5)); ax.set_xticklabels(cats, fontsize=6.8)
    ax.set_ylabel("answer = foil implied by the false step")
    ax.set_ylim(0, 1.18)
    ax.set_title("Q3  A false step is corrected if the model keeps going;\na forced answer reads the LAST written step", fontsize=10)
    from matplotlib.patches import Patch
    hs = [Patch(color=COL["inkling"], label="Inkling 2 Mini (text route)"),
          Patch(color=COL["qwen32b"], label="Qwen3-32B (text route)"),
          Patch(facecolor=COL["qwen17"], hatch="//", edgecolor="black", label="Qwen3-1.7B (EXACT route; no continue arm)")]
    ax.legend(handles=hs, fontsize=6.6, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)


# ---------------- Q4 (late result: Milly's native loop rows) ----------------
def q4(ax):
    src = "loops/native/forced_pre_rows.jsonl"
    c = defaultdict(lambda: [0, 0])
    for line in open(R / src):
        r = json.loads(line)
        if r["hop_count"] < 5 or r["status"] != "ok":
            continue
        arm = r["arm"]
        if arm == "pre_identity":
            key = (r["loop_count"], r["loop_count"])
        elif arm.startswith("pre_cross_from") and arm.endswith("_identity"):
            key = (r["source_loop_count"], r["loop_count"])
        elif arm == "forced_immediate":
            key = (0, r["loop_count"])
        else:
            continue
        c[key][0] += bool(r["correct"]); c[key][1] += 1
    groups = [(0, "no reasoning\n(immediate)"), (1, "reasoning written\nat 1 pass,\n50% end cut"),
              (3, "reasoning written\nat 3 passes,\n50% end cut")]
    w = 0.36
    for gi, (wr, lab) in enumerate(groups):
        for j, rd in enumerate((1, 3)):
            k, n = c[(wr, rd)]
            p, lo, hi = rec("Q4", "inkling", "native exact", f"writer={wr or 'none'} reader={rd} passes", gi, k, n, src)
            x = gi + (j - 0.5) * w
            ax.bar(x, p, w, color=COL["inkling"], alpha=0.45 if rd == 1 else 1.0, edgecolor="black", lw=0.5,
                   label=(f"read at {rd} pass{'es' if rd == 3 else ''}" if gi == 0 else None))
            ax.errorbar(x, p, yerr=[[p - lo], [hi - p]], color="black", capsize=2, lw=0.7)
            ax.text(x, hi + 0.015, f"{k}/{n}", ha="center", va="bottom", fontsize=6.5)
    ax.axhline(0.25, color="grey", lw=0.8, ls="--")
    ax.text(-0.45, 0.22, "chance", color="grey", fontsize=7, va="top")
    ax.set_xticks(range(3)); ax.set_xticklabels([g[1] for g in groups], fontsize=7)
    ax.set_ylabel("accuracy (forced answer)"); ax.set_ylim(0, 1.06)
    ax.set_title("Q4  Inkling passes (NATIVE exact route, k=5-8, n=80/cell):\nmore passes help both writing and reading", fontsize=10)
    ax.legend(fontsize=6.8, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False,
              title="Inkling 2 Mini varloop (vLLM); 1 pass is off the 3-pass training distribution", title_fontsize=6.5)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 4, figsize=(22, 8.2), gridspec_kw={'width_ratios': [1.1, 1.1, 1.1, 0.8]})
    q1(axes[0]); q2(axes[1]); q3(axes[2])
    if (R / 'loops/native/forced_pre_rows.jsonl').exists():
        q4(axes[3])
    else:
        axes[3].axis('off')
    fig.suptitle("Synthetic in-context multi-hop lookups (4 parallel chains, options A-D), temperature 0. "
                 "Text route = OpenRouter assistant prefill; exact route = token replay. Bars/points: Wilson 95% on rows. "
                 "Q4 = native exact-token route (Milly, results/loops/native).\nQ1 full-CoT lines are offset by +/-0.01 so both stay visible (both 30/30 at every k).", fontsize=8.5, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    fig.savefig(OUT / "fig_answers.png", dpi=150)
    with open(OUT / "answers_numbers.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(ROWS[0]))
        wr.writeheader(); wr.writerows(ROWS)
    print(f"wrote {OUT/'fig_answers.png'} and {len(ROWS)} rows")


if __name__ == "__main__":
    main()
