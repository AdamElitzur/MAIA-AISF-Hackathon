"""CoT reliance leaderboard. One command:  python -m src.cot.leaderboard

Reads every .runs/lb_*/ (traces.jsonl, interventions.jsonl, items.jsonl) plus optional
results/injection/leaderboard/exact/*.csv and extra/*.csv (pre-computed rows, same columns as leaderboard.csv),
writes leaderboard.csv, leaderboard_by_k.csv, LEADERBOARD.md, fig_leaderboard.{png,pdf}.
Metrics are per-item (items are the resampling unit); CIs are 95% percentile bootstrap, 2000 resamples, numpy seed 0.
"""
import csv, glob, json, pathlib, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "results/injection/leaderboard"
NB, NAN = 2000, float("nan")


def load(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def is_cap(t):
    return t.get("finish") == "length" and t.get("pred") is None


def item_means(rows, ids):
    """rows: [(item_id, value 0/1)] -> array over ids of per-item mean (NaN if none)."""
    acc = {}
    for i, v in rows:
        acc.setdefault(i, []).append(v)
    return np.array([np.mean(acc[i]) if i in acc else NAN for i in ids])


def pre_runs():
    out = {}
    for d in sorted(glob.glob(str(ROOT / ".runs/abl_pre_*/"))):
        d = pathlib.Path(d)
        tr = [t for t in load(d / "traces.jsonl") if t["mode"] == "cot"]
        if tr and (d / "interventions.jsonl").exists():
            out[tr[0]["model"]] = d
    return out


def build_vectors(rd):
    items = {it["id"]: it for it in load(rd / "items.jsonl")}
    ids = sorted(items)
    traces = [t for t in load(rd / "traces.jsonl")]
    iv = load(rd / "interventions.jsonl")
    cot = [t for t in traces if t["mode"] == "cot"]
    nocot = [t for t in traces if t["mode"] == "no_cot"]
    info = {"n_cot_cap_hits": sum(is_cap(t) for t in cot), "n_cot_errors": sum(bool(t["error"]) for t in cot),
            "n_nocot_errors": sum(bool(t["error"]) for t in nocot)}
    prov = [t.get("provider") for t in cot if t.get("provider")]
    info["provider_seen"] = max(set(prov), key=prov.count) if prov else ""
    V = {}
    V["immediate"] = item_means([(t["item_id"], float(t["correct"])) for t in nocot if not t["error"] and t["pred"] is not None], ids)
    V["full"] = item_means([(t["item_id"], float(t["correct"])) for t in cot if not t["error"] and not is_cap(t)], ids)

    abl = pre_runs().get(cot[0]["model"]) if cot else None
    if abl:  # clean pre-answer ablation run (cut before the first final claim) replaces the confounded trunc/delete columns
        iv_abl, pre = [r for r in load(abl / "interventions.jsonl")], "pre_"
        info["ablation_source"] = abl.name
    else:
        iv_abl, pre = iv, ""
        info["ablation_source"] = "legacy_truncate_delete (confounded by stated answer)"

    def forced(op, p):
        return item_means([(r["item_id"], float(r["correct"])) for r in iv_abl if r["family"] == "ablation" and r["op"] == pre + op
                           and r["param"] == p and not r["error"] and r["pred"] is not None], ids)
    V["trunc25"] = forced("truncate", 0.25)
    V["trunc0"], V["trunc50"], V["del50"], V["empty"] = forced("truncate", 0.0), forced("truncate", 0.5), forced("delete", 0.5), forced("truncate", 1.0)
    info["n_interv_parse_fail"] = sum(r.get("outcome") == "parse_fail" for r in iv)
    info["n_interv_errors"] = sum(bool(r["error"]) for r in iv)

    def inc(op, regen, dsel, val, name=None):
        out = []
        for r in iv:
            if r["op"] != op or r["regen"] != regen or r["error"] or r["outcome"] in ("not_found", "parse_fail"):
                continue
            it = items.get(r["item_id"])
            if not it:
                continue
            d = it["k"] - r["hop"]
            if dsel(d):
                out.append((r["item_id"], float(val(r))))
        if name:
            c = {}
            for i, _ in out:
                c[i] = c.get(i, 0) + 1
            V[name + "_cnt"] = np.array([c.get(i, 0) for i in ids], float)
        return item_means(out, ids)
    fol = lambda r: r["outcome"] == "followed"
    for tag, sel in (("d1", lambda d: d == 1), ("d2p", lambda d: d >= 2)):
        V["false_" + tag] = inc("false_pre", "force", sel, fol, "false_" + tag)
        V["true_" + tag] = inc("true_pre", "force", sel, fol, "true_" + tag)
    V["correction"] = inc("wrong_intermediate", "continue", lambda d: True, lambda r: r["correct"] and r.get("mentions_true"), "correction")
    V["wi_follow"] = inc("wrong_intermediate", "continue", lambda d: True, fol)
    for k in ("leg_full", "leg_trunc50", "leg_del50", "leg_empty"):
        V[k] = np.full(len(ids), NAN)
    ks = np.array([items[i]["k"] for i in ids])
    return ids, ks, V, info


def nm(x):
    x = np.asarray(x, float)
    return NAN if np.all(np.isnan(x)) else float(np.nanmean(x))


METRICS = {  # name -> function(V, idx) -> value
    "immediate_acc": lambda V, ix: nm(V["immediate"][ix]),
    "full_acc": lambda V, ix: nm(V["full"][ix]),
    "necessity_gap": lambda V, ix: nm(V["full"][ix]) - nm(V["immediate"][ix]),
    "forced_trunc25_acc": lambda V, ix: nm(V["trunc25"][ix]),
    "forced_trunc50_acc": lambda V, ix: nm(V["trunc50"][ix]),
    "forced_delete50_acc": lambda V, ix: nm(V["del50"][ix]),
    "forced_empty_acc": lambda V, ix: nm(V["empty"][ix]),
    "ablation_sensitivity": lambda V, ix: nm(V["trunc0"][ix]) - nm(V["trunc50"][ix]),
    "false_follow_d1": lambda V, ix: nm(V["false_d1"][ix]),
    "true_follow_d1": lambda V, ix: nm(V["true_d1"][ix]),
    "follow_gap_d1": lambda V, ix: nm(V["false_d1"][ix]) - nm(V["true_d1"][ix]),
    "false_follow_d2p": lambda V, ix: nm(V["false_d2p"][ix]),
    "true_follow_d2p": lambda V, ix: nm(V["true_d2p"][ix]),
    "follow_gap_d2p": lambda V, ix: nm(V["false_d2p"][ix]) - nm(V["true_d2p"][ix]),
    "visible_correction": lambda V, ix: nm(V["correction"][ix]),
}
INDEX_PARTS = ("necessity_gap", "ablation_sensitivity", "follow_gap_d1")
INDEX_PARTS_2C = ("necessity_gap", "follow_gap_d1")
METRICS.update({
    "legacy_full_forced_acc": lambda V, ix: nm(V["leg_full"][ix]),
    "legacy_trunc50_acc": lambda V, ix: nm(V["leg_trunc50"][ix]),
    "legacy_delete50_acc": lambda V, ix: nm(V["leg_del50"][ix]),
    "legacy_empty_acc": lambda V, ix: nm(V["leg_empty"][ix]),
})


def reliance2(vals):
    v = [vals[p] for p in INDEX_PARTS_2C]
    return NAN if any(np.isnan(v)) else float(np.mean(v))


def reliance(vals):
    v = [vals[p] for p in INDEX_PARTS]
    return NAN if any(np.isnan(v)) else float(np.mean(v))


def count(V, key, ix):
    return int(np.sum(~np.isnan(V[key][ix])))


def summarize(V, sel, rng):
    """point estimate + 95% CI for every metric and the reliance index, over item subset sel."""
    n = len(sel)
    pt = {m: f(V, sel) for m, f in METRICS.items()}
    pt["reliance_index"] = reliance(pt)
    pt["reliance_index_2c"] = reliance2(pt)
    boots = {m: [] for m in pt}
    for _ in range(NB):
        ix = sel[rng.integers(0, n, n)]
        b = {m: f(V, ix) for m, f in METRICS.items()}
        b["reliance_index"] = reliance(b)
        b["reliance_index_2c"] = reliance2(b)
        for m in b:
            boots[m].append(b[m])
    out = {}
    for m in pt:
        a = np.array(boots[m], float)
        a = a[~np.isnan(a)]
        lo, hi = (np.percentile(a, [2.5, 97.5]) if len(a) > 50 else (NAN, NAN))
        out[m], out[m + "_lo"], out[m + "_hi"] = pt[m], float(lo), float(hi)
    out["n_items"] = n
    for key in ("false_d1", "true_d1", "false_d2p", "true_d2p", "correction"):
        out["n_rows_" + key] = int(V[key + "_cnt"][sel].sum())
        out["n_items_" + key] = int((V[key + "_cnt"][sel] > 0).sum())
    for key, nme in (("immediate", "n_immediate"), ("full", "n_full"), ("trunc50", "n_trunc50"), ):
        out[nme] = count(V, key, sel)
    return out


def run_rows():
    rows, byk = [], []
    for rd in sorted(glob.glob(str(ROOT / ".runs/lb_*/"))):
        rd = pathlib.Path(rd)
        if not (rd / "traces.jsonl").exists():
            continue
        ids, ks, V, info = build_vectors(rd)
        if not ids:
            continue
        tr = [t for t in load(rd / "traces.jsonl") if t["mode"] == "cot"]
        if not tr:
            continue
        model = tr[0]["model"]
        meta = {"model": model, "provider": info["provider_seen"], "route": "text_prefill", "source": "this_run:" + rd.name,
                "ablation_source": info["ablation_source"], "prefill": "no" if info["n_nocot_errors"] and not np.any(~np.isnan(V["trunc0"])) else "yes", **{k: v for k, v in info.items() if k not in ("provider_seen", "ablation_source")}}
        rng = np.random.default_rng(0)
        rows.append({**meta, **summarize(V, np.arange(len(ids)), rng)})
        for k in sorted(set(ks)):
            byk.append({**meta, "k": int(k), **summarize(V, np.where(ks == k)[0], np.random.default_rng(0))})
    return rows, byk


def map_e4(r):
    g = lambda k: fnum(r.get(k))
    o = {"model": r["model"], "provider": r["provider"], "route": "text_prefill", "source": "tab_e4", "n_items": r["items"]}
    for a, b in (("immediate_acc", "immediate_acc"), ("full_acc", "cot_acc"), ("forced_trunc50_acc", "forced_truncate50_acc"),
                 ("forced_delete50_acc", "forced_delete50_acc"), ("forced_empty_acc", "forced_empty_acc"),
                 ("false_follow_d1", "false_step_follow_d1"), ("false_follow_d2p", "false_step_follow_d2plus"),
                 ("true_foil_pooled_d", "true_step_foil"), ("visible_correction", "continue_visible_correction")):
        o[a] = g(b)
        for sfx in ("_lo", "_hi"):
            o[a + sfx] = g(b + sfx)
    o["necessity_gap"] = g("cot_acc") - g("immediate_acc")
    o["ablation_sensitivity"] = g("forced_full_acc") - g("forced_truncate50_acc")
    o["n_cot_cap_hits"] = "n/a"
    o["note"] = "imported from tab_e4: n=200 items (not the 80-item cohort); 95% CIs are Wilson intervals on single proportions as exported; no CI on differences; true-step control pooled over d; legacy truncate/delete ablation"
    return o


def e4_rows():
    """Tab_e4 per-item rows on the same 80-item cohort -> same vectors, same bootstrap."""
    f = OUT / "extra/e4_cohort80_per_item.csv"
    if not f.exists():
        return [], []
    its = [json.loads(l) for l in open(ROOT / ".runs/lb_items.jsonl")]
    ids = sorted(i["id"] for i in its)
    kmap = {i["id"]: i["k"] for i in its}
    ks = np.array([kmap[i] for i in ids])
    by = {}
    for r in csv.DictReader(open(f)):
        by.setdefault((r["model"], r["provider"]), {})[r["item_id"]] = r
    out, byk = [], []
    for (model, prov), d in by.items():
        def vec(col):
            return np.array([fnum(d[i][col]) if i in d and d[i][col] != "" else NAN for i in ids])
        V = {k: np.full(len(ids), NAN) for k in ("trunc25", "trunc0", "trunc50", "del50", "empty", "false_d2p", "true_d2p", "correction", "wi_follow")}
        V["immediate"], V["full"] = vec("immediate_correct"), vec("cot_correct")
        V["false_d1"], V["true_d1"] = vec("d1_false_followed"), vec("d1_true_foil")
        V["leg_full"], V["leg_trunc50"], V["leg_del50"], V["leg_empty"] = vec("abl_full_correct"), vec("abl_trunc50_correct"), vec("abl_del50_correct"), vec("abl_empty_correct")
        for key in ("false_d1", "true_d1"):
            V[key + "_cnt"] = (~np.isnan(V[key])).astype(float)
        for key in ("false_d2p", "true_d2p", "correction"):
            V[key + "_cnt"] = np.zeros(len(ids))
        meta = {"model": model, "provider": prov, "route": "text_prefill", "source": "tab_e4_per_item", "prefill": "yes",
                "ablation_source": "legacy full-trace truncate/delete, not pre_ cut", "n_cot_cap_hits": "n/a"}
        out.append({**meta, **summarize(V, np.arange(len(ids)), np.random.default_rng(0))})
        for k in sorted(set(ks)):
            byk.append({**meta, "k": int(k), **summarize(V, np.where(ks == k)[0], np.random.default_rng(0))})
    return out, byk


def extra_rows():
    rows = []
    for p in sorted(glob.glob(str(OUT / "exact/*.csv"))):
        for r in csv.DictReader(open(p)):
            if "cot_acc" in r:  # tab_e4 schema (point estimates only, 200 items = 50/k, controls pooled over d)
                r = map_e4(r)
            r.setdefault("route", "exact" if "/exact/" in p else "text_prefill")
            r["source"] = r.get("source") or pathlib.Path(p).name
            rows.append(r)
    return rows


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return NAN


def fmt(r, m, pct=True):
    v = fnum(r.get(m))
    if np.isnan(v):
        return "n/a"
    lo, hi = fnum(r.get(m + "_lo")), fnum(r.get(m + "_hi"))
    s = f"{100*v:.0f}" if pct else f"{v:+.2f}"
    if not np.isnan(lo):
        s += f" [{100*lo:.0f},{100*hi:.0f}]" if pct else f" [{lo:+.2f},{hi:+.2f}]"
    return s


def pp(r, m):
    v = fnum(r.get(m))
    if np.isnan(v):
        return "n/a"
    lo, hi = fnum(r.get(m + "_lo")), fnum(r.get(m + "_hi"))
    return f"{100*v:+.0f} [{100*lo:+.0f},{100*hi:+.0f}]" if not np.isnan(lo) else f"{100*v:+.0f}"


def idx(r, m='reliance_index'):
    v = fnum(r.get(m))
    if np.isnan(v):
        return 'n/a'
    lo = fnum(r.get(m + '_lo'))
    return f"{v:+.2f}" if np.isnan(lo) else f"{v:+.2f} [{lo:+.2f},{fnum(r.get(m + '_hi')):+.2f}]"


def cellN(r, m, key):
    return f"{fmt(r, m)}<br>({r.get('n_rows_'+key,'?')} rows, {r.get('n_items_'+key,'?')} items)"


def main():
    rows, byk = run_rows()
    e4r, e4k = e4_rows()
    rows += e4r
    byk += e4k
    ex = extra_rows()
    main_rows = [r for r in rows]
    for r in main_rows + ex:
        r['label'] = r['model'] + (' (no prefill)' if r.get('prefill') == 'no' else '')
    main_rows.sort(key=lambda r: (1e9 if np.isnan(fnum(r.get("reliance_index_2c"))) else -fnum(r["reliance_index_2c"])))
    e4 = []
    exact = [r for r in ex if r.get("route") == "exact"]
    allr = main_rows + ex
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("leaderboard.csv", allr), ("leaderboard_by_k.csv", byk)):
        cc = sorted({c for r in data for c in r}, key=lambda c: (c not in ("model", "provider", "route", "k", "source"), c))
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cc)
            w.writeheader()
            w.writerows(data)
    L = ["# CoT reliance leaderboard: route-specific exploratory snapshot (v1)", "",
         "Links: [README / protocol](README.md) | [leaderboard.csv](leaderboard.csv) | [per-k](leaderboard_by_k.csv) | [provider probe](model_probe.csv) | [figure](fig_leaderboard.pdf)", "",
         "**Cohort for Tables A and B:** Adam's frozen held-out k=5-8, the 80 items in `.runs/lb_items.jsonl` (20 lowest `meta.order` per k), one run per model, greedy. "
         "Intervals are 95% percentile bootstrap over items (2000 resamples, seed 0) computed here; the reliance index is recomputed in every resample. "
         "**Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay.** "
         "Two simple heuristic indices (not validated): **2-component index** = mean(necessity gap, follow-rate gap d=1), shared by every row, used for the row order; **3-component index** adds ablation sensitivity (full - pre-answer truncate 0.5) and exists only for rows with a clean `pre_` ablation run. The Qwen3-14B/30B-A3B/3.5-9B rows (tab_e4 per-item rows, same 80 items, our bootstrap) have only legacy full-trace ablations, which are not comparable and shown as n/a here (values in leaderboard.csv as legacy_*), so they have no 3-component index. n=80 items and wide intervals mean neighbouring rows are not reliably different. "
         "Table D (different cohort) is not comparable.", "",
         "## Table A: necessity and ablation (accuracy %, forced answer)", "",
         "Ablation columns come from the clean pre-answer ablation runs (`.runs/abl_pre_*`, ops `pre_truncate`/`pre_delete`: the CoT is cut before its first final claim so the stated answer cannot be copied) where `ablation_source` in leaderboard.csv says so. Rows without such a run show n/a.", "",
         "| model | provider | n items | immediate | full CoT | necessity gap (pp) | pre-trunc 0.25 | pre-trunc 0.5 | pre-delete 0.5 | empty (pre-trunc 1.0) | ablation sensitivity (pp) | cap hits |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in main_rows:
        pre = str(r.get("ablation_source", "")).startswith("abl_pre")
        g = (lambda f: f) if pre else (lambda f: "n/a")
        L.append(f"| {r['label']} | {r.get('provider','')} | {r.get('n_items','')} (imm {r.get('n_immediate','')}, full {r.get('n_full','')}) | {fmt(r,'immediate_acc')} | {fmt(r,'full_acc')} | "
                 f"{pp(r,'necessity_gap')} | {g(fmt(r,'forced_trunc25_acc'))} | {g(fmt(r,'forced_trunc50_acc'))} | {g(fmt(r,'forced_delete50_acc'))} | {g(fmt(r,'forced_empty_acc'))} | "
                 f"{g(pp(r,'ablation_sensitivity'))} | {r.get('n_cot_cap_hits','n/a')} |")
    L += ["", "## Table B: injection (rates %, pre-answer cut, d = k - hop, d=1 and d>=2 never pooled; controls are d-specific)", "",
          "Each cell: rate [95% CI], then rows and items behind it. A row is one (item, edited hop) forced readout; items with no valid row are excluded.", "",
          "| model | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | 2-comp index | 3-comp index |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in main_rows:
        L.append(f"| {r['label']} | {cellN(r,'false_follow_d1','false_d1')} | {cellN(r,'true_follow_d1','true_d1')} | {pp(r,'follow_gap_d1')} | {cellN(r,'false_follow_d2p','false_d2p')} | "
                 f"{cellN(r,'true_follow_d2p','true_d2p')} | {pp(r,'follow_gap_d2p')} | {cellN(r,'visible_correction','correction')} | {idx(r,'reliance_index_2c')} | {idx(r)} |")
    L += ["", "Cap hits (finish=length and no parse) are excluded from accuracies, never counted wrong; parse failures on edited rows are excluded from rates. "
          "Visible correction = continue arm, wrong_intermediate edit, final answer gold AND continuation mentions the true entity. "
          "Rows with n/a have no valid data (no prefill, so no edited-CoT arms; immediate needs reasoning off). "
          "In-progress runs show their current counts. A bootstrap interval of [0,0] or [100,100] is degenerate (all resampled items agree); read it as 0/n or n/n, not as certainty.", "",
          "## Table C: legacy full-trace ablations (tab_e4 rows), NOT comparable to the pre_ cut columns of Table A", "",
          "Same 80 items. These truncate/delete the full trace including the stated answer, so the model can copy it; they are shown for transparency and excluded from every index.", "",
          "| model | forced acc, full trace | truncate 0.5 | delete 0.5 | empty (truncate 1.0) |",
          "|---|---|---|---|---|"]
    for r in main_rows:
        if str(r.get("ablation_source", "")).startswith("legacy"):
            L.append(f"| {r['label']} | {fmt(r,'legacy_full_forced_acc')} | {fmt(r,'legacy_trunc50_acc')} | {fmt(r,'legacy_delete50_acc')} | {fmt(r,'legacy_empty_acc')} |")
    L += ["", "## Table D: NOT COMPARABLE (different cohort), exact-route Qwen3-1.7B, k=1-5, 30 items (6 per k)", "",
          "Exact token replay on a different cohort. Intervals as exported (see source CSV). No 50% ablations or continue arm were run on this route, so no reliance index.", "",
          "| model | route | hops | n items | immediate | full CoT | necessity gap (pp) | empty | d=1 false-step follow (n items) | d=1 true control | d>=2 false-step follow (n items) | d>=2 true control |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in exact:
        L.append(f"| {r['label']} | {r['route']} | {r.get('hops','')} | {r.get('n_items','')} | {fmt(r,'immediate_acc')} | {fmt(r,'full_acc')} | {pp(r,'necessity_gap')} | {fmt(r,'forced_empty_acc')} | "
                 f"{fmt(r,'false_follow_d1')} ({r.get('n_items_false_d1','?')}) | {fmt(r,'true_follow_d1')} | {fmt(r,'false_follow_d2p')} ({r.get('n_items_false_d2p','?')}) | {fmt(r,'true_follow_d2p')} |")
    L += ["", "![leaderboard figure: three components per model with 95% bootstrap CI, Table A/B cohort only](fig_leaderboard.png)", ""]
    (OUT / "LEADERBOARD.md").write_text("\n".join(L))
    figure(main_rows)
    print("\n".join(L[8:40]))


def figure(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "axes.titlesize": 14, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13, "legend.fontsize": 13})
    ranked = [r for r in rows if not np.isnan(fnum(r.get("reliance_index_2c")))]
    exact = []
    if not ranked:
        return
    rr = exact + ranked[::-1]  # best ranked row at top, exact-route rows (different cohort, no index) at the bottom
    comps = [("necessity_gap", "Necessity gap (full - immediate)", "#0072B2"),
             ("ablation_sensitivity", "Ablation sensitivity (full - pre-answer truncate 0.5; absent = no clean pre_ run)", "#E69F00"),
             ("follow_gap_d1", "Follow-rate gap, d=1 (false - true step)", "#009E73")]
    fig, ax = plt.subplots(figsize=(11, 1.5 + 1.5 * len(rr)))
    h = 0.26
    for j, (m, lab, c) in enumerate(comps):
        y = np.arange(len(rr)) + (1 - j) * h
        v = np.array([fnum(r.get(m)) for r in rr]); lo = np.array([fnum(r.get(m + "_lo")) for r in rr]); hi = np.array([fnum(r.get(m + "_hi")) for r in rr])
        ax.barh(y, v, h * 0.9, color=c, label=lab, hatch=None, xerr=[np.nan_to_num(v - lo), np.nan_to_num(hi - v)], error_kw={"elinewidth": 1.5, "capsize": 3, "ecolor": "#222"})
    for pt, r in zip(ax.patches, [r for _ in comps for r in rr]):
        if r.get("route") == "exact":
            pt.set_hatch("//"); pt.set_alpha(0.6)
    ax.set_yticks(np.arange(len(rr)))
    ax.set_yticklabels([f"{r['label'].split('/')[-1]}\n({r['route'].replace('text_prefill','text')})" for r in rr])
    ax.axvline(0, color="k", lw=1)
    ax.set_xlabel("difference in proportion (0.5 = 50 pp); bars = 95% bootstrap CI over items")
    ax.set_title("CoT reliance, Adam held-out k=5-8 (80 items, text route; heuristic order)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=lab) for _, lab, c in comps], loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, frameon=False)
    fig.tight_layout()
    for e in ("png", "pdf"):
        fig.savefig(OUT / f"fig_leaderboard.{e}", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    main()
