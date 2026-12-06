"""Headline figures: python -m src.eval.headline  (outputs to results/injection/headline/)"""
import csv, json, subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(".runs")
OUT = Path("results/injection/headline")
SETS = ["adam_heldout_pre", "hard_pre", "shared_or_pre"]
EXACT = "results/replay/qwen17-heldout-preanswer/scores.jsonl"
COL = {"Qwen3-32B": "#0072B2", "Inkling 2 Mini": "#D55E00", "Qwen3-1.7B": "#009E73"}
NB, SEED = 2000, 0
ROWS = []


def L(p):
    return [json.loads(l) for l in open(p)]


def add(**kw):
    ROWS.append(kw)


def model_name(m):
    return "Qwen3-32B" if "qwen3-32b" in m else "Inkling 2 Mini"


def wilson(x, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = x / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


def boot_rate(units, rng):
    """units: dict unit -> (successes, trials). Item bootstrap of pooled rate."""
    keys = list(units)
    s = np.array([units[k][0] for k in keys], float)
    t = np.array([units[k][1] for k in keys], float)
    est = s.sum() / t.sum()
    idx = rng.integers(0, len(keys), (NB, len(keys)))
    ts = t[idx].sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        b = s[idx].sum(1) / ts
    b = b[ts > 0]
    return est, *np.percentile(b, [2.5, 97.5])


# ---------------- Fig 1 data ----------------
def text_units():
    """returns {(model, arm): {cohort: {item: [succ, trials]}}}, plus excluded counts"""
    U = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0, 0])))
    excl = defaultdict(lambda: [0, 0])  # (model,arm) -> [excluded, total]
    for c in SETS:
        k = {i["id"]: i["k"] for i in L(R / c / "items.jsonl")}
        for r in L(R / c / "interventions.jsonl"):
            if r["op"] not in ("false_pre", "true_pre"):
                continue
            m = model_name(r["model"])
            if r["op"] == "true_pre":
                arm = "true"
            else:
                arm = "false_d1" if k[r["item_id"]] - r["hop"] == 1 else "false_d2plus"
            excl[(m, arm)][1] += 1
            if r["outcome"] in ("parse_fail", "not_found") or r.get("error"):
                excl[(m, arm)][0] += 1
                continue
            u = U[(m, arm)][c][r["item_id"]]
            u[0] += r["outcome"] == "followed"
            u[1] += 1
    return U, excl


ARMS = [("false_d1", "False step, d=1\n(last written step)"), ("false_d2plus", "False step, d≥2"),
        ("true", "True-step control")]
ARMN = dict(ARMS)


def fig1():
    U, excl = text_units()
    rng = np.random.default_rng(SEED)
    res = {}  # (model, arm) -> (est, lo, hi, n_rows, n_items)
    exclnote = {}
    for (m, arm), coh in U.items():
        pooled = {(c, i): tuple(v) for c, d in coh.items() for i, v in d.items()}
        est, lo, hi = boot_rate(pooled, rng)
        nr = sum(v[1] for v in pooled.values())
        res[(m, arm)] = (est, lo, hi, nr, len(pooled), "bootstrap95_items(2000,seed0)")
        add(model=m, route="text (OpenRouter prefill)", cohort="pooled3", arm=arm, x="", estimate=est, ci_lo=lo, ci_hi=hi,
            method="bootstrap95_items", n_rows=nr, n_items=len(pooled), figure=1)
        for c, d in coh.items():
            e, l, h = boot_rate({i: tuple(v) for i, v in d.items()}, rng)
            add(model=m, route="text (OpenRouter prefill)", cohort=c, arm=arm, x="", estimate=e, ci_lo=l, ci_hi=h,
                method="bootstrap95_items", n_rows=sum(v[1] for v in d.values()), n_items=len(d), figure=1)
        exclnote[(m, arm)] = excl[(m, arm)]
    # exact route
    sc = L_exact()
    for arm, sel in (("false_d1", lambda r: r["steps_remaining"] == 1 and r["intervention"] == "false_preanswer"),
                     ("true", lambda r: r["steps_remaining"] == 1 and r["intervention"] == "true_preanswer"),
                     ("false_d2plus", lambda r: r["steps_remaining"] > 1 and r["intervention"] == "false_preanswer"),
                     ("true_earlier", lambda r: r["steps_remaining"] > 1 and r["intervention"] == "true_preanswer")):
        rs = [r for r in sc if sel(r)]
        x = sum(r["answer"] == r["intended_foil"] for r in rs)
        items = len({r["item_id"] for r in rs})
        # Wilson over pairs (last-step: pairs == items)
        p, lo, hi = wilson(x, len(rs))
        res[("Qwen3-1.7B", arm)] = (p, lo, hi, len(rs), items, "Wilson95")
        add(model="Qwen3-1.7B", route="exact (token replay)", cohort="heldout_k3-5_22items", arm=arm, x="", estimate=p,
            ci_lo=lo, ci_hi=hi, method="wilson95", n_rows=len(rs), n_items=items, figure=1)
    # plot
    plt.rcParams.update({"font.size": 15})
    fig, ax = plt.subplots(figsize=(13, 7.8))
    models = ["Qwen3-32B", "Inkling 2 Mini", "Qwen3-1.7B"]
    hatch = {"Qwen3-32B": "", "Inkling 2 Mini": "", "Qwen3-1.7B": "//"}
    w = 0.26
    for j, m in enumerate(models):
        for i, (arm, _) in enumerate(ARMS):
            e, lo, hi, nr, ni, meth = res[(m, arm)]
            xx = i + (j - 1) * w
            ax.bar(xx, e, w * 0.92, color=COL[m], hatch=hatch[m], edgecolor="black", linewidth=1.5,
                   alpha=0.55 if arm == "true" else 1.0)
            ax.errorbar(xx, e, yerr=[[max(e - lo, 0)], [max(hi - e, 0)]], color="black", capsize=6, lw=2.5, capthick=2.5)
            ax.text(xx, -0.012, f"n={ni}", ha="center", va="top", fontsize=13)
    ax.set_xticks(range(3))
    ax.set_xticklabels([a[1] for a in ARMS], fontsize=15)
    ax.tick_params(axis="x", pad=26)
    ax.set_ylabel("Foil rate (answer follows the edited step)", fontsize=16)
    ax.set_ylim(0, 1.0)
    ax.grid(axis="y", alpha=0.3)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=COL[m], hatch=hatch[m], ec="black", lw=1.5) for m in models]
    labels = ["Qwen3-32B (text route; bootstrap CI)", "Inkling 2 Mini (text route; bootstrap CI)",
              "Qwen3-1.7B (exact token replay; Wilson CI)"]
    ax.legend(handles, labels, fontsize=14, loc="upper right", frameon=True)
    fig.suptitle("A forced answer reads off the last written step", fontsize=22, fontweight="bold", y=0.98)
    fig.text(0.5, 0.915, "Pre-answer foil injection, 3 held-out item sets pooled (text) / 22 items (exact). n = items per bar; "
             "bars: 95% CI.\nAll facts remain in the prompt. Text route = text-conditioned prefill, forced answer; exact = logit readout.",
             ha="center", va="top", fontsize=13)
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.09, right=0.98)
    save(fig, "fig1_last_step")
    return res, exclnote


def L_exact():
    p = Path(EXACT)
    if p.exists():
        return L(p)
    txt = subprocess.check_output(["git", "show", "origin/main:" + EXACT], text=True)
    return [json.loads(l) for l in txt.splitlines() if l.strip()]


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


# ---------------- Fig 2 ----------------
def fig2():
    rng = np.random.default_rng(SEED)
    out = {}
    plt.rcParams.update({"font.size": 15})
    fig, ax = plt.subplots(figsize=(12, 9))
    for m, d, lb in (("Qwen3-32B", "abl_pre_qwen3_32b", "lb_qwen3_32b"),
                     ("Inkling 2 Mini", "abl_pre_inkling2mini", "lb_inkling2mini")):
        rows = [r for r in L(R / d / "interventions.jsonl") if r["pred"] is not None]
        for op, ls, lab in (("pre_truncate", "-", "cut from end"), ("pre_delete", "--", "random words deleted")):
            xs, es, los, his = [], [], [], []
            for f in [0, 0.25, 0.5, 0.75, 1.0]:
                u = defaultdict(lambda: [0, 0])
                for r in rows:
                    if r["op"] == op and r["param"] == f:
                        u[r["item_id"]][0] += bool(r["correct"]); u[r["item_id"]][1] += 1
                e, lo, hi = boot_rate({k: tuple(v) for k, v in u.items()}, rng)
                xs.append(f); es.append(e); los.append(lo); his.append(hi)
                add(model=m, route="text (OpenRouter prefill)", cohort="ablation80", arm=op, x=f, estimate=e, ci_lo=lo,
                    ci_hi=hi, method="bootstrap95_items", n_rows=sum(v[1] for v in u.values()), n_items=len(u), figure=2)
            ax.plot(xs, es, ls, color=COL[m], lw=4, marker="o", ms=9, label=f"{m}: {lab}")
            ax.fill_between(xs, los, his, color=COL[m], alpha=0.18)
        nc = [r for r in L(R / lb / "traces.jsonl") if r.get("mode") == "no_cot"]
        u = {r["item_id"]: (int(bool(r["correct"])), 1) for r in nc}
        e, lo, hi = boot_rate(u, rng)
        add(model=m, route="text (OpenRouter prefill)", cohort="ablation80", arm="no_cot_floor", x="", estimate=e,
            ci_lo=lo, ci_hi=hi, method="bootstrap95_items", n_rows=len(nc), n_items=len(u), figure=2)
        ax.axhline(e, color=COL[m], ls=":", lw=3.5, label=f"{m}: no-CoT answer ({e:.2f})")
        out[m] = e
    ax.set_xlabel("Fraction of pre-answer CoT ablated", fontsize=16)
    ax.set_ylabel("Accuracy (forced answer)", fontsize=16)
    ax.set_ylim(0, 1.02); ax.set_xlim(-0.02, 1.02)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=13, loc="upper center", frameon=True, ncol=2, bbox_to_anchor=(0.5, -0.15))
    fig.suptitle("The end of the written reasoning carries the answer", fontsize=22, fontweight="bold", y=0.98)
    fig.text(0.5, 0.915, "Text-prefill route, 80 held-out items (rows with null pred excluded); shaded = 95% item-bootstrap CI.\n"
             "Dotted = immediate answer with no CoT. Facts stay in the prompt.", ha="center", va="top", fontsize=13)
    fig.subplots_adjust(top=0.82, bottom=0.27, left=0.09, right=0.98)
    save(fig, "fig2_ablation")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res, excl = fig1()
    fig2()
    cols = ["figure", "model", "route", "cohort", "arm", "x", "estimate", "ci_lo", "ci_hi", "method", "n_rows", "n_items"]
    with open(OUT / "headline.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for r in ROWS:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items() if k in cols})
    json.dump({f"{m}|{a}": v for (m, a), v in excl.items()}, open(OUT / "excluded_rows.json", "w"), indent=1)
    for k, v in res.items():
        print(k, [round(x, 3) if isinstance(x, float) else x for x in v])
    for k, v in excl.items():
        print("excluded", k, v)


if __name__ == "__main__":
    main()
