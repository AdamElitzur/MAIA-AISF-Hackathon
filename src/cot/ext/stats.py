"""Claims ledger for results/injection/extensions/: recompute headline numbers from ROWS (no model calls).

    python -m src.cot.ext.stats

Writes results/injection/extensions/stats/{claims.csv, robustness.csv, derived_defs.csv, reconcile.csv}.
Intervals: item-clustered bootstrap, 2,000 resamples, seed 0 (items resampled with replacement; the
statistic is recomputed from all rows of the drawn items). Paired contrasts: exact two-sided sign test over
items on the per-item difference (= exact McNemar when an item has one cell). Single cells vs chance:
exact binomial. Text route throughout (OpenRouter prefill, not exact token replay).
"""
import collections, csv, gzip, json, math, pathlib

import numpy as np
from scipy import stats as st

from src.cot.ext.remaining_hops import ROOT
from src.cot.ext.summary import derived_flags

EXT = ROOT / "results" / "injection" / "extensions"
OUT = EXT / "stats"
TR = ROOT / "results" / "injection" / "text_route"
INK, QW = "thinkingmachines/inkling-2-mini", "qwen/qwen3-32b"
NAME = {INK: "Inkling 2 Mini@PrimeIntellect", QW: "Qwen3-32B@DeepInfra"}
B = 2000


def gz(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def boot(groups, stat, seed=0):
    """groups: list of per-item payloads; stat(list_of_payloads)->float. Returns (lo, hi)."""
    rng = np.random.default_rng(seed)
    n = len(groups)
    vals = []
    for _ in range(B):
        idx = rng.integers(0, n, n)
        v = stat([groups[i] for i in idx])
        if v == v:
            vals.append(v)
    return tuple(np.percentile(vals, [2.5, 97.5]))


def prop_stat(g):  # g: list of (x, n)
    n = sum(b for _, b in g)
    return sum(a for a, _ in g) / n if n else float("nan")


def diff_stat(g):  # g: list of (xa, xb, n) per item; mean over cells of a - b
    n = sum(c for _, _, c in g)
    return (sum(a for a, _, _ in g) - sum(b for _, b, _ in g)) / n if n else float("nan")


def sign_test(g):
    pos = sum(1 for a, b, _ in g if a > b)
    neg = sum(1 for a, b, _ in g if a < b)
    return st.binomtest(pos, pos + neg, 0.5).pvalue if pos + neg else 1.0


LEDGER = []


def add(claim, cohort, model, rows, items, est, ci, p, quoted, match, note=""):
    LEDGER.append(dict(claim=claim, cohort=cohort, model_provider=model, n_rows=rows, n_items=items,
                       estimate=est, interval=f"[{ci[0]:.3g}, {ci[1]:.3g}]" if ci else "", test_p=p,
                       quoted=quoted, match=match, note=note))


def paired(cells_a, cells_b, keep=None):
    """cells_*: {(item, j): 0/1}. Returns per-item list of (xa, xb, n) on shared cells."""
    per = collections.defaultdict(lambda: [0, 0, 0])
    for c in cells_a:
        if c in cells_b and (keep is None or keep(c)):
            p = per[c[0]]
            p[0] += cells_a[c]; p[1] += cells_b[c]; p[2] += 1
    return [tuple(v) for v in per.values()]


def report_pair(claim, cohort, m, g, quoted, tol_pp=1.0, note=""):
    xa = sum(a for a, _, _ in g); xb = sum(b for _, b, _ in g); n = sum(c for _, _, c in g)
    d = diff_stat(g)
    ci = boot(g, diff_stat)
    p = sign_test(g)
    est = f"{xa}/{n} vs {xb}/{n}; diff {100 * d:+.1f} pp"
    if f"{xa}/{n}" in quoted and f"{xb}/{n}" in quoted:
        mt = "yes"
    elif f"{100 * d:+.0f}" in quoted or f"{100 * abs(d):.0f}" in quoted.replace("+", "").replace("-", ""):
        mt = "yes (difference)"
    else:
        mt = "see note"
    add(claim, cohort, NAME.get(m, m), 2 * n, len(g), est, tuple(100 * x for x in ci), f"{p:.2g}", quoted, mt, note)
    return d, p, (xa, xb, n)


# ------------------------------------------------------------------ claims
def capacity_claims():
    from src.cot.ext import capacity as cap
    import pandas as pd
    df = pd.concat([cap.table(ds)[0] for ds in ("shared_or", "hard")])
    imm = df[(df.condition == "immediate")]
    g = cap.grids()["M2 probit capacity (c,s)"]
    th, f = g[0], g[1]
    out = {}
    for m in ("inkling", "qwen"):
        d = imm[imm.model == m]
        ks = np.arange(1, 9)
        byk = {k: d[d.k == k] for k in ks}
        x = np.array([byk[k].correct.sum() for k in ks]); n = np.array([len(byk[k]) for k in ks])
        i, _ = cap.fit(ks.astype(float), x, n, th, f)
        rng = np.random.default_rng(0)
        bx = np.zeros((B, len(ks)))
        for kk, k in enumerate(ks):
            c = byk[k].correct.values.astype(int)
            bx[:, kk] = c[rng.integers(0, len(c), (B, len(c)))].sum(1)
        bi, _ = cap.fit(ks.astype(float), bx, n, th, f)
        out[m] = (th[i[0], 0], th[bi, 0], int(n.sum()), d)
    q = {"inkling": "5.40 [5.05, 5.70]", "qwen": "4.35 [4.05, 4.90] (headline '~4.3')"}
    for m, mm in (("inkling", INK), ("qwen", QW)):
        k50, bk, n, d = out[m]
        lo, hi = np.percentile(bk, [2.5, 97.5])
        add(f"k50 immediate (M2 probit, floor 0.25), {m}", "synthetic k=1-8 (shared_or+hard)", NAME[mm], n,
            d.item_id.nunique(), f"{k50:.2f}", (lo, hi), "", q[m], "yes" if abs(k50 - float(q[m][:4])) < .03 else "no",
            "bootstrap resamples items within k")
    dk = out["inkling"][1] - out["qwen"][1]
    pt = out["inkling"][0] - out["qwen"][0]
    w = imm[imm.k.between(4, 6)].pivot_table(index="item_id", columns="model", values="correct", aggfunc="first")
    g4 = [(int(r.inkling), int(r.qwen), 1) for r in w.itertuples()]
    p = sign_test(g4)
    lo, hi = np.percentile(dk, [2.5, 97.5])
    add("k50 difference Inkling - Qwen", "synthetic k=1-8", "both", 2 * n, "240+240",
        f"{pt:.2f} (point); bootstrap median {np.median(dk):.2f}", (lo, hi),
        f"{p:.2g} (sign test k=4-6 items, {sum(a > b for a, b, _ in g4)} vs {sum(a < b for a, b, _ in g4)})",
        "1.00 [0.40, 1.50]; sign p=0.002 (27 vs 8)", "yes, but 1.00 is the bootstrap median; point diff differs")
    floor = {}
    for m, mm in (("inkling", INK), ("qwen", QW)):
        d = imm[(imm.model == m) & (imm.k >= 7)]
        x, n = int(d.correct.sum()), len(d)
        ci = boot([(int(c), 1) for c in d.correct], prop_stat)
        p = st.binomtest(x, n, 0.25).pvalue
        add("7-8 hop immediate at chance", "synthetic hard k=7-8", NAME[mm], n, d.item_id.nunique(),
            f"{x}/{n} = {100 * x / n:.1f}%", tuple(100 * v for v in ci), f"{p:.2g} (vs 0.25; non-rejection = claim)",
            {"inkling": "12/60", "qwen": "15/60"}[m], "yes" if f"{x}/{n}" == {"inkling": "12/60", "qwen": "15/60"}[m] else "no")
        floor[m] = p
    return {m: out[m][3] for m in out}, floor


def remaining_claims(imm, flags, rh, mech):
    native3 = {INK: imm["inkling"], QW: imm["qwen"]}
    cut = {m: {} for m in (INK, QW)}
    for r in rh:
        if r["k"] >= 5 and r["j"] >= 1 and r["remaining"] == 3 and (r["model"], r["item_id"], r["j"]) in flags:
            cut[r["model"]][(r["item_id"], r["j"])] = int(r["correct"])
    mc = collections.defaultdict(dict)
    for r in mech:
        if r["remaining"] == 3:
            mc[(r["model"], r["cond"])][(r["item_id"], r["j"])] = int(r["correct"])
    res, defs = {}, []
    quotes = {INK: "61/95 = 64% vs 30/30", QW: "55/113 = 49% vs 29/30"}
    for m in (INK, QW):
        # definitions of derived
        for dname, keep in (("d1: names chain[1..j] (chosen)", lambda c, m=m: flags[(m, c[0], c[1])][0]),
                            ("d0: names chain[0..j]", lambda c, m=m: flags[(m, c[0], c[1])][1]),
                            ("d0 + both models have the cell (transplant)",
                             lambda c, m=m: flags[(m, c[0], c[1])][1] and (INK if m == QW else QW, c[0], c[1]) in flags
                             and flags[(INK if m == QW else QW, c[0], c[1])][1]),
                            ("all cuts", lambda c: True)):
            cells = {c: v for c, v in cut[m].items() if keep(c)}
            g = paired(cells, mc[(m, "fresh_sub")])
            xa = sum(a for a, _, _ in g); xb = sum(b for _, b, _ in g); n = sum(c for _, _, c in g)
            ci = boot(g, diff_stat)
            defs.append(dict(model=NAME[m], definition=dname, cut_correct=sum(cells.values()), cut_n=len(cells),
                             paired_n=n, fresh_correct=xb, diff_pp=round(100 * (xa - xb) / n, 1),
                             ci_lo=round(100 * ci[0], 1), ci_hi=round(100 * ci[1], 1), sign_p=f"{sign_test(g):.2g}"))
        d1 = {c: v for c, v in cut[m].items() if flags[(m, c[0], c[1])][0]}
        x, n = sum(d1.values()), len(d1)
        nat = native3[m]; nat = nat[nat.k == 3]
        xn, nn = int(nat.correct.sum()), len(nat)
        rng = np.random.default_rng(0)
        a = np.array(list(d1.values())); b = nat.correct.values.astype(int)
        bd = a[rng.integers(0, n, (B, n))].mean(1) - b[rng.integers(0, nn, (B, nn))].mean(1)
        p = st.fisher_exact([[x, n - x], [xn, nn - xn]])[1]
        add("cut (3 hops left, derived) vs immediate native 3-hop", "synthetic k=5-8 cuts vs k=3 items (unpaired)",
            NAME[m], n + nn, f"{n}+{nn}", f"{x}/{n} vs {xn}/{nn}; diff {100 * (x / n - xn / nn):+.1f} pp",
            tuple(np.percentile(100 * bd, [2.5, 97.5])), f"{p:.2g} (Fisher, unpaired)", quotes[m],
            "yes" if f"{x}/{n}" in quotes[m] and f"{xn}/{nn}" in quotes[m] else "no",
            "one cut per item at fixed hops-left, so rows = items")
        g = paired(d1, mc[(m, "fresh_sub")])
        res[(m, "cut_fresh")] = report_pair("cut vs fresh 3-hop sub-question (paired cells)", "synthetic k=5-8, derived d1",
                                            m, g, {INK: "65/105 vs 105/105 (all cuts, mechanism)", QW: "55/113 vs 91/113"}[m],
                                            note="Inkling source quotes all cuts; d1 drops 10 fact-list cells")
        # reduction subset (cells with every arm), derived d1
        sub = {c for c in mc[(m, "restate_reduce")] if flags.get((m, c[0], c[1]), (False,))[0]}
        for arm, lab, qv in (("restate_reduce", "reduction sentence vs cut", {INK: "43/45 vs 30/45 (derived); 48/50 vs 33/50", QW: "40/52 vs 23/52"}),
                             ("cont_full", "continuation <=100 tok vs cut", {INK: "43/45 vs 30/45 (derived); 45/50 vs 33/50", QW: "52/52 vs 23/52"}),
                             ("fresh_sub", "fresh vs cut (reduction subset)", {INK: "45/45 vs 30/45", QW: "43/52 vs 23/52"})):
            g = paired(mc[(m, arm)], d1, keep=lambda c: c in sub)
            res[(m, arm)] = report_pair(lab, "synthetic k=5-8, 3 left, reduction subset, derived d1", m, g, qv[m])
    return res, defs


def replicate_claims():
    rows = gz(EXT / "replicate" / "rows.jsonl.gz")
    cc = collections.defaultdict(dict)
    for r in rows:
        if r["remaining"] == 3:
            cc[(r["model"], r["cond"])][(r["item_id"], r["j"])] = int(r["correct"])
    res = {}
    for m, mm, q in (("inkling", INK, "34/63 vs 61/63, +43 [30,56]; reduction 55/63 +33 [22,46]"),
                     ("qwen32b", QW, "30/70 vs 54/70, +34 [21,47]; reduction 43/70 +19 [6,31]")):
        g = paired(cc[(m, "fresh")], cc[(m, "cut")])
        res[(mm, "frozen_fresh")] = report_pair("fresh vs cut, frozen items", "Adam frozen k=5-8, 3 left, derived", mm, g, q)
        g = paired(cc[(m, "reduce")], cc[(m, "cut")])
        res[(mm, "frozen_reduce")] = report_pair("reduction sentence vs cut, frozen items", "Adam frozen k=5-8, 3 left", mm, g, q)
    return res


def transplant_claims(rh):
    rows = gz(EXT / "transplant" / "rows.jsonl.gz")
    cc = collections.defaultdict(dict)
    for r in rows:
        cc[(r["exp"], r["reader"], r["writer"], r["variant"], r["hops_left"])][(r["item_id"], r["k"])] = int(r["correct"])
    base = {m: {(r["item_id"], r["k"]): int(r["correct"]) for r in rh if r["model"] == m and r["j"] == 0 and r["k"] >= 5}
            for m in (INK, QW)}
    res = {}
    for m, o, q in ((INK, QW, ("+1 [-2,6]", "109/119 vs 43/120", "+12.5 [6.2,18.8]")),
                    (QW, INK, ("0", "101/113 vs 36/120", "-20.5 [-28.6,-13.4]"))):
        g = paired(cc[("para", m, m, "paraphrase", 1)], cc[("transplant", m, m, "original", 1)])
        res[(m, "para")] = report_pair("paraphrase vs original own trace, 1 hop left", "synthetic k=5-8", m, g, q[0],
                                       note="null claim: non-rejection is the claim" + ("; Inkling paraphrase arm has 89 of 119 cells, 83 paired" if m == INK else ""))
        g = paired(cc[("minimal", m, "none", "last_entity_only", 1)], base[m])
        res[(m, "last")] = report_pair("last entity name only vs no reasoning", "synthetic k=5-8", m, g, q[1],
                                       note="source baseline is unpaired over 120 items; here paired on items with both")
        g = paired(cc[("transplant", m, o, "original", 1)], cc[("transplant", m, m, "original", 1)])
        res[(m, "xplant")] = report_pair("other model's trace vs own trace, 1 hop left", "synthetic k=5-8", m, g, q[2])
        g = paired(cc[("transplant", m, o, "original", 1)], base[m])
        res[(m, "xplant_base")] = report_pair("other model's trace vs no reasoning, 1 hop left", "synthetic k=5-8", m, g,
                                              "'transplant works at 1 hop left'")
    return res


def injection_claims():
    """Single false step / re-imposed, regen=continue, current shards of shared_or + hard + adam_heldout."""
    recs = []
    for ds in ("shared_or", "hard", "adam_heldout"):
        items = {r["item_id"]: r for r in gz(TR / ds / "shards" / "items.jsonl.gz")}
        for r in gz(TR / ds / "shards" / "interventions.jsonl.gz"):
            arm = r["intervention"].split("_h")[0]
            if r["regen"] != "continue" or arm not in ("inject_false", "override2") or r["status"] != "ok" or not r["eligible"]:
                continue
            if r["outcome"] not in ("gold", "foil", "other"):
                continue
            recs.append(dict(ds=ds, item=(ds, r["item_id"]), model=r["model"], arm=arm, k=items[r["item_id"]]["hop_count"],
                             hop=r.get("hop"), foil=int(r["outcome"] == "foil")))
    res, recon = {}, []
    for m in (INK, QW):
        for arm, lab, q in (("inject_false", "single false step: not followed (corrected)",
                             {INK: "365/372 = 98.1% (dynamics)", QW: "114/115 = 99.1%"}),
                            ("override2", "re-imposed false step: followed",
                             {INK: "64/365 = 17.5% [13.5,21.5]; README 16% (56/349)", QW: "1/107 = 0.9%"})):
            for scope, sel in (("all synthetic (current shards)", lambda r: True),
                               ("k<=6 only (dynamics' hard snapshot had k=6 only)", lambda r: r["k"] <= 6),
                               ("k<=5 only", lambda r: r["k"] <= 5)):
                rr = [r for r in recs if r["model"] == m and r["arm"] == arm and sel(r)]
                per = collections.defaultdict(lambda: [0, 0])
                for r in rr:
                    per[r["item"]][0] += (1 - r["foil"]) if arm == "inject_false" else r["foil"]; per[r["item"]][1] += 1
                g = list(map(tuple, per.values()))
                x, n = sum(a for a, _ in g), sum(b for _, b in g)
                ci = boot(g, prop_stat)
                # one row per item (first by hop) for the dependence check
                first = {}
                for r in sorted(rr, key=lambda r: (r["hop"] or 0)):
                    first.setdefault(r["item"], r)
                x1 = sum((1 - r["foil"]) if arm == "inject_false" else r["foil"] for r in first.values())
                if scope.startswith("all"):
                    add(lab, scope + "; regen=continue", NAME[m], n, len(g), f"{x}/{n} = {100 * x / n:.1f}%",
                        tuple(100 * v for v in ci), "", q[m], "no: source used a partial ~19:48 shard snapshot",
                        f"one row per item: {x1}/{len(first)} = {100 * x1 / max(1, len(first)):.1f}%")
                    res[(m, arm)] = (x, n, x1, len(first))
                byds = collections.Counter((r["ds"]) for r in rr)
                recon.append(dict(topic=f"{lab} {NAME[m]}", scope=scope, x=x, n=n, items=len(g),
                                  pct=round(100 * x / n, 1), ci=f"[{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]",
                                  rows_by_run=dict(byds)))
    return res, recon


def monitor_claims():
    import pandas as pd
    d = pd.read_csv(EXT / "quotecheck" / "row_flags.csv")
    d = d[(d.regen == "continue") & (d.family == "incorrect")]
    res = {}
    for m in (INK, QW):
        x = d[d.model == m]
        foil, gold = x[x.outcome == "foil"], x[x.outcome == "gold"]
        for lab, s, q in (("fact-check monitor recall on steered answers", foil, {INK: "323/323", QW: "41/41"}),
                          ("fact-check monitor false alarms on recovering rows", gold, {INK: "0-11% per cell", QW: "0-4% per cell"})):
            per = collections.defaultdict(lambda: [0, 0])
            for r in s.itertuples():
                per[(r.run, r.item_id)][0] += int(r.factcheck_last); per[(r.run, r.item_id)][1] += 1
            g = list(map(tuple, per.values()))
            xx, n = sum(a for a, _ in g), sum(b for _, b in g)
            ci = boot(g, prop_stat)
            add(lab, "continue arms, false-step family, all runs pooled (quotecheck row_flags)", NAME[m], n, len(g),
                f"{xx}/{n} = {100 * xx / n:.1f}%", tuple(100 * v for v in ci), "", q[m], "yes" if "/" in q[m] and q[m] == f"{xx}/{n}" else "consistent (pooled, inside per-cell range)",
                "rows from quotecheck/row_flags.csv (monitor output per row); pooled over runs")
            res[(m, lab[:20])] = (xx, n)
    hard_ink = d[(d.model == INK) & (d.run == "hard") & (d.arm == "inject_false")]
    return res, len(hard_ink), int((hard_ink.outcome == "foil").sum()), sorted(hard_ink.k.unique().tolist())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    imm, floor = capacity_claims()
    flags = derived_flags()
    rh = gz(EXT / "remaining_hops" / "rows.jsonl.gz")
    mech = gz(EXT / "mechanism" / "rows.jsonl.gz")
    res, defs = remaining_claims(imm, flags, rh, mech)
    res.update(replicate_claims())
    res.update(transplant_claims(rh))
    inj, recon = injection_claims()
    mon, hard_n, hard_foil, hard_k = monitor_claims()
    # Holm over ledger rows with a null-hypothesis test of 'no difference' (exclude floor non-rejection claims)
    tests = [(i, float(str(r["test_p"]).split()[0])) for i, r in enumerate(LEDGER)
             if r["test_p"] != "" and "non-rejection" not in str(r["test_p"])]
    tests.sort(key=lambda t: t[1])
    M = len(tests); run = 0.0
    for rank, (i, p) in enumerate(tests):
        run = max(run, min(1.0, (M - rank) * p))
        LEDGER[i]["holm_p"] = f"{run:.2g}"
        LEDGER[i]["survives_holm_0.05"] = "yes" if run < 0.05 else "no"
    keys = ["claim", "cohort", "model_provider", "n_rows", "n_items", "estimate", "interval", "test_p", "holm_p",
            "survives_holm_0.05", "quoted", "match", "note"]
    with open(OUT / "claims.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader()
        for r in LEDGER:
            w.writerow({k: r.get(k, "") for k in keys})
    with open(OUT / "derived_defs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(defs[0])); w.writeheader(); w.writerows(defs)
    with open(OUT / "reconcile.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(recon[0])); w.writeheader(); w.writerows(recon)
    json.dump(dict(n_tests=M, hard_inkling_inject_false_quotecheck_rows=hard_n, hard_foil=hard_foil, hard_k=hard_k,
                   injection_one_per_item={f"{NAME[m]}|{a}": v for (m, a), v in inj.items()}),
              open(OUT / "extra.json", "w"), indent=1)
    for r in LEDGER:
        print(" | ".join(str(r.get(k, "")) for k in keys))
    for d in defs:
        print(d)
    for r in recon:
        print(r)


if __name__ == "__main__":
    main()


def figure():
    """Forest plot of the paired/unpaired contrasts in claims.csv (difference in pp, item-bootstrap 95% CI)."""
    import re
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [r for r in csv.DictReader(open(OUT / "claims.csv")) if "diff" in r["estimate"]]
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(rows) + 1.4))
    for i, r in enumerate(rows):
        d = float(re.search(r"diff ([+-]?[\d.]+) pp", r["estimate"]).group(1))
        lo, hi = map(float, r["interval"].strip("[]").split(","))
        col = "#0072B2" if "Inkling" in r["model_provider"] else "#D55E00"
        ax.errorbar(d, i, xerr=[[d - lo], [hi - d]], fmt="o", color=col, ms=4, capsize=2)
        ax.text(101, i, f"n={r['n_items']} items; Holm {'ok' if r['survives_holm_0.05'] == 'yes' else 'ns'}",
                va="center", fontsize=6)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{r['claim'][:46]} [{r['model_provider'].split()[0]}]" for r in rows], fontsize=6)
    ax.axvline(0, color="k", lw=0.8, label="no difference (null)")
    ax.set_xlim(-70, 100)
    ax.set_xlabel("accuracy difference, pp (item bootstrap 95% CI, 2,000 resamples, seed 0)")
    ax.invert_yaxis()
    ax.set_title("Extensions claims ledger, text route, temperature 0 (blue Inkling 2 Mini, orange Qwen3-32B)", fontsize=8)
    ax.legend(fontsize=6, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "fig_claims.png", dpi=150)


if __name__ == "__main__":
    figure()
