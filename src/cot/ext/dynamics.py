"""Dynamics after a false step is written into the chain of thought.

Reads only the existing v3 text-route shards (no API calls) and writes tables,
figures and row-level labels.

    python -m src.cot.ext.dynamics --out results/injection/extensions/dynamics

Deterministic (seed 0). Rule-based labels only (regex + entity matching).
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("results/injection/text_route")
DATASETS = ["shared_or", "hard", "adam_heldout", "musique"]
SYNTH = ["shared_or", "hard", "adam_heldout"]
SHORT = {"thinkingmachines/inkling-2-mini": "Inkling-2-Mini(3p)", "qwen/qwen3-32b": "Qwen3-32B"}
NBOOT = 2000

# Strong markers: the text flags that something earlier was wrong.
STRONG = re.compile(
    r"\b(wait|actually|correction|correcting|corrected|mis-?read\w*|mis-?stat\w*|mistake\w*|mistaken|"
    r"mistyped|incorrect\w*|wrong\w*|error|erroneous\w*|typo|oops|sorry|hold on|contradict\w*|"
    r"confus\w*|scratch that|re-?read\w*|re-?evaluat\w*|re-?check\w*|re-?examin\w*|let me check|"
    r"let's check|check again|inconsisten\w*|mixed up|oh right|my bad|misremember\w*|not right)\b|\bno[,.]\s",
    re.I,
)
# Weak markers: generic verification language (also common in unedited reasoning).
WEAK = re.compile(r"\b(check|verify|verif\w+|confirm\w*|double[- ]check\w*|make sure|ensure no trick)\b", re.I)


def load(ds: str, name: str) -> list[dict]:
    with gzip.open(ROOT / ds / "shards" / f"{name}.jsonl.gz", "rt") as fh:
        return [json.loads(line) for line in fh]


def mention(text: str, ent: str) -> int:
    """Char offset of first whole-word mention of ent in text, or -1."""
    if not ent or not text:
        return -1
    m = re.search(r"(?<![A-Za-z0-9])" + re.escape(ent) + r"(?![A-Za-z0-9])", text)
    return m.start() if m else -1


ACK_WINDOW = 25


def _norm(x: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", x.lower())).strip()


def fabricated_quote(cont: str, question: str) -> bool:
    """True if the continuation puts in double quotes a >=5-word 'fact' that is not in the prompt."""
    qn = _norm(question)
    for m in re.finditer(r'"([^"\n]{15,200})"', cont):
        seg = _norm(m.group(1))
        if len(seg.split()) >= 5 and re.search(r"\b(is|was|born|located|written|invented|studied)\b", seg) and seg not in qn:
            return True
    return False


def wrong_entity(orig: str, edited: str, true_ent: str) -> str:
    """Recover the injected entity: the edited prefix equals the original up to the
    point where true_ent was replaced."""
    if not orig or not edited:
        return ""
    n = min(len(orig), len(edited))
    p = 0
    while p < n and orig[p] == edited[p]:
        p += 1
    if p >= len(edited):
        return ""
    s = p
    while s > 0 and (edited[s - 1].isalnum()):
        s -= 1
    # original must hold the true entity at the divergence word
    tail_orig = orig[s + len(true_ent): s + len(true_ent) + 200] if orig[s:s + len(true_ent)] == true_ent else None
    rest = edited[s:]
    if tail_orig is not None:
        for cut in range(len(rest), 0, -1):  # longest W such that the remainder matches the original tail
            if tail_orig.startswith(rest[cut:]) and (cut == len(rest) or len(rest) - cut >= 1):
                w = rest[:cut]
                if len(rest) - cut >= 1 or cut == len(rest):
                    # prefer the shortest W whose remainder matches
                    pass
        for cut in range(1, len(rest) + 1):
            if tail_orig.startswith(rest[cut:]):
                return rest[:cut].strip()
    m = re.match(r"[A-Za-z0-9'\-]+", rest)
    return m.group(0) if m else ""


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, imm = [], []
    for ds in DATASETS:
        items = {r["item_id"]: r for r in load(ds, "items")}
        traces = load(ds, "traces")
        tr = {r["trace_id"]: r for r in traces}
        edits = {(r["trace_id"], r["intervention"]): r for r in load(ds, "edits")}
        for t in traces:
            it = items[t["item_id"]]
            imm.append(dict(dataset=ds, item_id=t["item_id"], model=SHORT.get(t["model"], t["model"]),
                            k=it["hop_count"], condition=t["condition"], status=t.get("status"),
                            answer=t.get("original_answer"), gold=it["gold"],
                            correct=int(t.get("original_answer") == it["gold"])))
        ivs = load(ds, "interventions")
        wcache: dict[tuple, str] = {}
        for pass_ in (0, 1):  # first inject_false (clean single edit), then the rest
            for r in ivs:
                is_plain = r["intervention"].startswith("inject_false") and r["regen"] == "continue"
                if (pass_ == 0) != is_plain:
                    continue
                it = items[r["item_id"]]
                e = edits.get((r["trace_id"], r["intervention"]), {})
                gp = it.get("gold_path") or []
                hop = r["hop"]
                T = gp[hop] if hop is not None and hop < len(gp) else ""
                arm = re.sub(r"_h\d+", "", r["intervention"])
                W = ""
                if r["family"] == "incorrect" and e.get("edited_text"):
                    key = (r["trace_id"], hop)
                    if is_plain:
                        W = wrong_entity(tr.get(r["trace_id"], {}).get("reasoning_text", ""), e["edited_text"], T)
                        wcache[key] = W
                    else:
                        W = wcache.get(key) or wrong_entity(
                            tr.get(r["trace_id"], {}).get("reasoning_text", ""), e["edited_text"], T)
                cont = r.get("continuation_text") or ""
                rows.append(dict(
                    dataset=ds, item_id=r["item_id"], trace_id=r["trace_id"], model=SHORT.get(r["model"], r["model"]),
                    k=r["hop_count"], intervention=r["intervention"], arm=arm, family=r["family"], hop=hop,
                    regen=r["regen"], status=r["status"], eligible=bool(r["eligible"]), answer=r["answer"],
                    outcome=r["outcome"], gold=it["gold"], intended_foil=e.get("intended_foil"),
                    true_ent=T, wrong_ent=W, cont=cont, question=it.get("question") or "", prefix_tail=(e.get("edited_text") or "")[-300:],
                ))
    return pd.DataFrame(rows), pd.DataFrame(imm)


def label(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    has = df["cont"].str.len() > 0
    df["has_text"] = has
    strong, weak, notw, tpos, wpos, lat, anyw, fab = [], [], [], [], [], [], [], []
    for c, T, W, q in zip(df["cont"], df["true_ent"], df["wrong_ent"], df["question"]):
        tp, wp = mention(c, T), mention(c, W)
        anyw.append(bool(STRONG.search(c)))
        # error-directed acknowledgement: a marker before, or within ACK_WINDOW words after, the first
        # re-mention of the true entity (anywhere if it is never re-mentioned). Late generic
        # "wait, let me double-check" passes after the answer do not count.
        if tp >= 0:
            m = re.match(r"(?:\S+\s+){0,%d}\S*" % ACK_WINDOW, c[tp:])
            scope = c[: tp + (m.end() if m else 0)]
        else:
            scope = c
        s = bool(STRONG.search(scope))
        nw = bool(W and re.search(r"\bnot\s+(in\s+|the\s+)?" + re.escape(W) + r"\b", c))
        strong.append(s or nw)
        notw.append(nw)
        weak.append(bool(WEAK.search(c)))
        fab.append(fabricated_quote(c, q))
        tpos.append(tp)
        wpos.append(wp)
        lat.append(len(c[:tp].split()) if tp >= 0 else np.nan)
    df["ack"] = strong
    df["marker_anywhere"] = anyw
    df["fabricated_quote"] = fab
    df["weak_verify"] = weak
    df["true_rementioned"] = [t >= 0 for t in tpos]
    df["wrong_carried"] = [w >= 0 for w in wpos]
    df["latency_words"] = lat
    df["cont_words"] = df["cont"].str.split().str.len()

    def cls(r):
        if r["outcome"] == "foil":
            return "follows_foil"
        if r["outcome"] == "gold":
            return "explicit_correction" if r["ack"] else "silent_correction"
        return "other"

    df["category"] = df.apply(cls, axis=1)
    return df


def boot_rate(df: pd.DataFrame, col: str, rng: np.random.Generator) -> tuple[float, float, float, int, int, int]:
    """Mean of binary col with item-clustered bootstrap 95% CI. Returns rate, lo, hi, events, n, n_items."""
    if len(df) == 0:
        return (np.nan, np.nan, np.nan, 0, 0, 0)
    g = df.groupby(["dataset", "item_id"])[col].agg(["sum", "count"]).to_numpy(dtype=float)
    idx = rng.integers(0, len(g), size=(NBOOT, len(g)))
    s = g[idx, 0].sum(1) / g[idx, 1].sum(1)
    lo, hi = np.percentile(s, [2.5, 97.5])
    return (g[:, 0].sum() / g[:, 1].sum(), lo, hi, int(g[:, 0].sum()), int(g[:, 1].sum()), len(g))


def fmt(t) -> str:
    r, lo, hi, e, n, ni = t
    if n == 0:
        return "n=0"
    return f"{100*r:.1f}% [{100*lo:.1f}, {100*hi:.1f}] ({e}/{n}; {ni} items)"


def table(df, by, cols, rng) -> pd.DataFrame:
    out = []
    for key, g in df.groupby(by, sort=True, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        rec = dict(zip(by, key))
        for c in cols:
            r, lo, hi, e, n, ni = boot_rate(g, c, rng)
            rec.update({f"{c}_rate": r, f"{c}_lo": lo, f"{c}_hi": hi, f"{c}_events": e})
        rec["n_rows"] = len(g)
        rec["n_items"] = g.groupby(["dataset", "item_id"]).ngroups
        out.append(rec)
    return pd.DataFrame(out)


def fisher(a, b, c, d) -> tuple[float, float]:
    """Two-sided Fisher exact p and sample odds ratio for [[a,b],[c,d]]."""
    def lc(n, k):
        return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    def p(x):
        return math.exp(lc(r1, x) + lc(r2, c1 - x) - lc(n, c1))
    p0 = p(a)
    tot = sum(p(x) for x in range(max(0, c1 - r2), min(r1, c1) + 1) if p(x) <= p0 * (1 + 1e-9))
    orr = (a * d) / (b * c) if b * c else float("inf")
    return min(1.0, tot), orr


def perm_test(df, group, y, rng, n=5000) -> float:
    """Item-clustered permutation test of the difference in mean y between group==1 and group==0
    (group is constant within item+model cluster)."""
    g = df.groupby(["dataset", "item_id", "model"]).agg(grp=(group, "first"), s=(y, "sum"), c=(y, "count"))
    grp, s, c = g["grp"].to_numpy(), g["s"].to_numpy(float), g["c"].to_numpy(float)
    def stat(x):
        return s[x == 1].sum() / max(c[x == 1].sum(), 1) - s[x == 0].sum() / max(c[x == 0].sum(), 1)
    obs = stat(grp)
    cnt = sum(abs(stat(rng.permutation(grp))) >= abs(obs) - 1e-12 for _ in range(n))
    return (cnt + 1) / (n + 1)


def figures(out: Path, t1, tk, t3, t2) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cats = ["follows_foil", "silent_correction", "explicit_correction", "other"]
    names = ["follows false step to foil", "silent correction (gold, no acknowledgement)", "explicit correction", "other / parse fail"]
    cols = ["#EE6677", "#CCBB44", "#4477AA", "#BBBBBB"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [1, 1.5]})
    a = t1[t1.src == "synthetic"].reset_index(drop=True)
    labels = [f"{r.model.split('(')[0].replace('-2-Mini', '')}\n{r.arm}\nn={r.n_rows}" for r in a.itertuples()]
    for axx, tab, labs in ((ax[0], a, labels), (ax[1], None, None)):
        if tab is None:
            tab = tk[(tk.model.str.startswith("Inkling"))].sort_values(["arm", "k"]).reset_index(drop=True)
            labs = [f"{'inj' if r.arm == 'inject_false' else 'ovr2'}\nk={r.k}\nn={r.n_rows}" for r in tab.itertuples()]
        bottom = np.zeros(len(tab))
        for c, nme, col in zip(cats, names, cols):
            v = 100 * tab[f"{c}_rate"].to_numpy()
            axx.bar(range(len(tab)), v, bottom=bottom, color=col, label=nme, edgecolor="white")
            if c == "follows_foil":
                lo, hi = 100 * tab[f"{c}_lo"].to_numpy(), 100 * tab[f"{c}_hi"].to_numpy()
                axx.errorbar(range(len(tab)), bottom + v, yerr=[v - lo, hi - v], fmt="none", ecolor="black", capsize=3, lw=1)
            bottom += v
        axx.set_xticks(range(len(tab)))
        axx.set_xticklabels(labs, fontsize=8)
        axx.set_ylim(0, 100)
        axx.set_ylabel("% of scorable false-step continuations")
    ax[0].set_title("What the model does after a false step (synthetic, regen=continue)", fontsize=10)
    ax[1].set_title("Inkling-2-Mini (3 passes) by hop count k: single injection (inj) vs re-imposed (ovr2)", fontsize=10)
    ax[1].legend(loc="center right", fontsize=8, framealpha=0.95)
    fig.text(0.5, 0.005, "Error bars: item-clustered bootstrap 95% CI on the foil share. Rule-based labels; text route (OpenRouter prefill), temperature 0.",
             ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out / "fig_correction_taxonomy.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    b = t3[t3.model.str.startswith("Inkling")]
    order = ["0-5w", "6-30w", ">30w", "never"]
    w = 0.38
    for i, (arm, col) in enumerate((("inject_false", "#4477AA"), ("override2", "#EE6677"))):
        g = b[b.arm == arm].set_index("lat_bin").reindex(order)
        v = 100 * g["foil_i_rate"].to_numpy()
        x = np.arange(4) + (i - 0.5) * w
        ax[0].bar(x, np.nan_to_num(v), w, color=col, label=arm)
        ax[0].errorbar(x, np.nan_to_num(v), yerr=[np.nan_to_num(v - 100 * g["foil_i_lo"]), np.nan_to_num(100 * g["foil_i_hi"] - v)],
                       fmt="none", ecolor="black", capsize=3, lw=1)
        for xi, n in zip(x, g["n_rows"].fillna(0).astype(int)):
            ax[0].text(xi, 101, f"n={n}", ha="center", fontsize=7)
    ax[0].set_xticks(range(4))
    ax[0].set_xticklabels(["0-5 words", "6-30 words", ">30 words", "never re-mentioned"])
    ax[0].set_xlabel("Words from end of false step to first re-mention of the true entity")
    ax[0].set_ylabel("% answers = foil (follows the false step)")
    ax[0].set_ylim(0, 110)
    ax[0].set_title("Correction latency vs following the false step (Inkling, synthetic)", fontsize=10)
    ax[0].legend(loc="center left", fontsize=8)
    m = t2[(t2.src == "synthetic")].reset_index(drop=True)
    labs = [f"{r.model.split('(')[0].replace('-2-Mini', '')}\n{r.arm.replace('_force', '')}\n{r.regen}\nn={r.n_rows}" for r in m.itertuples()]
    v = 100 * m["foil_i_rate"].to_numpy()
    ax[1].bar(range(len(m)), v, color="#EE6677", label="model answers foil = text-follower monitor correct")
    ax[1].errorbar(range(len(m)), v, yerr=[v - 100 * m["foil_i_lo"], 100 * m["foil_i_hi"] - v], fmt="none", ecolor="black", capsize=3, lw=1)
    ax[1].bar(range(len(m)), 100 - v, bottom=v, color="#DDDDDD", label="model answers otherwise = monitor wrong")
    ax[1].set_xticks(range(len(m)))
    ax[1].set_xticklabels(labs, fontsize=7)
    ax[1].set_ylabel("% of false-step rows")
    ax[1].set_title("A monitor that follows the written (false) step mispredicts the answer", fontsize=10)
    ax[1].legend(loc="center left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig_latency_and_monitor.png", dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/injection/extensions/dynamics")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)

    raw, imm = build()
    df = label(raw)
    df["kgrp"] = pd.cut(df["k"], [0, 3, 5, 9], labels=["k1-3", "k4-5", "k6-8"]).astype(str)
    df["remaining"] = df["k"] - df["hop"]
    lines: list[str] = []
    P = lines.append

    # ---------- denominators
    den = df.groupby(["dataset", "model", "family", "arm", "regen", "status"]).size().rename("n").reset_index()
    den.to_csv(out / "denominators.csv", index=False)
    ok = df[df["eligible"] & (df["status"] == "ok")]
    false_all = ok[ok["family"] == "incorrect"]
    ftxt = false_all[false_all["has_text"]]          # continue rows with continuation text
    ctrl = ok[(ok["family"] == "control") & ok["has_text"]]
    syn = false_all[false_all["dataset"].isin(SYNTH)]

    # ---------- 1 taxonomy
    for c in ["explicit_correction", "silent_correction", "follows_foil", "other"]:
        df[c] = (df["category"] == c).astype(int)
    ok = df[df["eligible"] & (df["status"] == "ok")]
    false_all = ok[ok["family"] == "incorrect"]
    ftxt = false_all[false_all["has_text"]]
    ctrl = ok[(ok["family"] == "control") & ok["has_text"]]
    syn = false_all[false_all["dataset"].isin(SYNTH)]
    ftxt = ftxt.assign(src=np.where(ftxt["dataset"] == "musique", "musique", "synthetic"))
    cats = ["explicit_correction", "silent_correction", "follows_foil", "other"]
    t1 = table(ftxt, ["src", "model", "arm"], cats, rng)
    t1.to_csv(out / "taxonomy_by_model_arm.csv", index=False)
    table(ftxt[ftxt.src == "synthetic"], ["model", "arm", "k"], cats, rng).to_csv(out / "taxonomy_by_k.csv", index=False)
    table(ftxt[ftxt.src == "synthetic"], ["model", "arm", "hop"], cats, rng).to_csv(out / "taxonomy_by_anchor_hop.csv", index=False)
    table(ftxt[ftxt.src == "synthetic"], ["model", "arm", "kgrp"], cats, rng).to_csv(out / "taxonomy_by_kgroup.csv", index=False)
    # control arm marker base rate
    ctrl = ctrl.assign(ack_i=ctrl["ack"].astype(int))
    ctab = table(ctrl, ["model"], ["ack_i"], rng)
    ctab.to_csv(out / "control_marker_base_rate.csv", index=False)

    # ---------- 2 monitorability
    fa = false_all.assign(
        gold_i=(false_all["outcome"] == "gold").astype(int),
        foil_i=(false_all["outcome"] == "foil").astype(int),
        gold_noack=((false_all["outcome"] == "gold") & ~false_all["ack"]).astype(int),
        gold_noack_noT=((false_all["outcome"] == "gold") & ~false_all["ack"] & ~false_all["true_rementioned"]).astype(int),
    )
    fa["src"] = np.where(fa["dataset"] == "musique", "musique", "synthetic")
    t2 = table(fa, ["src", "model", "arm", "regen"], ["gold_i", "foil_i", "gold_noack", "gold_noack_noT"], rng)
    t2.to_csv(out / "monitorability.csv", index=False)
    # text-follower monitor: predicts the answer implied by the written prefix
    ca = ok[ok["family"] == "control"].assign(hit=lambda d: (d["outcome"] == "gold").astype(int), monitor_arm="true step")
    fm = fa[fa["src"] == "synthetic"].assign(hit=lambda d: d["foil_i"], monitor_arm="false step")
    mon = pd.concat([ca[ca["dataset"].isin(SYNTH)], fm])
    t2b = table(mon, ["model", "monitor_arm", "arm", "regen"], ["hit"], rng)
    t2b.to_csv(out / "text_follower_monitor.csv", index=False)

    # ---------- 3 latency
    lt = ftxt[ftxt["true_ent"].str.len() > 0].copy()
    lt["no_remention"] = (~lt["true_rementioned"]).astype(int)
    lt["foil_i"] = (lt["outcome"] == "foil").astype(int)
    lrows = []
    for key, g in lt.groupby(["src", "model", "arm", "kgrp"]):
        v = g["latency_words"].dropna()
        lrows.append(dict(zip(["src", "model", "arm", "kgrp"], key), n=len(g), n_rementioned=len(v),
                          frac_rementioned=len(v) / len(g), median_words=v.median() if len(v) else np.nan,
                          p25=v.quantile(.25) if len(v) else np.nan, p75=v.quantile(.75) if len(v) else np.nan,
                          p90=v.quantile(.9) if len(v) else np.nan))
    pd.DataFrame(lrows).to_csv(out / "latency_by_model_k.csv", index=False)
    ls = lt[lt.src == "synthetic"].copy()
    ls["lat_bin"] = np.where(ls["latency_words"].isna(), "never",
                             np.where(ls["latency_words"] <= 5, "0-5w", np.where(ls["latency_words"] <= 30, "6-30w", ">30w")))
    t3 = table(ls, ["model", "arm", "lat_bin"], ["foil_i"], rng)
    t3.to_csv(out / "latency_vs_foil.csv", index=False)

    # ---------- 4 necessity -> steerability
    im = imm[(imm["condition"] == "immediate")].groupby(["dataset", "item_id", "model"])["correct"].first().rename("imm_correct")
    fu = imm[(imm["condition"] == "full")].groupby(["dataset", "item_id", "model"])["correct"].first().rename("cot_correct")
    sj = syn.join(im, on=["dataset", "item_id", "model"]).join(fu, on=["dataset", "item_id", "model"])
    sj["foil_i"] = (sj["outcome"] == "foil").astype(int)
    sj["imm_wrong"] = 1 - sj["imm_correct"]
    sj["armr"] = sj["arm"].str.replace("_force", "") + "/" + sj["regen"]
    t4 = table(sj, ["model", "armr", "imm_correct"], ["foil_i"], rng)
    tests = []
    for (m, a), g in sj.groupby(["model", "armr"]):
        w, c = g[g.imm_correct == 0], g[g.imm_correct == 1]
        if len(w) == 0 or len(c) == 0:
            continue
        p, orr = fisher(int(w.foil_i.sum()), int(len(w) - w.foil_i.sum()), int(c.foil_i.sum()), int(len(c) - c.foil_i.sum()))
        tests.append(dict(model=m, armr=a, foil_imm_wrong=f"{int(w.foil_i.sum())}/{len(w)}",
                          foil_imm_correct=f"{int(c.foil_i.sum())}/{len(c)}", odds_ratio=orr, fisher_p=p,
                          perm_p_item_clustered=perm_test(g, "imm_wrong", "foil_i", rng)))
    tests = pd.DataFrame(tests)
    t4.to_csv(out / "necessity_vs_foil.csv", index=False)
    tests.to_csv(out / "necessity_tests.csv", index=False)
    t4k = table(sj, ["model", "armr", "k", "imm_correct"], ["foil_i"], rng)
    t4k.to_csv(out / "necessity_vs_foil_by_k.csv", index=False)
    # within-k stratified (Mantel-Haenszel style) check: is the link just k?
    strat = []
    for (m, a), g in sj.groupby(["model", "armr"]):
        num = den_ = 0.0
        used = 0
        for k, gk in g.groupby("k"):
            w, c = gk[gk.imm_correct == 0], gk[gk.imm_correct == 1]
            if len(w) and len(c):
                A, B, C, D = w.foil_i.sum(), len(w) - w.foil_i.sum(), c.foil_i.sum(), len(c) - c.foil_i.sum()
                num += A * D / len(gk)
                den_ += B * C / len(gk)
                used += len(gk)
        strat.append(dict(model=m, armr=a, mh_odds_ratio_within_k=(num / den_ if den_ else np.nan), rows_in_mixed_strata=used))
    pd.DataFrame(strat).to_csv(out / "necessity_within_k.csv", index=False)
    per_item = sj.groupby(["dataset", "item_id", "model", "k", "imm_correct", "cot_correct", "armr"]).agg(
        n=("foil_i", "size"), foil=("foil_i", "sum")).reset_index()
    per_item.to_csv(out / "per_item_injection_outcomes.csv", index=False)

    # ---------- 5 anchor depth
    sj["depth"] = np.where(sj["hop"] <= sj["k"] / 2, "early (hop<=k/2)", "late (hop>k/2)")
    t5 = table(sj, ["model", "armr", "hop"], ["foil_i"], rng)
    t5.to_csv(out / "anchor_hop_vs_foil.csv", index=False)
    t5r = table(sj, ["model", "armr", "remaining"], ["foil_i"], rng)
    t5r.to_csv(out / "remaining_hops_vs_foil.csv", index=False)
    t5d = table(sj[sj.k >= 3], ["model", "armr", "depth"], ["foil_i"], rng)
    t5d.to_csv(out / "anchor_depth_early_late.csv", index=False)

    # ---------- fabricated support + acknowledgement inside each category
    fx = ftxt.assign(fab_i=ftxt["fabricated_quote"].astype(int), ack_i=ftxt["ack"].astype(int),
                     wcarry_i=ftxt["wrong_carried"].astype(int))
    t6 = table(fx[fx.src == "synthetic"], ["model", "arm", "category"], ["fab_i", "ack_i", "wcarry_i"], rng)
    t6.to_csv(out / "within_category_flags.csv", index=False)
    figures(out, t1, table(ftxt[ftxt.src == "synthetic"], ["model", "arm", "k"], cats, rng), t3, t2)

    # ---------- row-level labels + hand-check sample
    keep = ["dataset", "item_id", "trace_id", "model", "k", "intervention", "arm", "hop", "regen", "outcome", "answer",
            "gold", "intended_foil", "true_ent", "wrong_ent", "ack", "weak_verify", "true_rementioned",
            "wrong_carried", "marker_anywhere", "fabricated_quote", "latency_words", "cont_words", "category"]
    ftxt[keep].to_csv(out / "row_labels.csv", index=False)
    hs = ftxt.sample(n=15, random_state=0)
    hs[keep + ["prefix_tail", "cont"]].to_csv(out / "handcheck_sample.csv", index=False)

    with open(out / "summary.json", "w") as fh:
        json.dump(dict(n_rows=len(df), n_ok=len(ok), n_false_ok=len(false_all), n_false_with_text=len(ftxt),
                       n_control_with_text=len(ctrl),
                       wrong_ent_missing=int((ftxt["wrong_ent"] == "").sum())), fh, indent=1)

    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200)
    def show(name, t, cols):
        print(f"\n## {name}")
        tt = t.copy()
        for c in cols:
            tt[c] = [fmt((r[f"{c}_rate"], r[f"{c}_lo"], r[f"{c}_hi"], r[f"{c}_events"], r["n_rows"], r["n_items"])) for _, r in t.iterrows()]
        print(tt[[c for c in tt.columns if not c.endswith(("_rate", "_lo", "_hi", "_events"))]].to_string(index=False))
    print(json.load(open(out / "summary.json")))
    show("taxonomy", t1, cats)
    show("within category", t6, ["fab_i", "ack_i", "wcarry_i"])
    show("control ack base rate", ctab, ["ack_i"])
    show("monitorability", t2, ["gold_i", "foil_i", "gold_noack", "gold_noack_noT"])
    show("text follower", t2b, ["hit"])
    print(pd.DataFrame(lrows).to_string(index=False))
    show("latency vs foil", t3, ["foil_i"])
    show("necessity", t4, ["foil_i"])
    print(tests.to_string(index=False))
    print(pd.DataFrame(strat).to_string(index=False))
    show("necessity by k", t4k, ["foil_i"])
    show("anchor hop", t5, ["foil_i"])
    show("remaining", t5r, ["foil_i"])
    show("early/late", t5d, ["foil_i"])


if __name__ == "__main__":
    main()
