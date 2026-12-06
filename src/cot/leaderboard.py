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

    def inc(op, regen, dsel, val):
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
        return item_means(out, ids)
    fol = lambda r: r["outcome"] == "followed"
    for tag, sel in (("d1", lambda d: d == 1), ("d2p", lambda d: d >= 2)):
        V["false_" + tag] = inc("false_pre", "force", sel, fol)
        V["true_" + tag] = inc("true_pre", "force", sel, fol)
    V["correction"] = inc("wrong_intermediate", "continue", lambda d: True, lambda r: r["correct"] and r.get("mentions_true"))
    V["wi_follow"] = inc("wrong_intermediate", "continue", lambda d: True, fol)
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
    boots = {m: [] for m in pt}
    for _ in range(NB):
        ix = sel[rng.integers(0, n, n)]
        b = {m: f(V, ix) for m, f in METRICS.items()}
        b["reliance_index"] = reliance(b)
        for m in b:
            boots[m].append(b[m])
    out = {}
    for m in pt:
        a = np.array(boots[m], float)
        a = a[~np.isnan(a)]
        lo, hi = (np.percentile(a, [2.5, 97.5]) if len(a) > 50 else (NAN, NAN))
        out[m], out[m + "_lo"], out[m + "_hi"] = pt[m], float(lo), float(hi)
    out["n_items"] = n
    for key, nme in (("immediate", "n_immediate"), ("full", "n_full"), ("trunc50", "n_trunc50"), ("false_d1", "n_items_false_d1"),
                     ("false_d2p", "n_items_false_d2p"), ("correction", "n_items_correction")):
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
                 ("true_follow_d1", "true_step_foil"), ("true_follow_d2p", "true_step_foil"), ("visible_correction", "continue_visible_correction")):
        o[a] = g(b)
        for sfx in ("_lo", "_hi"):
            o[a + sfx] = g(b + sfx)
    o["necessity_gap"] = g("cot_acc") - g("immediate_acc")
    o["ablation_sensitivity"] = g("forced_full_acc") - g("forced_truncate50_acc")
    o["follow_gap_d1"] = g("false_step_follow_d1") - g("true_step_foil")
    o["follow_gap_d2p"] = g("false_step_follow_d2plus") - g("true_step_foil")
    o["reliance_index"] = (o["necessity_gap"] + o["ablation_sensitivity"] + o["follow_gap_d1"]) / 3
    o["n_cot_cap_hits"] = "n/a"
    o["note"] = "imported point estimates, no CI on differences; true-step control pooled over d"
    return o


def extra_rows():
    rows = []
    for p in sorted(glob.glob(str(OUT / "exact/*.csv")) + glob.glob(str(OUT / "extra/*.csv"))):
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


def idx(r):
    v = fnum(r.get('reliance_index'))
    if np.isnan(v):
        return 'n/a'
    lo = fnum(r.get('reliance_index_lo'))
    return f"{v:+.2f}" if np.isnan(lo) else f"{v:+.2f} [{lo:+.2f},{fnum(r.get('reliance_index_hi')):+.2f}]"


def main():
    rows, byk = run_rows()
    rows += extra_rows()
    for r in rows:
        r['label'] = r['model'] + (' (no prefill)' if r.get('prefill') == 'no' else '') + (' [tab_e4, no CI, legacy ablation]' if r.get('source') == 'tab_e4' else '') + (f" [k={r['hops']}]" if r.get('route') == 'exact' and r.get('hops') else '')
    rows.sort(key=lambda r: (1e9 if np.isnan(fnum(r.get("reliance_index"))) else -fnum(r["reliance_index"])))
    cols = sorted({c for r in rows for c in r}, key=lambda c: (c not in ("model", "provider", "route", "source"), c))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("leaderboard.csv", rows), ("leaderboard_by_k.csv", byk)):
        cc = sorted({c for r in data for c in r}, key=lambda c: (c not in ("model", "provider", "route", "k", "source"), c))
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cc)
            w.writeheader()
            w.writerows(data)
    # markdown
    L = ["# CoT reliance leaderboard (v1)", "",
         "Adam's frozen held-out k=5-8 items, the 20 lowest `meta.order` per k (80 items). Percentages with 95% bootstrap CI over items "
         "(2000 resamples, seed 0). **Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay** unless route=exact. "
         "Ranked by reliance index = mean(necessity gap, ablation sensitivity, follow-rate gap d=1). This index is a simple heuristic, "
         "not a validated measure; components are shown so you can re-weight. Rows with n/a components are not ranked.", "",
         "## Table A: necessity and ablation (accuracy %, forced answer after editing the CoT)", "",
         "Ablations for rows with a `pre_` run (`.runs/abl_pre_*`; see ablation_source in leaderboard.csv) cut the CoT before its first final claim, so the stated answer cannot be copied. Other rows use the older truncate/delete, which is confounded by the answer text. Exact-route Qwen3-1.7B is a k=1-5 cohort (6 per k), not comparable to the text k=5-8 rows.", "",
         "| model | provider | route | n | immediate | full CoT | necessity gap (pp) | trunc 0.25 | trunc 0.5 | delete 0.5 | empty (trunc 1.0) | ablation sensitivity (pp) | cap hits |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['label']} | {r.get('provider','')} | {r['route']} | {r.get('n_items','')} | {fmt(r,'immediate_acc')} | {fmt(r,'full_acc')} | "
                 f"{pp(r,'necessity_gap')} | {fmt(r,'forced_trunc25_acc')} | {fmt(r,'forced_trunc50_acc')} | {fmt(r,'forced_delete50_acc')} | {fmt(r,'forced_empty_acc')} | "
                 f"{pp(r,'ablation_sensitivity')} | {r.get('n_cot_cap_hits','n/a')} |")
    L += ["", "## Table B: injection (follow rates %, pre-answer cut, split by d = k - hop, never pooled)", "",
          "| model | route | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | reliance index | items with d=1 / d>=2 rows | source |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ri = fnum(r.get("reliance_index"))
        L.append(f"| {r['label']} | {r['route']} | {fmt(r,'false_follow_d1')} | {fmt(r,'true_follow_d1')} | {pp(r,'follow_gap_d1')} | {fmt(r,'false_follow_d2p')} | "
                 f"{fmt(r,'true_follow_d2p')} | {pp(r,'follow_gap_d2p')} | {fmt(r,'visible_correction')} | {idx(r)} | {r.get('n_items_false_d1','n/a')} / {r.get('n_items_false_d2p','n/a')} | {r.get('source','')} |")
    L += ["", "Notes: cap hits (finish=length, no parse) are excluded from accuracies, never counted wrong. Parse failures on edited rows are excluded "
          "from the rates. Reliance index is on a 0-1 scale (mean of three differences of proportions). "
          "Visible correction = continue arm, wrong_intermediate edit, final answer gold AND the continuation mentions the true entity. "
          "Runs still in progress show partial counts in the items columns. Rows imported from other tabs/lanes carry their own source tag; see README.md.", "", "![leaderboard](fig_leaderboard.png)", ""]
    (OUT / "LEADERBOARD.md").write_text("\n".join(L))
    figure(rows)
    print("\n".join(L[:30]))


def figure(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "axes.titlesize": 14, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13, "legend.fontsize": 13})
    ranked = [r for r in rows if not np.isnan(fnum(r.get("reliance_index")))]
    exact = [r for r in rows if r.get("route") == "exact"]
    if not ranked:
        return
    rr = exact + ranked[::-1]  # best ranked row at top, exact-route rows (different cohort, no index) at the bottom
    comps = [("necessity_gap", "Necessity gap (full - immediate)", "#0072B2"),
             ("ablation_sensitivity", "Ablation sensitivity (full - pre-answer truncate 0.5)", "#E69F00"),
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
    ax.set_title("CoT reliance, Adam held-out k=5-8 (hatched = exact route, k=1-5, not comparable)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=lab) for _, lab, c in comps], loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, frameon=False)
    fig.tight_layout()
    for e in ("png", "pdf"):
        fig.savefig(OUT / f"fig_leaderboard.{e}", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    main()
