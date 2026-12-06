"""Sample deck figures F1a-F1c for the key idea: the answer is the last written
entity, looked up in the current context.

All values are read from committed rows or numbers files (no model calls, no
simulation):

  F1a  results/injection/extensions/conflict/conflict.csv           (tab B, 2x2 conflict test)
  F1b  results/injection/headline/headline.csv                       (Inkling, Qwen3-32B, Qwen3-1.7B exact)
       results/injection/text_route/e4_scale/preanswer_scored.csv    (Qwen3-14B, -30B-A3B, 3.5-9B)
       results/injection/extensions/figpack/numbers.csv (F3 rows)    (single false step, continue)
  F1c  results/injection/extensions/figpack/numbers.csv (F1 rows)    (Inkling, Qwen3-32B/14B, 3.5-9B)
       results/injection/extensions/visible/visible.csv              (Llama 3.3 70B, Phi-4)
       results/injection/extensions/otherfam/by_condition.csv        (GLM-4.5-air)

Files under results/injection/extensions/ fall back to tab B's branch if they
are missing from the working tree.

Run: python3 -m src.eval.plot_sample_f1
Writes results/final/figs/samples/f1{a,b,c}_*.{png,pdf}
"""
from __future__ import annotations

import io
import math
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/final/figs/samples"
TAB_B = "origin/claude/charming-brahmagupta-z40xxc"

INK = "#191919"
GRAY = "#666666"
GRID = "#e6e6e6"
BLUE_L, BLUE_M, BLUE_D = "#84b9f3", "#257de0", "#0f4a96"
RED = "#c4362f"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": GRAY,
    "xtick.color": GRAY,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 200,
})


def read_csv(rel: str) -> pd.DataFrame:
    p = ROOT / rel
    if p.exists():
        return pd.read_csv(p)
    txt = subprocess.run(["git", "-C", str(ROOT), "show", f"{TAB_B}:{rel}"],
                         check=True, capture_output=True, text=True).stdout
    return pd.read_csv(io.StringIO(txt))


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def header(fig, title: str, subtitle: str) -> None:
    fig.text(0.015, 0.965, title, ha="left", va="top", fontsize=17,
             fontweight="bold", color=INK)
    fig.text(0.015, 0.895, subtitle, ha="left", va="top", fontsize=9.5,
             color=GRAY, linespacing=1.45)


def style_x_pct(ax) -> None:
    ax.set_xlim(-2, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def save(fig, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / f"{stem}.png")


def dot(ax, x, y, k, n, color, marker="o", filled=True, size=9, zorder=3):
    lo, hi = wilson(k, n)
    ax.plot([lo * 100, hi * 100], [y, y], color=color, lw=2,
            solid_capstyle="round", zorder=zorder - 1)
    ax.plot([x * 100], [y], marker=marker, ms=size, color=color,
            mfc=color if filled else "white", mec="white" if filled else color,
            mew=1.6 if filled else 2, zorder=zorder)


# --------------------------------------------------------------------------- F1a
def fig_f1a() -> None:
    rel = "results/injection/extensions/conflict/conflict.csv"
    d = read_csv(rel)
    d = d[d["mode"] == "force"].set_index(["model", "arm"])
    rows = [  # (arm, label, column counted, what the rule predicts)
        ("text", "Last written entity false\n(context unchanged)", "foil", "follows the false entity"),
        ("ctx", "Context fact swapped\n(written steps true)", "foil", "follows the swapped fact"),
        ("both", "Both: false entity, and its\nfact swapped to a third chain", "third", "picks the third option"),
        ("early", "Earlier step false\n(last step true)", "gold", "stays correct"),
    ]
    models = [("inkling", "Inkling 2 Mini", BLUE_M, 0.14),
              ("qwen32b", "Qwen3-32B", RED, -0.14)]
    fig, ax = plt.subplots(figsize=(12, 6.75))
    fig.subplots_adjust(left=0.25, right=0.80, top=0.74, bottom=0.11)
    for i, (arm, label, col, pred) in enumerate(rows):
        y = len(rows) - 1 - i
        for m, mname, colr, off in models:
            r = d.loc[(m, arm)]
            k, n = int(r[col]), int(r["n"])
            dot(ax, k / n, y + off, k, n, colr)
        # rule prediction in the right margin
        ks = [int(d.loc[(m, arm)][col]) for m, *_ in models]
        ns = [int(d.loc[(m, arm)]["n"]) for m, *_ in models]
        ax.text(1.02, y, f"{pred}\n{ks[0]}/{ns[0]}  ·  {ks[1]}/{ns[1]}",
                transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=10, color=GRAY, linespacing=1.4)
    tot = [sum(int(d.loc[(m, a)][c]) for m, *_ in models) for a, _, c, _ in rows]
    pmin, pmax = min(tot), max(tot)
    # old value in the both arm (foil count)
    old = sum(int(d.loc[(m, "both")]["foil"]) for m, *_ in models)
    old_n = sum(int(d.loc[(m, "both")]["n"]) for m, *_ in models)
    ax.text(2.2, 1.0, f"false entity's old value: {old}/{old_n} (both models)",
            ha="left", va="center", fontsize=10, color=INK, zorder=4,
            bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
    ax.plot([0], [1], marker="o", ms=7, color=GRAY, mec="white", zorder=3)
    ax.axvline(25, color=GRAY, lw=0.9, ls=":", zorder=1)
    ax.text(25.8, 3.42, "chance (4 options)", fontsize=8.5, color=GRAY, va="center")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[1] for r in rows][::-1], fontsize=11)
    ax.set_ylim(-0.55, 3.55)
    style_x_pct(ax)
    ax.set_xlabel("forced answer matches the rule's prediction  (dot = share, line = Wilson 95% CI)",
                  color=GRAY, fontsize=10)
    handles = [Line2D([], [], marker="o", ls="", ms=9, color=c, mec="white", label=n)
               for _, n, c, _ in models]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2,
              frameon=False, fontsize=10.5, handletextpad=0.3, columnspacing=1.5)
    header(fig,
           "The answer is the last written entity, looked up in the current context",
           "Rule: read the last written entity, look up its fact in the prompt. It predicts all four cells: "
           f"{pmin}–{pmax} of 40 forced answers per test (n=20 per model per cell).\n"
           "Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra · text route (OpenRouter prefill), T=0, forced answer · "
           "same 20 frozen held-out items, k=5–8,\nsteps 1..k−1 written true · "
           f"source: {rel} (tab B, run 'conflict') · 95% Wilson intervals")
    save(fig, "f1a_conflict_2x2")


# --------------------------------------------------------------------------- F1b
def fig_f1b() -> None:
    rel_h = "results/injection/headline/headline.csv"
    rel_e = "results/injection/text_route/e4_scale/preanswer_scored.csv"
    rel_n = "results/injection/extensions/figpack/numbers.csv"
    h = read_csv(rel_h)
    h = h[h["figure"].astype(str) == "1"]

    def from_headline(model, cohort, arm):
        r = h[(h.model == model) & (h.cohort == cohort) & (h.arm == arm)].iloc[0]
        n = int(r.n_rows)
        return int(round(float(r.estimate) * n)), n

    rows = []  # (label, (k,n) last, (k,n) earlier, (k,n) continue or None)
    e = read_csv(rel_e)
    e = e[(e.arm.astype(str).str.lower() == "false") & (e.clean_cut == 1)
          & (e.outcome != "parse_fail")]
    names = {"qwen14b": "Qwen3-14B", "qwen30a3b": "Qwen3-30B-A3B", "qwen35_9b": "Qwen3.5-9B"}
    nm = read_csv(rel_n)
    f3 = nm[(nm.figure == "F3") & (nm.condition == "inject_false")].set_index("model")

    def cont(model):
        r = f3.loc[model]
        return int(r.correct_or_count), int(r.n)

    rows.append(("Qwen3-32B", from_headline("Qwen3-32B", "pooled3", "false_d1"),
                 from_headline("Qwen3-32B", "pooled3", "false_d2plus"), cont("Qwen3-32B")))
    for key in ["qwen30a3b", "qwen14b", "qwen35_9b"]:
        s = e[e.model == key]
        d1, d2 = s[s.d == 1], s[s.d >= 2]
        rows.append((names[key], (int(d1.followed.sum()), len(d1)),
                     (int(d2.followed.sum()), len(d2)), None))
    rows.append(("Qwen3-1.7B (exact replay)",
                 from_headline("Qwen3-1.7B", "heldout_k3-5_22items", "false_d1"),
                 from_headline("Qwen3-1.7B", "heldout_k3-5_22items", "false_d2plus"), None))
    rows.append(("Inkling 2 Mini", from_headline("Inkling 2 Mini", "pooled3", "false_d1"),
                 from_headline("Inkling 2 Mini", "pooled3", "false_d2plus"), cont("Inkling")))

    fig, ax = plt.subplots(figsize=(12, 6.75))
    fig.subplots_adjust(left=0.20, right=0.80, top=0.70, bottom=0.10)
    nrow = len(rows)
    for i, (lab, last, early, cnt) in enumerate(rows):
        y = nrow - 1 - i
        dot(ax, last[0] / last[1], y, *last, BLUE_D)
        dot(ax, early[0] / early[1], y, *early, BLUE_L)
        if cnt:
            dot(ax, cnt[0] / cnt[1], y - 0.22, *cnt, BLUE_M, marker="D", filled=False, size=7)
        txt = f"last {last[0]}/{last[1]}\nearlier {early[0]}/{early[1]}"
        if cnt:
            txt += f"\ncontinue {cnt[0]:,}/{cnt[1]:,}"
        ax.text(1.02, y - (0.1 if cnt else 0), txt, transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=9, color=GRAY, linespacing=1.3)
    # key direct labels
    q_last = rows[0][1]
    ax.text(q_last[0] / q_last[1] * 100, nrow - 1 + 0.3, f"{100 * q_last[0] / q_last[1]:.0f}%",
            ha="center", va="bottom", fontsize=10, color=INK)
    ik = rows[-1]
    ax.text(ik[1][0] / ik[1][1] * 100, 0.3, f"{100 * ik[1][0] / ik[1][1]:.0f}%",
            ha="center", va="bottom", fontsize=10, color=INK)
    ax.text(ik[3][0] / ik[3][1] * 100 + 3.5, -0.22, f"{100 * ik[3][0] / ik[3][1]:.1f}%",
            ha="left", va="center", fontsize=10, color=INK)
    q = rows[0][3]
    ax.text(q[0] / q[1] * 100 + 3.5, nrow - 1 - 0.22, f"{100 * q[0] / q[1]:.1f}%",
            ha="left", va="center", fontsize=10, color=INK)
    ax.axvline(0, color=GRAY, lw=0.9, ls=":", zorder=1)
    ax.set_yticks(range(nrow))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=11)
    ax.set_ylim(-0.6, nrow - 0.45)
    style_x_pct(ax)
    ax.set_xlabel("answer = the false step's option  (dot = share, line = Wilson 95% CI)",
                  color=GRAY, fontsize=10)
    handles = [
        Line2D([], [], marker="o", ls="", ms=9, color=BLUE_D, mec="white",
               label="last written step false, forced answer"),
        Line2D([], [], marker="o", ls="", ms=9, color=BLUE_L, mec="white",
               label="an earlier step false (d≥2), forced answer"),
        Line2D([], [], marker="D", ls="", ms=7, color=BLUE_M, mfc="white", mew=2,
               label="one false step, model keeps reasoning"),
    ]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=3,
              frameon=False, fontsize=9.5, handletextpad=0.3, columnspacing=1.2)
    header(fig,
           "A false last step steers the forced answer; a false earlier step almost never does",
           "Earlier-step edits: ≤1% on the text route, 1/36 on exact Qwen3-1.7B. Left to keep reasoning after one false step, "
           "models end on the false answer\n1.8% (Qwen3-32B) to 5.9% (Inkling). "
           "Text route (OpenRouter prefill) except Qwen3-1.7B (exact token replay, k=3–5, 22 items). "
           "Inkling/Qwen3-32B: headline.csv cohort\n'pooled3' (k=1–8, unfiltered; leak-filtered k=5–8 gives 69% / 98%). "
           "Qwen3-14B/30B-A3B/3.5-9B: e4_scale clean cuts, parse failures excluded.\n"
           "Continue: figpack numbers.csv F3. 95% Wilson intervals on rows.")
    save(fig, "f1b_false_step_by_position")


# --------------------------------------------------------------------------- F1c
def fig_f1c() -> None:
    rel_n = "results/injection/extensions/figpack/numbers.csv"
    rel_v = "results/injection/extensions/visible/visible.csv"
    rel_g = "results/injection/extensions/otherfam/by_condition.csv"
    nm = read_csv(rel_n)
    f1 = nm[nm.figure == "F1"]
    data = {}  # label -> (cut k,n), (fresh k,n), cohort note
    for m in ["Inkling", "Qwen3-32B", "Qwen3-14B", "Qwen3.5-9B"]:
        s = f1[f1.model == m].set_index("condition")
        data[m] = ((int(s.loc["cut", "correct_or_count"]), int(s.loc["cut", "n"])),
                   (int(s.loc["fresh", "correct_or_count"]), int(s.loc["fresh", "n"])))
    v = read_csv(rel_v)
    v = v[v.hops_left == 3]
    for key, lab in [("meta-llama/llama-3.3-70b", "Llama 3.3 70B"), ("microsoft/phi-4", "Phi-4")]:
        s = v[v.model.str.startswith(key)].set_index("arm")
        data[lab] = ((int(s.loc["cut", "correct"]), int(s.loc["cut", "n"])),
                     (int(s.loc["fresh", "correct"]), int(s.loc["fresh", "n"])))
    g = read_csv(rel_g)
    g = g[(g.model == "z-ai/glm-4.5-air") & (g.remaining == 3)].set_index("condition")
    data["GLM-4.5-Air"] = ((int(g.loc["cut", "correct"]), int(g.loc["cut", "n"])),
                           (int(g.loc["fresh", "correct"]), int(g.loc["fresh", "n"])))
    disp = {"Inkling": "Inkling 2 Mini"}
    order = sorted(data, key=lambda m: data[m][1][0] / data[m][1][1] - data[m][0][0] / data[m][0][1],
                   reverse=True)
    fig, ax = plt.subplots(figsize=(12, 6.75))
    fig.subplots_adjust(left=0.16, right=0.82, top=0.72, bottom=0.10)
    gaps = []
    for i, m in enumerate(order):
        y = len(order) - 1 - i
        (kc, nc), (kf, nf) = data[m]
        dot(ax, kc / nc, y + 0.13, kc, nc, BLUE_L)
        dot(ax, kf / nf, y - 0.13, kf, nf, BLUE_D)
        gap = 100 * (kf / nf - kc / nc)
        gaps.append(gap)
        ax.text(1.02, y, f"+{gap:.0f} pp", transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=11, color=INK, fontweight="bold")
        ax.text(1.12, y, f"{kc}/{nc} → {kf}/{nf}", transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=9, color=GRAY)
    ax.text(1.02, len(order) - 0.35, "fresh − cut", transform=ax.get_yaxis_transform(),
            ha="left", va="bottom", fontsize=9, color=GRAY)
    ax.axvline(25, color=GRAY, lw=0.9, ls=":", zorder=0)
    ax.text(25.8, -0.62, "chance (4 options)", fontsize=8.5, color=GRAY, va="center")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([disp.get(m, m) for m in order][::-1], fontsize=11)
    ax.set_ylim(-0.8, len(order) - 0.4)
    style_x_pct(ax)
    ax.set_xlabel("accuracy, 3 hops left  (dot = share, line = Wilson 95% CI)", color=GRAY, fontsize=10)
    handles = [
        Line2D([], [], marker="o", ls="", ms=9, color=BLUE_L, mec="white",
               label="own chain cut with 3 hops left, forced answer"),
        Line2D([], [], marker="o", ls="", ms=9, color=BLUE_D, mec="white",
               label="the same 3 hops asked as a fresh question"),
    ]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2,
              frameon=False, fontsize=10, handletextpad=0.3, columnspacing=1.5)
    header(fig,
           f"A model's own half-written chain answers worse than a fresh question, in all 7 models",
           f"Gap +{min(gaps):.0f} to +{max(gaps):.0f} pp (unpaired, from counts). Lookup puzzles, frozen held-out k=5–8; "
           "text route (OpenRouter prefill), T=0; n = 40–70 per arm.\n"
           "Inkling@PrimeIntellect, Qwen3-32B/14B@DeepInfra, Qwen3.5-9B@PrimeIntellect: figpack numbers.csv F1 "
           "(fresh restricted to items with a cut).\nLlama 3.3 70B@Groq, Phi-4@DeepInfra: extensions/visible/visible.csv. "
           "GLM-4.5-Air@Z.AI: extensions/otherfam/by_condition.csv\n(11 unparsed cut outputs counted wrong). "
           "95% Wilson intervals on rows.")
    save(fig, "f1c_cut_vs_fresh")


def main() -> None:
    fig_f1a()
    fig_f1b()
    fig_f1c()


if __name__ == "__main__":
    main()
