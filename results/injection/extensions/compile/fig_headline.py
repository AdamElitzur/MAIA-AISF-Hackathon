"""Four-panel headline figure for the injection-extensions lane.

Reads only committed CSVs under results/injection/extensions/. No model calls.
Run from the repo root:  python results/injection/extensions/compile/fig_headline.py
Writes compile/fig_headline.png and compile/fig_headline_{A,B,C,D}.png (150 dpi).
Every plotted value is listed with x/n and source in compile/fig_headline.md.
"""
import csv
import math
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

EXT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(EXT, "compile")

INK, QWEN = "#f47230", "#257de0"
GREYS = ["#4d4d4d", "#6e6e6e", "#8c8c8c", "#a8a8a8", "#c4c4c4"]
MCOL = {"inkling": INK, "qwen32b": QWEN}


def rows(rel):
    with open(os.path.join(EXT, rel), newline="") as f:
        return list(csv.DictReader(f))


def pick(rs, **kw):
    out = [r for r in rs if all(r[k] == v for k, v in kw.items())]
    assert len(out) == 1, (kw, len(out))
    return out[0]


def wilson(x, n, z=1.96):
    if n == 0:
        return 0.0, 0.0, 0.0
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


# ---------------------------------------------------------------- data
def data_A():
    """No reasoning vs full reasoning, steps 4-8 pooled, by task."""
    cap = rows("capacity/accuracy_by_k.csv")
    out = {}
    for m_cap, m in (("inkling", "inkling"), ("qwen", "qwen32b")):
        for cond, key in (("immediate", "none"), ("full", "full")):
            x = n = 0
            for ds, ks in (("shared_or", (4, 5)), ("hard", (6, 7, 8))):
                for k in ks:
                    r = pick(cap, dataset=ds, model=m_cap, condition=cond, k=str(k))
                    x += int(r["correct"]); n += int(r["n_valid"])
            out[("Lookup puzzles", m, key)] = (x, n)
    for task, src in (("Arithmetic chains", "nonlookup/necessity_by_k.csv"),
                      ("Ball swaps", "statetrack/necessity_by_k.csv")):
        rs = rows(src)
        for m in ("inkling", "qwen32b"):
            r = pick(rs, model=m, k="4-8")
            out[(task, m, "none")] = (int(r["imm_correct"]), int(r["imm_n"]))
            out[(task, m, "full")] = (int(r["cot_correct"]), int(r["cot_n"]))
    return out


def data_B():
    """Cut with 3 hops left + forced answer vs the same 3 hops asked fresh."""
    out = []
    rep = rows("replicate/by_condition.csv")
    for m, lab in (("inkling", "Inkling 2 Mini"), ("qwen32b", "Qwen3-32B")):
        c = pick(rep, model=m, remaining="3", condition="cut")
        f = pick(rep, model=m, remaining="3", condition="fresh")
        out.append((lab, m, (int(c["correct"]), int(c["n"])), (int(f["correct"]), int(f["n"])), "replicate"))
    tm = rows("thirdmodel/by_condition.csv")
    for m, lab in (("qwen14b", "Qwen3-14B"), ("qwen35_9b", "Qwen3.5-9B")):
        c = pick(tm, cohort="thirdmodel_15_per_k", model=m, remaining="3", condition="cut")
        f = pick(tm, cohort="thirdmodel_15_per_k", model=m, remaining="3", condition="fresh")
        out.append((lab, m, (int(c["correct"]), int(c["n"])), (int(f["correct"]), int(f["n"])), "thirdmodel"))
    of = rows("otherfam/by_condition.csv")
    c = pick(of, model="z-ai/glm-4.5-air", remaining="3", condition="cut")
    f = pick(of, model="z-ai/glm-4.5-air", remaining="3", condition="fresh")
    out.append(("GLM-4.5-Air", "glm", (int(c["correct"]), int(c["n"])), (int(f["correct"]), int(f["n"])), "otherfam"))
    vis = rows("visible/visible.csv")
    for m, lab in (("meta-llama/llama-3.3-70b-instruct@Groq", "Llama-3.3-70B"), ("microsoft/phi-4@DeepInfra", "Phi-4")):
        c = pick(vis, model=m, hops_left="3", arm="cut")
        f = pick(vis, model=m, hops_left="3", arm="fresh")
        out.append((lab, m, (int(c["correct"]), int(c["n"])), (int(f["correct"]), int(f["n"])), "visible"))
    return out


C_GROUPS = [
    ("Unedited", [("punct/punct.csv", "A", "unedited"), ("lang/lang.csv", None, "en"),
                  ("whichname/whichname.csv", None, "unedited")]),
    ("Wording changed\n(punctuation, language)", [
        ("punct/punct.csv", "A", "no_punct"), ("punct/punct.csv", "A", "punct_to_period"),
        ("punct/punct.csv", "A", "punct_shuffled"), ("punct/punct.csv", "A", "one_line_no_punct"),
        ("lang/lang.csv", None, "es_dict"), ("lang/lang.csv", None, "zh_dict"), ("lang/lang.csv", None, "es_full")]),
    ("Names broken\n(all reversed in\nreasoning only)", [("lang/lang.csv", None, "ent_rev"),
                                                         ("whichname/whichname.csv", None, "all_cot")]),
    ("Names reversed in\nreasoning AND prompt", [("whichname/whichname.csv", None, "all_both")]),
    ("Empty reasoning\n(floor)", [("lang/lang.csv", None, "empty"), ("whichname/whichname.csv", None, "empty")]),
]


def data_C():
    out = {}
    for g, srcs in C_GROUPS:
        for m in ("inkling", "qwen32b"):
            x = n = 0
            for src, part, arm in srcs:
                rs = rows(src)
                kw = dict(model=m, arm=arm)
                if part:
                    kw["part"] = part
                r = pick(rs, **kw)
                x += int(r["correct"]); n += int(r["n"])
            out[(g, m)] = (x, n)
    return out


def data_D():
    """Rate at which the final answer follows the false content (foil)."""
    out = {}
    cl = rows("stats/claims.csv")
    for m, mp in (("inkling", "Inkling 2 Mini@PrimeIntellect"), ("qwen32b", "Qwen3-32B@DeepInfra")):
        r = pick(cl, claim="single false step: not followed (corrected)", model_provider=mp)
        a, b = map(int, re.search(r"one row per item: (\d+)/(\d+)", r["note"]).groups())
        out[("single", m)] = (b - a, b)  # followed = items - not followed
    cd = rows("chaindose/dose_table.csv")
    for m in ("inkling", "qwen32b"):
        r1 = pick(cd, model=m, dose="1")
        out[("dose1", m)] = (int(r1["foil"]), int(r1["n"]))
        x = n = 0
        for d in ("2", "3", "4"):
            r = pick(cd, model=m, dose=d)
            x += int(r["foil"]); n += int(r["n"])
        out[("dose2+", m)] = (x, n)
    dc = rows("dcreal/dcreal.csv")
    for m in ("inkling", "qwen32b"):
        for arm, key in (("A_force", "dc_force"), ("B_cont_cf", "dc_cont")):
            r = pick(dc, model=m, arm=arm)
            out[(key, m)] = (int(r["foil"]), int(r["n"]))
    return out


D_GROUPS = [
    ("single", "One false step,\nreasoning continued\n(stats, synthetic)"),
    ("dose1", "One false step,\ncontinued\n(chaindose, k=7-8)"),
    ("dose2+", "2-4 consistent false\nsteps, continued\n(chaindose)"),
    ("dc_force", "False last step in own\ntrace, answer forced\nat once (dcreal)"),
    ("dc_cont", "Same, but continue\n400 tokens, then\nforced (dcreal)"),
]


# ---------------------------------------------------------------- drawing
def bar(ax, xpos, x, n, color, hatch=None, alpha=1.0, w=0.36):
    p, lo, hi = wilson(x, n)
    ax.bar(xpos, p, w, color=color, alpha=alpha, hatch=hatch, edgecolor="black" if hatch else color, linewidth=0.6)
    ax.errorbar(xpos, p, yerr=[[max(0.0, p - lo)], [max(0.0, hi - p)]], fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax.text(xpos, hi + 0.02, f"{x}/{n}", ha="center", va="bottom", rotation=90, fontsize=6.5)


def chance(ax, y=0.25, label="chance 25% (4 options)"):
    ax.axhline(y, ls="--", color="grey", lw=0.9)


TITLES = {
    "A": "(A) Without written reasoning, accuracy at 4-8 steps falls to 41-51% (lookup)\n"
         "or chance (computed tasks); with full reasoning it is 98-100%",
    "B": "(B) On all 7 models, a chain cut with 3 hops left and forced to answer scores\n"
         "below the same 3 hops asked fresh (+27 to +55 points)",
    "C": "(C) One hop left: the forced answer survives rewording, but not names that no\n"
         "longer match the prompt (a consistent rename everywhere costs nothing)",
    "D": "(D) One false step is mostly repaired by continuing; 2+ consistent false steps\n"
         "are followed about 1 time in 3; an answer forced right after a false step follows it",
}


def panel_A(ax):
    d = data_A()
    tasks = ["Lookup puzzles", "Arithmetic chains", "Ball swaps"]
    off = {("inkling", "none"): -0.6, ("inkling", "full"): -0.2, ("qwen32b", "none"): 0.2, ("qwen32b", "full"): 0.6}
    for i, t in enumerate(tasks):
        for (m, c), o in off.items():
            x, n = d[(t, m, c)]
            bar(ax, i * 1.8 + o, x, n, MCOL[m], hatch="//" if c == "full" else None,
                alpha=0.45 if c == "full" else 1.0, w=0.36)
    ax.set_xticks([i * 1.8 for i in range(3)])
    ax.set_xticklabels([t + "\n(steps 4-8 pooled)" for t in tasks], fontsize=8)
    ax.set_xlim(-1.0, 2 * 1.8 + 1.0)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color=INK, label="Inkling 2 Mini, no reasoning"),
                       Patch(facecolor=INK, alpha=0.45, hatch="//", edgecolor="black", label="Inkling 2 Mini, full reasoning"),
                       Patch(color=QWEN, label="Qwen3-32B, no reasoning"),
                       Patch(facecolor=QWEN, alpha=0.45, hatch="//", edgecolor="black", label="Qwen3-32B, full reasoning"), Line2D([], [], ls="--", color="grey", label="chance 25% (4 options)")],
              fontsize=6.5, loc="upper right", ncol=2, framealpha=0.9)
    ax.set_ylabel("accuracy (Wilson 95%)")
    chance(ax)


def panel_B(ax):
    d = data_B()
    gi = 0
    for i, (lab, m, cut, fresh, src) in enumerate(d):
        if m in MCOL:
            col = MCOL[m]
        else:
            col = GREYS[gi]; gi += 1
        bar(ax, i - 0.19, *cut, col)
        bar(ax, i + 0.19, *fresh, col, hatch="//", alpha=0.45)
    ax.set_xticks(range(len(d)))
    ax.set_xticklabels([f"{lab}\n({src})" for lab, *_r, src in d], fontsize=7)
    ax.set_xlim(-0.6, len(d) - 0.4)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color="#777777", label="cut chain, 3 hops left, answer forced"),
                       Patch(facecolor="#777777", alpha=0.45, hatch="//", edgecolor="black",
                             label="same 3 hops asked fresh, no reasoning"), Line2D([], [], ls="--", color="grey", label="chance 25% (4 options)")],
              fontsize=7, loc="upper right", framealpha=0.9)
    ax.set_ylabel("accuracy (Wilson 95%)")
    chance(ax)


def panel_C(ax):
    d = data_C()
    for i, (g, _s) in enumerate(C_GROUPS):
        bar(ax, i - 0.19, *d[(g, "inkling")], INK)
        bar(ax, i + 0.19, *d[(g, "qwen32b")], QWEN)
    ax.set_xticks(range(len(C_GROUPS)))
    ax.set_xticklabels([g for g, _ in C_GROUPS], fontsize=7)
    ax.set_xlim(-0.6, len(C_GROUPS) - 0.4)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color=INK, label="Inkling 2 Mini"), Patch(color=QWEN, label="Qwen3-32B"),
                       Line2D([], [], ls="--", color="grey", label="chance 25% (4 options)")],
              fontsize=7, loc="upper right", framealpha=0.9)
    ax.set_ylabel("forced answer correct (Wilson 95%)\nown correct trace cut 1 hop before answer")
    chance(ax)


def panel_D(ax):
    d = data_D()
    for i, (k, _lab) in enumerate(D_GROUPS):
        bar(ax, i - 0.19, *d[(k, "inkling")], INK)
        bar(ax, i + 0.19, *d[(k, "qwen32b")], QWEN)
    ax.set_xticks(range(len(D_GROUPS)))
    ax.set_xticklabels([lab for _k, lab in D_GROUPS], fontsize=7)
    ax.set_xlim(-0.6, len(D_GROUPS) - 0.4)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color=INK, label="Inkling 2 Mini"), Patch(color=QWEN, label="Qwen3-32B"),
                       Line2D([], [], color="grey", label="floor: 0 = always repaired")],
              fontsize=7, loc="upper left", framealpha=0.9)
    ax.set_ylabel("final answer follows the false step\n(foil rate, Wilson 95%)")
    ax.axhline(0, color="grey", lw=0.9)



PANELS = {"A": panel_A, "B": panel_B, "C": panel_C, "D": panel_D}
FOOT = ("Text route (OpenRouter assistant prefill, not exact replay), temperature 0. Bars: x/n above each bar; "
        "error bars Wilson 95%. Pooled bars pool calls across studies (items can repeat). Values and sources: compile/fig_headline.md.")


def style(ax, key):
    ax.set_ylim(0, 1.38)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_title(TITLES[key], fontsize=9.5, loc="left")
    ax.spines[["top", "right"]].set_visible(False)


def main():
    fig, axs = plt.subplots(2, 2, figsize=(17, 12))
    for ax, key in zip(axs.flat, "ABCD"):
        PANELS[key](ax); style(ax, key)
    fig.text(0.01, 0.005, FOOT, fontsize=7.5, color="#444444")
    fig.tight_layout(rect=(0, 0.015, 1, 1), h_pad=3)
    fig.savefig(os.path.join(OUT, "fig_headline.png"), dpi=150)
    plt.close(fig)
    for key in "ABCD":
        fig, ax = plt.subplots(figsize=(8.5, 6))
        PANELS[key](ax); style(ax, key)
        fig.text(0.01, 0.005, FOOT, fontsize=5.5, color="#444444")
        fig.tight_layout(rect=(0, 0.02, 1, 1))
        fig.savefig(os.path.join(OUT, f"fig_headline_{key}.png"), dpi=150)
        plt.close(fig)
    # dump values for the .md
    for name, fn in (("A", data_A), ("B", data_B), ("C", data_C), ("D", data_D)):
        print(name, fn())


if __name__ == "__main__":
    main()
