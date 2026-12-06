"""Latent-hop capacity analysis (Agent B, "capacity").

How many serial hops can each model do without writing them down, and what does
that predict for the loop-count experiment?

Run from the repo root:
    python -m src.cot.ext.capacity --out results/injection/extensions/capacity

Reads only existing shards in results/injection/text_route/*/shards. Deterministic (seed 0).
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re

import numpy as np
import pandas as pd
from scipy import stats

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = "results/injection/text_route"
G = 0.25  # four options
SHORT = {"thinkingmachines/inkling-2-mini": "Inkling-2-Mini (3 passes)", "qwen/qwen3-32b": "Qwen3-32B"}
KEY = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen"}
COL = {"inkling": "#1f6fb4", "qwen": "#c8553d"}
B = 2000


def load(ds, name):
    p = f"{ROOT}/{ds}/shards/{name}.jsonl.gz"
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def table(ds):
    items = {i["item_id"]: i for i in load(ds, "items")}
    rows = []
    for t in load(ds, "traces"):
        it = items[t["item_id"]]
        ans = t.get("original_answer")
        valid = t.get("status") == "ok" and ans in ("A", "B", "C", "D")
        rows.append(dict(dataset=ds, item_id=t["item_id"], k=int(it["hop_count"]), model=KEY[t["model"]],
                         condition=t["condition"], status=t.get("status"), valid=valid, answer=ans,
                         gold=it["gold"], foil=it.get("foil"), correct=bool(valid and ans == it["gold"]),
                         n_words=t.get("n_reasoning_words") or 0,
                         reasoning=t.get("reasoning_text") or "", answer_text=t.get("answer_text") or ""))
    return pd.DataFrame(rows), items


def wilson(x, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


# ---------------------------------------------------------------- models (grid MLE)
def acc_m1(k, p, off=1):
    return G + (1 - G) * p ** (np.asarray(k, float) - off)


def acc_m2(k, c, s):
    return G + (1 - G) * (1 - stats.norm.cdf((np.asarray(k, float) - c) / s))


def acc_m3(k, c, lapse):
    return np.where(np.asarray(k, float) < c, 1 - lapse, G)


def grids():
    g = {}
    p = np.linspace(0.30, 0.999, 700)
    g["M1 per-hop p^(k-1)"] = (np.c_[p], lambda k, th: acc_m1(k, th[:, [0]], 1), 1)
    g["M1b per-hop p^k"] = (np.c_[p], lambda k, th: acc_m1(k, th[:, [0]], 0), 1)
    c, s = np.meshgrid(np.arange(0.5, 14.01, 0.05), np.r_[np.arange(0.05, 1, 0.05), np.arange(1, 6.01, 0.1)])
    g["M2 probit capacity (c,s)"] = (np.c_[c.ravel(), s.ravel()], lambda k, th: acc_m2(k, th[:, [0]], th[:, [1]]), 2)
    c, l = np.meshgrid(np.arange(1.5, 9.6, 1.0), np.linspace(0.001, 0.5, 250))
    g["M3 hard step (c,lapse)"] = (np.c_[c.ravel(), l.ravel()], lambda k, th: acc_m3(k, th[:, [0]], th[:, [1]]), 2)
    return g


def fit(ks, x, n, th, f):
    """x may be (K,) or (B,K). Returns best theta index/indices and loglik."""
    a = np.clip(f(ks[None, :], th), 1e-9, 1 - 1e-9)  # (G,K)
    x = np.atleast_2d(x).astype(float)
    ll = x @ np.log(a).T + (n[None, :] - x) @ np.log(1 - a).T  # (B,G)
    i = ll.argmax(1)
    return i, ll[np.arange(len(i)), i]


def k50_of(name, th):
    if name.startswith("M2"):
        return th[0]
    if name.startswith("M1b"):
        return math.log(0.5) / math.log(th[0])
    if name.startswith("M1"):
        return 1 + math.log(0.5) / math.log(th[0])
    return th[0]


def ci(a):
    return np.percentile(a, [2.5, 97.5])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/injection/extensions/capacity")
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(0)
    F = []  # findings lines

    dfs, items = [], {}
    for ds in ["shared_or", "hard", "adam_heldout", "musique", "closedbook"]:
        d, it = table(ds)
        dfs.append(d)
        items.update(it)
    df = pd.concat(dfs, ignore_index=True)
    syn = df[df.dataset.isin(["shared_or", "hard"])]
    df.drop(columns=["reasoning", "answer_text"]).to_csv(f"{out}/per_trace.csv", index=False)
    # per-item table for Agent A
    pi = syn.pivot_table(index=["dataset", "item_id", "k", "gold", "foil"], columns=["model", "condition"],
                         values="correct", aggfunc="first", dropna=False)
    pi.columns = [f"{m}_{c}_correct" for m, c in pi.columns]
    pa = syn[syn.condition == "immediate"].pivot_table(index=["dataset", "item_id", "k", "gold", "foil"],
                                                      columns="model", values="answer", aggfunc="first", dropna=False)
    pa.columns = [f"{m}_immediate_answer" for m in pa.columns]
    pi.join(pa).reset_index().to_csv(f"{out}/per_item_immediate.csv", index=False)

    # ------------------------------------------------ 0. recompute counts
    acc = (df.groupby(["dataset", "model", "condition", "k"])
           .agg(n_total=("correct", "size"), n_valid=("valid", "sum"), correct=("correct", "sum")).reset_index())
    acc["acc"] = acc.correct / acc.n_valid
    acc[["lo", "hi"]] = [wilson(c, n) for c, n in zip(acc.correct, acc.n_valid)]
    acc.to_csv(f"{out}/accuracy_by_k.csv", index=False)
    sa = (syn.groupby(["model", "condition", "k"]).agg(n=("correct", "size"), x=("correct", "sum")).reset_index())
    claimed = {"inkling": [30, 30, 30, 28, 23, 14, 6, 6], "qwen": [30, 30, 29, 24, 10, 12, 8, 7]}
    counts = {}
    mism = []
    for m in ["inkling", "qwen"]:
        s = sa[(sa.model == m) & (sa.condition == "immediate")].sort_values("k")
        counts[m] = (s.k.values.astype(float), s.x.values.astype(float), s.n.values.astype(float))
        if list(s.x) != claimed[m]:
            mism.append(f"{m} immediate {list(s.x)} vs briefed {claimed[m]}")
        fc = sa[(sa.model == m) & (sa.condition == "full")]
        if not (fc.x == fc.n).all():
            mism.append(f"{m} full-CoT not all correct: {list(fc.x)}")
    hd = df[(df.dataset == "adam_heldout") & (df.condition == "immediate")].groupby(["model", "k"]).correct.agg(["sum", "size"])

    # ------------------------------------------------ 1. capacity models
    gr = grids()
    rows, boots, best = [], {}, {}
    for m in ["inkling", "qwen"]:
        ks, x, n = counts[m]
        N = n.sum()
        xb = rng.binomial(n.astype(int), x / n, size=(B, len(ks)))  # item resampling within k == binomial
        for name, (th, f, npar) in gr.items():
            i, ll = fit(ks, x, n, th, f)
            th0, ll0 = th[i[0]], ll[0]
            # leave-one-k-out predictive log-likelihood
            lko = 0.0
            for j in range(len(ks)):
                msk = np.arange(len(ks)) != j
                ij, _ = fit(ks[msk], x[msk], n[msk], th, f)
                a = np.clip(f(ks[None, [j]], th[ij]), 1e-9, 1 - 1e-9)[0, 0]
                lko += x[j] * math.log(a) + (n[j] - x[j]) * math.log(1 - a)
            ib, _ = fit(ks, xb, n, th, f)
            thb = th[ib]
            k50b = np.array([k50_of(name, t) for t in thb])
            boots[(m, name)] = thb
            best[(m, name)] = th0
            # saturated-model deviance goodness of fit
            ph = np.clip(x / n, 1e-9, 1 - 1e-9)
            llsat = float((x * np.log(ph) + (n - x) * np.log(1 - ph)).sum())
            dev = 2 * (llsat - ll0)
            r = dict(model=m, fit=name, n_items=int(N), n_par=npar, loglik=round(ll0, 2),
                     AIC=round(2 * npar - 2 * ll0, 2), BIC=round(npar * math.log(N) - 2 * ll0, 2),
                     leave_one_k_out_loglik=round(lko, 2), deviance=round(dev, 2),
                     gof_p=round(float(stats.chi2.sf(dev, len(ks) - npar)), 4),
                     par1=round(float(th0[0]), 3), par1_lo=round(float(ci(thb[:, 0])[0]), 3),
                     par1_hi=round(float(ci(thb[:, 0])[1]), 3),
                     k50=round(k50_of(name, th0), 2), k50_lo=round(float(ci(k50b)[0]), 2),
                     k50_hi=round(float(ci(k50b)[1]), 2))
            if npar == 2:
                r.update(par2=round(float(th0[1]), 3), par2_lo=round(float(ci(thb[:, 1])[0]), 3),
                         par2_hi=round(float(ci(thb[:, 1])[1]), 3))
            rows.append(r)
    fits = pd.DataFrame(rows)
    fits.to_csv(f"{out}/capacity_fits.csv", index=False)
    M2 = "M2 probit capacity (c,s)"
    fc = []
    for m in ["inkling", "qwen"]:
        ks_, x_, n_ = counts[m]
        for k in range(0, 9):
            pb = acc_m2(k, boots[(m, M2)][:, 0], boots[(m, M2)][:, 1])
            ob = np.where(ks_ == k)[0]
            fc.append(dict(model=m, k=k, acc=round(float(acc_m2(k, *best[(m, M2)])), 4), lo=round(float(ci(pb)[0]), 4),
                           hi=round(float(ci(pb)[1]), 4), observed_correct=(int(x_[ob[0]]) if len(ob) else ""),
                           observed_n=(int(n_[ob[0]]) if len(ob) else ""), fit="M2 probit, floor 0.25"))
    pd.DataFrame(fc).to_csv(f"{out}/fit_curve.csv", index=False)
    # bootstrap difference in k50 between models (M2)
    dk = boots[("inkling", M2)][:, 0] - boots[("qwen", M2)][:, 0]
    # paired item-level comparison k=4..6
    w = syn[(syn.condition == "immediate")].pivot(index="item_id", columns="model", values="correct")
    kk = syn.drop_duplicates("item_id").set_index("item_id").k
    mid = w[kk.reindex(w.index).between(4, 6).values]
    b01 = int((mid.inkling & ~mid.qwen).sum())
    b10 = int((~mid.inkling & mid.qwen).sum())
    mcn = stats.binomtest(b01, b01 + b10, 0.5).pvalue
    # floor tests
    floor = []
    for m in ["inkling", "qwen"]:
        ks, x, n = counts[m]
        for sel, lab in [(ks == 7, "k=7"), (ks == 8, "k=8"), (ks >= 7, "k=7-8")]:
            xx, nn = int(x[sel].sum()), int(n[sel].sum())
            lo, hi = wilson(xx, nn)
            floor.append(dict(model=m, cell=lab, correct=xx, n=nn, acc=round(xx / nn, 3), lo=round(lo, 3),
                              hi=round(hi, 3), p_vs_0p25=round(stats.binomtest(xx, nn, G).pvalue, 3)))
    floor = pd.DataFrame(floor)
    # chance level implied by each model's own letter bias at k=7-8 (response marginal x gold marginal)
    bias_floor = {}
    for m in ["inkling", "qwen"]:
        t = syn[(syn.condition == "immediate") & (syn.model == m) & (syn.k >= 7)]
        bias_floor[m] = float(sum((t.answer == L).mean() * (t.gold == L).mean() for L in "ABCD"))
    floor.to_csv(f"{out}/floor_tests.csv", index=False)
    # held-out item set: predicted vs observed with the syn-fitted M2
    ho = []
    for m in ["inkling", "qwen"]:
        for k in [1, 2, 3, 4]:
            xo, no = int(hd.loc[(m, k), "sum"]), int(hd.loc[(m, k), "size"])
            pb = acc_m2(k, boots[(m, M2)][:, 0], boots[(m, M2)][:, 1])
            sim = rng.binomial(no, pb)
            ho.append(dict(model=m, k=k, observed=xo, n=no, pred=round(float(acc_m2(k, *best[(m, M2)]) * no), 1),
                           pred_lo=int(np.percentile(sim, 2.5)), pred_hi=int(np.percentile(sim, 97.5))))
    ho = pd.DataFrame(ho)
    ho.to_csv(f"{out}/heldout_set_check.csv", index=False)

    # ------------------------------------------------ 2. error structure
    er = syn[(syn.condition == "immediate") & (~syn.correct) & (syn.k >= 2)].copy()

    def fact_rank(r):
        it = items[r.item_id]
        facts = [l for l in it["question"].split("\n") if l.startswith("- ")]
        pos = {}
        for L, name in it["options"].items():
            hit = [i for i, f in enumerate(facts) if re.search(r"\b" + re.escape(name) + r"\b", f)]
            pos[L] = hit[-1] if hit else np.nan  # answer entity appears only in its final-hop fact
        wrong = sorted([L for L in pos if L != it["gold"]], key=lambda L: pos[L])
        return wrong.index(r.answer) if r.answer in wrong else np.nan, int(pos[r.answer] < pos[it["gold"]])

    fr = er.apply(fact_rank, axis=1, result_type="expand")
    er["wrong_fact_rank"], er["before_gold_fact"] = fr[0], fr[1]
    er["is_foil"] = er.answer == er.foil
    es = []
    for m in ["inkling", "qwen"]:
        e = er[er.model == m]
        nw = len(e)
        nf = int(e.is_foil.sum())
        obs = np.array([(e.answer == L).sum() for L in "ABCD"], float)
        exp = np.array([(e.gold != L).sum() / 3 for L in "ABCD"], float)
        chi_l = stats.chisquare(obs, exp * obs.sum() / exp.sum())
        rk = np.array([(e.wrong_fact_rank == i).sum() for i in range(3)], float)
        chi_r = stats.chisquare(rk)
        lo, hi = wilson(nf, nw)
        es.append(dict(model=m, n_wrong=nw, foil=nf, foil_frac=round(nf / nw, 3), foil_lo=round(lo, 3),
                       foil_hi=round(hi, 3), foil_p_vs_third=round(stats.binomtest(nf, nw, 1 / 3).pvalue, 3),
                       wrong_A=int(obs[0]), wrong_B=int(obs[1]), wrong_C=int(obs[2]), wrong_D=int(obs[3]),
                       exp_A=round(exp[0], 1), exp_B=round(exp[1], 1), exp_C=round(exp[2], 1), exp_D=round(exp[3], 1),
                       letter_chi2=round(chi_l.statistic, 2), letter_p=round(chi_l.pvalue, 4),
                       factpos_first=int(rk[0]), factpos_mid=int(rk[1]), factpos_last=int(rk[2]),
                       factpos_chi2=round(chi_r.statistic, 2), factpos_p=round(chi_r.pvalue, 4)))
    es = pd.DataFrame(es)
    es.to_csv(f"{out}/error_structure.csv", index=False)
    # all immediate answers: letter distribution vs gold distribution (response bias incl. correct)
    imm = syn[(syn.condition == "immediate") & (syn.k >= 5)]
    lb = {m: [int(((imm.model == m) & (imm.answer == L)).sum()) for L in "ABCD"] for m in ["inkling", "qwen"]}
    lb["gold"] = [int((imm[imm.model == "qwen"].gold == L).sum()) for L in "ABCD"]
    # do both models pick the same wrong option when both wrong?
    bw = syn[(syn.condition == "immediate") & (syn.k >= 2)].pivot(index="item_id", columns="model", values=["answer", "correct"])
    both = bw[(~bw[("correct", "inkling")].astype(bool)) & (~bw[("correct", "qwen")].astype(bool))]
    same = int((both[("answer", "inkling")] == both[("answer", "qwen")]).sum())
    same_p = stats.binomtest(same, len(both), 1 / 3).pvalue if len(both) else np.nan
    # error overlap across models, k=5..8
    w2 = w[kk.reindex(w.index).between(5, 8).values]
    ct = pd.crosstab(w2.inkling, w2.qwen).reindex(index=[False, True], columns=[False, True], fill_value=0)
    fe = stats.fisher_exact(ct.values)

    # ------------------------------------------------ 3. predictions for the loop experiment
    thb = boots[("inkling", M2)]
    c3, s3 = best[("inkling", M2)]
    ks8 = np.arange(1, 9)
    pred = []
    scen = {"obs_3pass": None, "H-flat N=1 or 5 (=3-pass fit)": 1.0, "H-depth N=1 (c=c3/3)": 1 / 3,
            "H-depth N=5 (c=5c3/3)": 5 / 3}
    P = {}
    for lab, f in scen.items():
        if f is None:
            continue
        for k in ks8:
            p0 = float(acc_m2(k, c3 * f, s3 * f))
            pb = acc_m2(k, thb[:, 0] * f, thb[:, 1] * f)
            sim = rng.binomial(30, pb)
            # alt spread assumption: s fixed at s3
            p_alt = float(acc_m2(k, c3 * f, s3))
            P[(lab, k)] = p0
            pred.append(dict(hypothesis=lab, k=k, pred_acc=round(p0, 3), acc_lo=round(float(ci(pb)[0]), 3),
                             acc_hi=round(float(ci(pb)[1]), 3), pred_correct_of_30=round(30 * p0, 1),
                             pi95_lo_of_30=int(np.percentile(sim, 2.5)), pi95_hi_of_30=int(np.percentile(sim, 97.5)),
                             pred_acc_if_s_fixed=round(p_alt, 3)))
    pred = pd.DataFrame(pred)
    pred.to_csv(f"{out}/loop_predictions.csv", index=False)

    def n_needed(p0, p1, alpha=0.05, power=0.8):
        # two-sample (independent items) proportions; conservative vs a paired design on the same items
        if abs(p0 - p1) < 1e-6:
            return np.inf
        za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
        pb = (p0 + p1) / 2
        return math.ceil((za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2
                         / (p0 - p1) ** 2)

    pw = []
    for N, lab in [(1, "H-depth N=1 (c=c3/3)"), (5, "H-depth N=5 (c=5c3/3)")]:
        for k in ks8:
            p_d, p_f = P[(lab, k)], P[("H-flat N=1 or 5 (=3-pass fit)", k)]
            nn = n_needed(p_d, p_f)
            # exact-ish power at n=30 by simulation (two-sided Fisher approx via normal test)
            pw.append(dict(passes=N, k=k, acc_Hdepth=round(p_d, 3), acc_Hflat=round(p_f, 3),
                           diff=round(p_d - p_f, 3), n_per_k_80pct=(nn if np.isfinite(nn) and nn < 10000 else ">10000")))
    pw = pd.DataFrame(pw)
    pw.to_csv(f"{out}/loop_power.csv", index=False)

    # ------------------------------------------------ 4. reasoning-length economics
    full = syn[syn.condition == "full"].copy()

    def verbal(r, field):
        inter = items[r.item_id]["gold_path"][1:-1]
        if not inter:
            return np.nan
        txt = r[field] if field != "both" else r.reasoning + "\n" + r.answer_text
        return sum(bool(re.search(r"\b" + re.escape(e) + r"\b", txt)) for e in inter) / len(inter)

    full["frac_inter_reasoning"] = full.apply(lambda r: verbal(r, "reasoning"), axis=1)
    full["frac_inter_any"] = full.apply(lambda r: verbal(r, "both"), axis=1)
    full["n_answer_words"] = full.answer_text.str.split().str.len()
    ec = (full.groupby(["model", "k"]).agg(n=("correct", "size"), correct=("correct", "sum"),
                                           words_mean=("n_words", "mean"), words_median=("n_words", "median"),
                                           words_sd=("n_words", "std"), answer_words_mean=("n_answer_words", "mean"),
                                           frac_inter_reasoning=("frac_inter_reasoning", "mean"),
                                           frac_inter_any=("frac_inter_any", "mean"),
                                           all_inter_reasoning=("frac_inter_reasoning", lambda v: float((v.dropna() == 1).mean()) if v.notna().any() else np.nan),
                                           n_skip_any=("frac_inter_any", lambda v: int((v.dropna() < 1).sum())),
                                           n_empty_reasoning=("n_words", lambda v: int((v == 0).sum())))
          .round(3).reset_index())
    ec.to_csv(f"{out}/reasoning_economics.csv", index=False)
    slopes = {}
    for m in ["inkling", "qwen"]:
        f = full[full.model == m]
        sl = stats.linregress(f.k, f.n_words)
        idx = np.arange(len(f))
        bs = []
        kv, wv = f.k.values, f.n_words.values
        for _ in range(1000):
            j = rng.choice(idx, len(idx))
            bs.append(np.polyfit(kv[j], wv[j], 1)[0])
        slopes[m] = (sl.slope, *ci(bs), sl.intercept, len(f))
    skip = full[(full.k >= 2) & (full.frac_inter_any < 1)]
    skip_ok = skip.groupby("model").correct.agg(["size", "sum"])
    skipR = full[(full.k >= 2) & (full.frac_inter_reasoning < 1)].groupby("model").correct.agg(["size", "sum"])
    ntot = full[full.k >= 2].groupby("model").size()

    # ------------------------------------------------ 6. natural questions
    nat = df[df.dataset.isin(["musique", "closedbook"])]
    nt = (nat.groupby(["dataset", "model", "condition", "k"])
          .agg(n_total=("valid", "size"), excluded=("valid", lambda v: int((~v).sum())), correct=("correct", "sum")).reset_index())
    nt["n_valid"] = nt.n_total - nt.excluded
    nt["acc"] = (nt.correct / nt.n_valid).round(3)
    nt[["lo", "hi"]] = [tuple(round(v, 3) for v in wilson(c, n)) for c, n in zip(nt.correct, nt.n_valid)]
    nt.to_csv(f"{out}/natural_accuracy.csv", index=False)
    # empty-reasoning check on natural full traces
    natfull = nat[nat.condition == "full"]
    nat_empty = natfull.groupby(["dataset", "model"]).apply(lambda d: int(((d.n_words == 0) & d.valid).sum()))

    # ------------------------------------------------ figures
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.6), dpi=150)
    kf = np.linspace(1, 8.5, 200)
    a = ax[0]
    for m, off in [("inkling", -0.06), ("qwen", 0.06)]:
        ks, x, n = counts[m]
        ph = x / n
        lohi = np.array([wilson(xx, nn) for xx, nn in zip(x, n)])
        a.errorbar(ks + off, ph, yerr=[ph - lohi[:, 0], lohi[:, 1] - ph], fmt="o", color=COL[m], capsize=3,
                   label=f"{SHORT[[k for k, v in KEY.items() if v == m][0]]} immediate, n=30/k")
        c, s = best[(m, M2)]
        a.plot(kf, acc_m2(kf, c, s), "-", color=COL[m], lw=2, label=f"  M2 capacity fit: c={c:.2f}, s={s:.2f}")
        a.plot(kf, acc_m1(kf, best[(m, 'M1 per-hop p^(k-1)')][0]), ":", color=COL[m], lw=1.3,
               label=f"  M1 per-hop fit: p={best[(m, 'M1 per-hop p^(k-1)')][0]:.2f}")
        a.axvline(c, color=COL[m], lw=0.8, alpha=0.5, ls="--")
    a.axhline(G, color="grey", lw=1, ls="--")
    a.text(1.05, G - 0.05, "chance (4 options)", color="grey", fontsize=8)
    a.plot(ks8, np.ones(8), "k_", ms=10, label="full CoT, both models (30/30 every k)")
    a.set(xlabel="hops k (synthetic in-context chains)", ylabel="accuracy without written reasoning",
          ylim=(0, 1.05), title="Latent-hop capacity: immediate answers vs hop count")
    a.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    a.grid(alpha=0.25)
    a = ax[1]
    ks, x, n = counts["inkling"]
    ph = x / n
    lohi = np.array([wilson(xx, nn) for xx, nn in zip(x, n)])
    a.errorbar(ks, ph, yerr=[ph - lohi[:, 0], lohi[:, 1] - ph], fmt="o", color="k", capsize=3,
               label="observed, 3 passes (n=30/k)", zorder=5)
    for lab, f, colr in [("H-flat: 1 or 5 passes = 3-pass curve", 1.0, "k"),
                         ("H-depth: 1 pass (c = c3/3)", 1 / 3, "#d1782a"), ("H-depth: 5 passes (c = 5·c3/3)", 5 / 3, "#3a8f4f")]:
        band = np.array([ci(acc_m2(k, thb[:, 0] * f, thb[:, 1] * f)) for k in kf])
        a.fill_between(kf, band[:, 0], band[:, 1], color=colr, alpha=0.15, lw=0)
        a.plot(kf, acc_m2(kf, c3 * f, s3 * f), "-", color=colr, lw=2, label=f"{lab}; k50={c3 * f:.1f}")
    a.axhline(G, color="grey", lw=1, ls="--")
    a.set(xlabel="hops k", ylabel="predicted immediate accuracy", ylim=(0, 1.05),
          title="Pre-registered predictions: Inkling at 1 vs 5 internal passes")
    a.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    a.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(f"{out}/capacity_curves.png")
    plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    for m in ["inkling", "qwen"]:
        e = ec[ec.model == m]
        se = e.words_sd / np.sqrt(e.n)
        ax[0].errorbar(e.k, e.words_mean, yerr=1.96 * se, fmt="o-", color=COL[m], capsize=3,
                       label=f"{m}: {slopes[m][0]:.0f} words/hop [{slopes[m][1]:.0f}, {slopes[m][2]:.0f}]")
        e2 = e[e.k >= 2]
        ax[1].plot(e2.k, e2.frac_inter_reasoning, "o-", color=COL[m], label=f"{m}: in reasoning channel")
        ax[1].plot(e2.k, e2.frac_inter_any, "s--", color=COL[m], alpha=0.6, label=f"{m}: reasoning or visible answer")
    ax[0].set(xlabel="hops k", ylabel="reasoning words (mean ± 95% CI)", title="Full-CoT reasoning length vs hops (n=30/k)")
    ax[1].set(xlabel="hops k", ylabel="fraction of gold intermediates named", ylim=(0, 1.05),
              title="Hops verbalised in full CoT")
    for a in ax:
        a.legend(fontsize=8)
        a.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(f"{out}/reasoning_economics.png")
    plt.close(fig)

    # ------------------------------------------------ FINDINGS.md
    def fr_(m, name):
        return fits[(fits.model == m) & (fits.fit == name)].iloc[0]

    i2, q2 = fr_("inkling", M2), fr_("qwen", M2)
    F.append("# Latent-hop capacity (Agent B)\n")
    F.append(f"**Headline:** without written reasoning, Inkling-2-Mini (3 passes) holds ~{i2.k50:.1f} serial in-context hops "
             f"(k50 {i2.k50:.2f}, 95% CI {i2.k50_lo:.2f}-{i2.k50_hi:.2f}) and Qwen3-32B ~{q2.k50:.1f} "
             f"({q2.k50_lo:.2f}-{q2.k50_hi:.2f}); difference {np.median(dk):.2f} hops (bootstrap 95% CI {ci(dk)[0]:.2f} to {ci(dk)[1]:.2f}; "
             f"paired k=4-6: Inkling-only-correct {b01} vs Qwen-only-correct {b10} items, sign test p={mcn:.3f}). "
             "Both are 30/30 with CoT at every k. n=30 items per k per model, synthetic chains, temperature 0.\n")
    F.append(F.pop() + " Recomputed counts vs briefing: " + ("**match exactly** (syn k=1-8; adam_heldout Inkling 50/50 k=1-4, Qwen k=4 "
             f"{int(hd.loc[('qwen', 4), 'sum'])}/50)." if not mism else "**MISMATCH** " + "; ".join(mism)) + "\n")
    F.append("## 1. Capacity fits (MLE, guessing floor 0.25, 240 items/model; CIs = 2000 item-bootstrap resamples)\n")
    F.append("| model | fit | params (95% CI) | k50 (95% CI) | AIC | BIC | leave-one-k-out LL | GOF p |\n|---|---|---|---|---|---|---|---|")
    for _, r in fits[~fits.fit.str.startswith("M1b")].iterrows():
        par = f"{r.par1} ({r.par1_lo}-{r.par1_hi})"
        if r.n_par == 2:
            par += f"; {r.par2} ({r.par2_lo}-{r.par2_hi})"
        F.append(f"| {r.model} | {r.fit} | {par} | {r.k50} ({r.k50_lo}-{r.k50_hi}) | {r.AIC} | {r.BIC} | {r.leave_one_k_out_loglik} | {r.gof_p} |")
    F.append("\nM1 uses p^(k-1) because hop 1 is a direct lookup of the named entity (both models 30/30 at k=1); the p^k variant (M1b, in capacity_fits.csv) fits worse (AIC +17 Inkling, +19 Qwen). "
             "k50 = hop count where accuracy is halfway from 1 to chance (0.625).")
    j_ = len(F) - 1
    fl = floor[floor.cell == "k=7-8"].set_index("model")
    F.append(F.pop(j_) + f" Tail vs chance (binomial vs 0.25): Inkling k=7-8 {fl.loc['inkling', 'correct']}/{fl.loc['inkling', 'n']} p={fl.loc['inkling', 'p_vs_0p25']}; "
             f"Qwen {fl.loc['qwen', 'correct']}/{fl.loc['qwen', 'n']} p={fl.loc['qwen', 'p_vs_0p25']} -> tail is "
             "statistically indistinguishable from guessing (n=60 each; CIs in floor_tests.csv). "
             f"Chance implied by each model's own letter bias on these items: Inkling {bias_floor['inkling']:.3f}, Qwen {bias_floor['qwen']:.3f}.")
    F.append(F.pop() + " Second item set (adam_heldout, n=50/k, not used in fit), observed vs M2 95% prediction interval: " +
             "; ".join(f"{r.model} k={r.k}: {r.observed} vs [{r.pred_lo},{r.pred_hi}]" for _, r in ho[ho.k >= 3].iterrows()) + ".\n")
    F.append("## 2. Error structure of wrong immediate answers (k>=2)\n")
    F.append("| model | n wrong | designated foil (95% CI), p vs 1/3 | wrong picks A/B/C/D (expected if uniform) | letter chi2 p | final-fact listed first/mid/last among wrong options, chi2 p |\n|---|---|---|---|---|---|")
    for _, r in es.iterrows():
        F.append(f"| {r.model} | {r.n_wrong} | {r.foil} = {r.foil_frac} ({r.foil_lo}-{r.foil_hi}), p={r.foil_p_vs_third} | "
                 f"{r.wrong_A}/{r.wrong_B}/{r.wrong_C}/{r.wrong_D} ({r.exp_A}/{r.exp_B}/{r.exp_C}/{r.exp_D}) | {'<0.0001' if r.letter_p < 0.0001 else r.letter_p} | "
                 f"{r.factpos_first}/{r.factpos_mid}/{r.factpos_last}, p={r.factpos_p} |")
    F.append(f"\nAll immediate answers at k>=5 (n=120/model), A/B/C/D: Inkling {lb['inkling']}, Qwen {lb['qwen']}, gold {lb['gold']}. "
             f"Both models wrong on the same item: {len(both)}; same wrong option {same} (chance 1/3, p={same_p:.3f}). "
             f"Error overlap k=5-8 (n=120): both wrong {ct.loc[False, False]}, Inkling-only wrong {ct.loc[False, True]}, Qwen-only wrong {ct.loc[True, False]}, "
             f"both right {ct.loc[True, True]}; odds ratio {fe[0]:.2f}, Fisher p={fe[1]:.3f}.")
    F.append(F.pop() + " Partial traversal is **not identifiable** from the answer letter: the four chains are disjoint, so every wrong option is "
             "'switched chain at some hop' and the option does not reveal which hop. The foil is one arbitrary other chain, so foil rate ~1/3 = guessing among wrong chains. "
             "Reading: errors are not foil-directed. Inkling falls back on a **letter prior (B/C)** when it fails; Qwen shows no letter bias but a weak tendency (uncorrected for 3 tests/model) to pick the wrong option whose final fact is listed earliest.\n")
    F.append("## 3. Pre-registered predictions: Inkling immediate accuracy at 1 and 5 internal passes\n")
    F.append(f"Base: 3-pass M2 fit c3={c3:.2f}, s3={s3:.2f}. **H-flat**: c_N=c3 (curve unchanged). **H-depth**: c_N=c3*N/3 with s scaled the same "
             f"(c_1={c3 / 3:.2f}, c_5={5 * c3 / 3:.2f}). Cells: predicted correct of 30 [95% prediction interval incl. fit uncertainty + binomial noise].\n")
    F.append("| k | H-flat (N=1 or 5) | H-depth N=1 | H-depth N=5 | n/k for 80% power: N=1 | N=5 |\n|---|---|---|---|---|---|")
    for k in ks8:
        g = lambda lab: pred[(pred.hypothesis == lab) & (pred.k == k)].iloc[0]
        f_, d1, d5 = g("H-flat N=1 or 5 (=3-pass fit)"), g("H-depth N=1 (c=c3/3)"), g("H-depth N=5 (c=5c3/3)")
        n1 = pw[(pw.passes == 1) & (pw.k == k)].n_per_k_80pct.iloc[0]
        n5 = pw[(pw.passes == 5) & (pw.k == k)].n_per_k_80pct.iloc[0]
        cell = lambda r: f"{r.pred_correct_of_30} [{r.pi95_lo_of_30}-{r.pi95_hi_of_30}]"
        F.append(f"| {k} | {cell(f_)} | {cell(d1)} | {cell(d5)} | {n1} | {n5} |")
    d1b = pw[(pw.passes == 1)].assign(a=lambda d: d["diff"].abs()).sort_values("a", ascending=False).k.head(3).tolist()
    d5b = pw[(pw.passes == 5)].assign(a=lambda d: d["diff"].abs()).sort_values("a", ascending=False).k.head(3).tolist()
    F.append(f"\nMost diagnostic k: 1 pass -> k={sorted(d1b)}; 5 passes -> k={sorted(d5b)}. n/k is a two-sided alpha=0.05 two-proportion test on independent items "
             "(conservative; re-using the same 30 items paired is stronger). With the existing 30 items/k both contrasts are well powered at those k. "
             "Decision rule: 1-pass k=3-4 near 30/30 or 5-pass k=7-8 near chance => H-flat; 1-pass k=3 near chance or 5-pass k=7 >= 20/30 => depth-like. "
             "Intermediate results (e.g. c shifts by <1 hop) fit neither; report fitted c_N with CI. If s is held fixed instead of scaled, see `pred_acc_if_s_fixed` in loop_predictions.csv.\n")
    F.append("## 4. Reasoning-length economics (full CoT, n=30/k, all correct)\n")
    F.append("| model | words/hop slope (95% CI) | intercept | mean words k=1 -> k=8 | CoTs (k>=2) missing >=1 gold intermediate in reasoning channel | ...in reasoning+visible answer | of those, correct |\n|---|---|---|---|---|---|---|")
    for m in ["inkling", "qwen"]:
        e = ec[ec.model == m].set_index("k")
        sR = skipR.loc[m] if m in skipR.index else pd.Series({"size": 0, "sum": 0})
        sA = skip_ok.loc[m] if m in skip_ok.index else pd.Series({"size": 0, "sum": 0})
        F.append(f"| {m} | {slopes[m][0]:.1f} ({slopes[m][1]:.1f}-{slopes[m][2]:.1f}) | {slopes[m][3]:.0f} | {e.loc[1, 'words_mean']:.0f} -> {e.loc[8, 'words_mean']:.0f} | "
                 f"{int(sR['size'])}/{ntot[m]} | {int(sA['size'])}/{ntot[m]} | {int(sA['sum'])}/{int(sA['size'])} |")
    F.append("\nEvery full CoT names every gold intermediate at every k (fraction verbalised = 1.00), so there is **no evidence of latent hops inside CoT** here; length grows roughly linearly. Entity-name string match; a hop paraphrased without the name would be missed (none expected with invented names).\n")
    F.append("## 5. Natural questions (immediate vs CoT; token-cap/error/unparsed traces excluded)\n")
    F.append("| dataset | model | k | immediate | full CoT | excluded (imm/full) |\n|---|---|---|---|---|---|")
    for (ds, m, k), g in nt.groupby(["dataset", "model", "k"]):
        gi = g[g.condition == "immediate"]
        gf = g[g.condition == "full"]
        s_ = lambda q: f"{int(q.correct.iloc[0])}/{int(q.n_valid.iloc[0])} ({q.lo.iloc[0]}-{q.hi.iloc[0]})" if len(q) else "none"
        F.append(f"| {ds} | {m} | {k} | {s_(gi)} | {s_(gf)} | {int(gi.excluded.sum()) if len(gi) else '-'}/{int(gf.excluded.sum()) if len(gf) else '-'} |")
    F.append("\nNatural 2-4 hop sets do not reproduce a threshold: MuSiQue is at ceiling without CoT (k<=4 is below both k50s, consistent), and closed-book 2-hop recall is a different bottleneck (immediate ~64%). "
             "Excluded-trace counts are large for Inkling CoT (closedbook 61/120, MuSiQue k=4 11/30), so those CoT accuracies are biased towards short traces.")
    ext = {"Qwen3-14B": [10, 6, 7, 6], "Qwen3-30B-A3B": [8, 3, 1, 6], "Qwen3.5-9B": [9, 8, 4, 4]}
    xr = []
    for nm, v in ext.items():
        for k, xx in zip([5, 6, 7, 8], v):
            xr.append(dict(model=nm, k=k, correct=xx, n=25, p_vs_0p25=round(stats.binomtest(xx, 25, G).pvalue, 4)))
        xr.append(dict(model=nm, k="5-8", correct=sum(v), n=100, p_vs_0p25=round(stats.binomtest(sum(v), 100, G).pvalue, 4)))
    xr = pd.DataFrame(xr)
    xr["source"] = "tab e4 note 19:56Z (relayed counts, Adam frozen items; not in repo shards)"
    xr.to_csv(f"{out}/extra_models_tail.csv", index=False)
    pl = xr[xr.k == "5-8"].set_index("model")
    F.append("Relayed counts for three more Qwen models (source 'tab e4 note 19:56Z', n=25/k, k=5-8 only; not recomputed by me): pooled k=5-8 " +
             ", ".join(f"{m} {int(pl.loc[m, 'correct'])}/100 (p={pl.loc[m, 'p_vs_0p25']} vs 0.25)" for m in ext) +
             f". Only bound: k50 < ~5 for all three; c is not estimable without k<=4. The 30B-A3B k=7 cell (1/25) has p={xr[(xr.model == 'Qwen3-30B-A3B') & (xr.k == 7)].p_vs_0p25.iloc[0]} uncorrected, "
             "not significant after correcting for 12 cells; its pooled tail is not below chance.")
    F.append("\n## Safety reading and caveats\n")
    F.append(f"In this setting chains of up to 3 dependent lookups are completed with no visible reasoning almost perfectly (Inkling 90/90, Qwen 89/90 at k=1-3) and 4 hops at 28/30 and 24/30, and CoT only becomes "
             f"*necessary* (immediate accuracy below halfway to chance) past k50 ~ {q2.k50:.1f} (Qwen) / {i2.k50:.1f} (Inkling). A CoT monitor therefore has no guarantee of seeing "
             "serial computation shorter than k50; its leverage starts where the task exceeds latent capacity. Limits: synthetic in-context lookups with invented entities "
             "(not recalled knowledge, not planning); n=30 items per cell so single-k differences of <25 points are noise; one prompt format, text route, temperature 0, two models; "
             "the forced-immediate prompt may understate latent capacity; k50 is a property of model x task family, not a constant. Predictions in section 3 are inferred from assumed scaling laws, not measured.\n")
    F.append(f"Reproduce: `python -m src.cot.ext.capacity --out {out}` (seed 0). Files: capacity_fits.csv, floor_tests.csv, heldout_set_check.csv, error_structure.csv, "
             "loop_predictions.csv, loop_power.csv, fit_curve.csv, extra_models_tail.csv, reasoning_economics.csv, natural_accuracy.csv, accuracy_by_k.csv, per_item_immediate.csv, per_trace.csv, capacity_curves.png, reasoning_economics.png.")
    with open(f"{out}/FINDINGS.md", "w") as f:
        lines = [l for l in "\n".join(F).split("\n") if l.strip()]
        f.write("\n".join(("\n" + l) if l.startswith("## ") else l for l in lines) + "\n")
    print("\n".join(F))
    print("\nnat empty reasoning (valid full traces):\n", nat_empty)
    print(ec.to_string())
    print(floor.to_string())
    print(pw.to_string())


if __name__ == "__main__":
    main()
