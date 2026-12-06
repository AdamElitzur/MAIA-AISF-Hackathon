"""Truncation cliff: accuracy vs fraction p of pre-answer CoT removed (text route).

Run: python -m src.eval.cliff   (writes results/injection/cliff/*, CLIFF.md)
Item bootstrap (resample items, ratio estimator over non-null forced answers), seed 0, 4000 draws.
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(".runs")
OUT = Path("results/injection/cliff")
NB = 4000
MODELS = {  # label: (fine run, ablation run, lb run, provider)
    "Inkling 2 Mini @PrimeIntellect": ("fine_trunc_inkling2mini", "abl_pre_inkling2mini", "lb_inkling2mini"),
    "Qwen3-32B @DeepInfra": ("fine_trunc_qwen3_32b", "abl_pre_qwen3_32b", "lb_qwen3_32b"),
}
COL = {"Inkling 2 Mini @PrimeIntellect": "#d1495b", "Qwen3-32B @DeepInfra": "#2e86ab"}


def rows(p):
    return [json.loads(l) for l in open(p)]


def acc(items, ids, d):
    """d: item -> list of (correct) for valid rows. ratio estimator over item ids."""
    c = n = 0
    for i in ids:
        v = d.get(i, ())
        c += sum(v)
        n += len(v)
    return c / n if n else float("nan")


def boot(ids, fn, rng):
    out = []
    for _ in range(NB):
        s = [ids[rng.randrange(len(ids))] for _ in ids]
        out.append(fn(s))
    out.sort()
    return out[int(.025 * NB)], out[int(.975 * NB)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    k_of = {i["id"]: i["k"] for i in rows(R / "lb_items.jsonl")}
    rng = random.Random(0)
    res = {}          # model -> {(op,p): dict}
    md = []
    csvrows = []
    for model, (fine, abl, lb) in MODELS.items():
        cond = defaultdict(lambda: defaultdict(list))  # (op,p) -> item -> [correct]
        counts = defaultdict(lambda: [0, 0])           # (op,p) -> [total, null]
        words = {}
        seen = set()
        src = defaultdict(set)
        for run in (fine, abl):
            for r in rows(R / run / "interventions.jsonl"):
                if r["op"] not in ("pre_truncate", "pre_delete") or r["error"]:
                    continue
                op, p = r["op"], r["param"]
                if run == abl and op == "pre_truncate" and p <= 0.25:
                    continue  # use the finer run for p<=0.25 (identical design)
                if run == abl and op == "pre_delete" and False:
                    pass
                src[(op, p)].add(run)
                counts[(op, p)][0] += 1
                if (op, p) == ("pre_truncate", 0.0):
                    seen.add(r["item_id"])
                    words[r["item_id"]] = r["edit_meta"]["n_words"]
                if r["pred"] is None:
                    counts[(op, p)][1] += 1
                    continue
                cond[(op, p)][r["item_id"]].append(bool(r["correct"]))
                if op == "pre_truncate" and p == 0:
                    words[r["item_id"]] = r["edit_meta"]["n_words"]
        # keep delete p=0 as the p=0 anchor for delete too (same as truncate 0): use truncate p=0
        cond[("pre_delete", 0.0)] = cond[("pre_truncate", 0.0)]
        counts[("pre_delete", 0.0)] = counts[("pre_truncate", 0.0)]
        floor = defaultdict(list)
        for r in rows(R / lb / "traces.jsonl"):
            if r["mode"] == "no_cot" and r["pred"] is not None:
                floor[r["item_id"]].append(bool(r["correct"]))
        ids = sorted(set(k_of) & seen & set(floor))
        mean_words = sum(words[i] for i in ids) / len(ids)
        fl = acc(None, ids, floor)
        flci = boot(ids, lambda s: acc(None, s, floor), rng)
        res[model] = dict(ids=ids, floor=(fl, *flci), mean_words=mean_words, series={}, byk={}, signif={})
        base = cond[("pre_truncate", 0.0)]
        for (op, p), d in sorted(cond.items()):
            if op == "pre_delete" and p == 0.0:
                pass
            a = acc(None, ids, d)
            lo, hi = boot(ids, lambda s: acc(None, s, d), rng)
            # paired difference vs p=0 (same bootstrap draw of items)
            dd = lambda s: acc(None, s, d) - acc(None, s, base)
            dlo, dhi = boot(ids, dd, rng)
            fd = lambda s: acc(None, s, d) - acc(None, s, floor)
            flo, fhi = boot(ids, fd, rng)
            tot, nul = counts[(op, p)]
            res[model]["series"][(op, p)] = dict(acc=a, lo=lo, hi=hi, d0=a - acc(None, ids, base), d0lo=dlo, d0hi=dhi,
                                                 vf=a - fl, vflo=flo, vfhi=fhi, n_rows=tot, n_null=nul,
                                                 n_valid=sum(len(d.get(i, ())) for i in ids), runs="+".join(sorted(src[(op, p)])))
            csvrows.append([model, op, p, round(a, 4), round(lo, 4), round(hi, 4), round(a - acc(None, ids, base), 4),
                            round(dlo, 4), round(dhi, 4), round(a - fl, 4), round(flo, 4), round(fhi, 4), tot, nul,
                            res[model]["series"][(op, p)]["n_valid"], len(ids)])
        # by k (truncate)
        for k in (5, 6, 7, 8):
            kid = [i for i in ids if k_of[i] == k]
            res[model]["byk"][k] = {}
            for (op, p), d in sorted(cond.items()):
                if op != "pre_truncate":
                    continue
                a = acc(None, kid, d)
                lo, hi = boot(kid, lambda s: acc(None, s, d), rng)
                res[model]["byk"][k][p] = (a, lo, hi)
                csvrows.append([model + f" k={k}", op, p, round(a, 4), round(lo, 4), round(hi, 4)] + [""] * 6 + [
                    "", "", sum(len(d.get(i, ())) for i in kid), len(kid)])
            fk = acc(None, kid, floor)
            res[model]["byk"][k]["floor"] = fk
        # significance: smallest p with paired CI upper < 0 (truncate / delete)
        for op in ("pre_truncate", "pre_delete"):
            sig = [p for (o, p), s in sorted(res[model]["series"].items()) if o == op and p > 0 and s["d0hi"] < 0]
            res[model]["signif"][op] = min(sig) if sig else None
    with open(OUT / "cliff_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "op", "p", "acc", "ci_lo", "ci_hi", "diff_vs_p0", "d0_lo", "d0_hi", "diff_vs_floor", "vf_lo",
                    "vf_hi", "rows", "null_pred", "valid_in_cohort", "items"])
        w.writerows(csvrows)
    figure(res)
    report(res)


def figure(res):
    fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
    for model, r in res.items():
        c = COL[model]
        short = model.split(" @")[0]
        for op, ls, lab in (("pre_truncate", "-", "truncate end"), ("pre_delete", "--", "random delete")):
            pts = [(p, s) for (o, p), s in sorted(r["series"].items()) if o == op]
            for j, xs in enumerate((lambda p: p, lambda p: p * r["mean_words"])):
                a = ax[0][j]
                x = [xs(p) for p, _ in pts]
                a.plot(x, [s["acc"] for _, s in pts], ls, color=c, marker="o", ms=3.5, label=f"{short}: {lab}")
                if op == "pre_truncate":
                    a.fill_between(x, [s["lo"] for _, s in pts], [s["hi"] for _, s in pts], color=c, alpha=.15, lw=0)
                else:
                    a.errorbar(x, [s["acc"] for _, s in pts], yerr=[[s["acc"] - s["lo"] for _, s in pts], [s["hi"] - s["acc"] for _, s in pts]],
                               fmt="none", ecolor=c, alpha=.4, capsize=2, lw=1)
        for j in (0, 1):
            ax[0][j].axhline(r["floor"][0], color=c, ls=":", lw=1.5)
            ax[0][j].text(0.3, r["floor"][0] - .035, f"{short} no-CoT floor", color=c, ha="right",
                          transform=ax[0][j].transAxes if False else ax[0][j].get_yaxis_transform(), fontsize=8)
    ax[0][0].set_xlabel("fraction p of pre-answer CoT removed")
    ax[0][1].set_xlabel("mean words removed (p x mean pre-answer words per model)")
    ax[0][0].set_title("A. Accuracy vs p (solid truncate, dashed delete; 95% CI)", fontsize=10)
    ax[0][1].set_title("A'. Same, x = words removed", fontsize=10)
    for a in ax[0]:
        a.set_ylabel("forced-answer accuracy"); a.set_ylim(0, 1.02); a.grid(alpha=.25)
    ax[0][0].legend(fontsize=7.5, loc="lower left")
    kc = {5: "#fdae61", 6: "#f46d43", 7: "#d73027", 8: "#7f0000"}
    for j, (model, r) in enumerate(res.items()):
        a = ax[1][j]
        for k in (5, 6, 7, 8):
            d = r["byk"][k]
            ps = sorted(p for p in d if p != "floor")
            a.plot(ps, [d[p][0] for p in ps], "-o", ms=3, color=kc[k], label=f"k={k}")
            a.fill_between(ps, [d[p][1] for p in ps], [d[p][2] for p in ps], color=kc[k], alpha=.08, lw=0)
            a.axhline(d["floor"], color=kc[k], ls=":", lw=1)
        a.set_title(f"B. {model.split(' @')[0]}: truncate by k (n=20/k; dotted=floor)", fontsize=10)
        a.set_xlabel("fraction p removed"); a.set_ylabel("accuracy"); a.set_ylim(0, 1.02); a.grid(alpha=.25)
        a.legend(fontsize=8, ncol=4, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_cliff.png", dpi=160)
    fig.savefig(OUT / "fig_cliff.pdf")


def pct(x):
    return f"{100*x:.0f}%"


def report(res):
    L = ["# How low does the last-25% drop go? (truncation cliff)", "",
         "Reproduce: `python -m src.eval.cliff` (reads `.runs/`, writes `results/injection/cliff/`; seed 0, 4000 item-bootstrap draws).",
         "", "Setup: Adam k=5-8 cohort (`.runs/lb_items.jsonl`, 20 items per k), text route (OpenRouter assistant prefill, Inkling 2 Mini "
         "@PrimeIntellect and Qwen3-32B @DeepInfra, temperature as in the runs), forced answer after removing the END of the pre-answer CoT "
         "(`pre_truncate`) or the same fraction of random words (`pre_delete`). Runs: `fine_trunc_*` (p<=0.25), `abl_pre_*` (p 0-1; used for p>0.25 "
         "and for delete), floor = `no_cot` rows of `lb_inkling2mini` / `lb_qwen3_32b`. Rows with `pred` null (parse failures, e.g. the model "
         "runs on after the letter) are excluded from numerator and denominator; counts below. Accuracy = correct / valid rows; CIs resample items.", ""]
    for model, r in res.items():
        L += [f"## {model}", "", f"Items: {len(r['ids'])} (all items with a p=0 row; per-cell valid counts in cliff_table.csv); mean pre-answer words {r['mean_words']:.0f}; "
              f"no-CoT floor {pct(r['floor'][0])} [{pct(r['floor'][1])}, {pct(r['floor'][2])}].", "",
              "| op | p | words removed (mean) | acc [95% CI] | vs p=0 [95% paired CI] | vs floor [95% paired CI] | null pred / rows |",
              "|---|---|---|---|---|---|---|"]
        for (op, p), s in sorted(r["series"].items()):
            L.append(f"| {op} | {p} | {p*r['mean_words']:.0f} | {pct(s['acc'])} [{pct(s['lo'])}, {pct(s['hi'])}] | "
                     f"{100*s['d0']:+.0f} pp [{100*s['d0lo']:+.0f}, {100*s['d0hi']:+.0f}] | "
                     f"{100*s['vf']:+.0f} pp [{100*s['vflo']:+.0f}, {100*s['vfhi']:+.0f}] | {s['n_null']}/{s['n_rows']} |")
        L.append("")
    L += ["## Claims", ""]
    for model, r in res.items():
        S = r["series"]
        tr = {p: s for (o, p), s in S.items() if o == "pre_truncate"}
        de = {p: s for (o, p), s in S.items() if o == "pre_delete"}
        st, sd = r["signif"]["pre_truncate"], r["signif"]["pre_delete"]
        low_p = min(tr, key=lambda p: tr[p]["acc"])
        worst_vf = min(tr.items(), key=lambda kv: kv[1]["vf"])
        L.append(f"- **{model}**: p=0 accuracy {pct(tr[0.0]['acc'])}. Smallest tested p with accuracy significantly below p=0 "
                 f"(paired item-bootstrap CI excludes 0): truncate {st if st is not None else 'none among tested p'}"
                 f" ({'' if st is None else f'{100*tr[st]['d0']:+.0f} pp, ~{st*r['mean_words']:.0f} words'}), "
                 f"random delete {sd if sd is not None else 'none among tested p'}"
                 f" ({'' if sd is None else f'{100*de[sd]['d0']:+.0f} pp'}). "
                 f"Truncate at p=0.25: {pct(tr[0.25]['acc'])} ({100*tr[0.25]['d0']:+.0f} pp vs p=0); p=1.0: {pct(tr[1.0]['acc'])} "
                 f"vs floor {pct(r['floor'][0])} ({100*tr[1.0]['vf']:+.0f} pp [{100*tr[1.0]['vflo']:+.0f}, {100*tr[1.0]['vfhi']:+.0f}]). "
                 f"Lowest truncate point p={low_p} at {pct(tr[low_p]['acc'])}; furthest below floor: p={worst_vf[0]} "
                 f"({100*worst_vf[1]['vf']:+.0f} pp [{100*worst_vf[1]['vflo']:+.0f}, {100*worst_vf[1]['vfhi']:+.0f}]).")
    L += ["", "## Caveats", "",
          "- p grid is coarse above 0.25 (0.5, 0.75, 1.0), so the true onset between 0.25 and 0.5 is not resolved if none is flagged below 0.25.",
          "- n=79 items for Qwen (one item lacks a CoT trace) and 80 for Inkling; 20 per k at most, so by-k panels are wide.",
          "- Parse-failure exclusion is not random (Inkling often appends text after the letter); null counts per cell are in the table and `cliff_table.csv`.",
          "- Single seed, single temperature setting, text prefill route (not exact replay). p=0 truncate and delete are the same condition (anchor).",
          "- Floor is the same items' immediate no-CoT answer; 4 options, chance 25%.",
          "- Words-removed axis uses the mean over items of removed words = p x mean pre-answer words per model; truncation is by fraction so per-item words vary.",
          "", "Files: `fig_cliff.png/.pdf`, `cliff_table.csv`."]
    Path("results/injection/cliff/CLIFF.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
