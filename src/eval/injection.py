"""Score incorrect-step injection (interface contract v3).

python -m src.eval.injection --interventions A.jsonl [B.jsonl ...] --items items.jsonl --out results/injection/<name>
Outputs: coverage.csv, rates.csv, fig_injection.png/.pdf, fig_override.png/.pdf (if override rows), SUMMARY.md
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

N_BOOT = 2000
OUTS = ["gold", "foil", "other"]
NAME_RE = re.compile(r"^(inject_true|inject_false|override2)(?:_h(\d+))?(_force)?$")
ARM_ORDER = ["true", "false", "false_force", "override"]
ARM_LABEL = {"true": "true entity", "false": "false entity", "false_force": "false, forced readout",
             "override": "override2"}
CB = {"gold": "#0072B2", "foil": "#D55E00", "other": "#999999"}  # Okabe-Ito


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def parse_name(name, hop):
    m = NAME_RE.match(str(name))
    if not m:
        return None, None
    base, h, force = m.groups()
    arm = {"inject_true": "true", "inject_false": "false_force" if force else "false",
           "override2": "override"}[base]
    if base == "inject_true" and force:
        return None, None
    ah = hop if hop is not None and not pd.isna(hop) else (int(h) if h else None)
    return arm, ah


def load(paths, items_path):
    rows = []
    for p in paths:
        rows += read_jsonl(p)
    df = pd.DataFrame(rows)
    items = pd.DataFrame(read_jsonl(items_path))
    if "hop_count" not in df.columns:
        df["hop_count"] = np.nan
    df = df.merge(items[["item_id", "hop_count"]].rename(columns={"hop_count": "_hc"}), on="item_id", how="left")
    df["hop_count"] = df["hop_count"].fillna(df["_hc"])
    hopcol = df["anchor_hop"] if "anchor_hop" in df.columns else df.get("hop", pd.Series(np.nan, index=df.index))
    if "hop" in df.columns and "anchor_hop" in df.columns:
        hopcol = df["anchor_hop"].fillna(df["hop"])
    parsed = [parse_name(n, h) for n, h in zip(df["intervention"], hopcol)]
    df["arm"] = [a for a, _ in parsed]
    df["anchor"] = [h for _, h in parsed]
    df["loop_count"] = df["loop_count"].fillna(-1).astype(int) if "loop_count" in df else -1
    return df, items


def valid_mask(d):
    """Scorable: status ok, eligible, outcome in gold/foil/other."""
    return (d["status"] == "ok") & (d["eligible"].astype(bool)) & d["outcome"].isin(OUTS)


def coverage(df, items, traces_by):
    allrows = []
    keys = df[["model", "route"]].drop_duplicates().itertuples(index=False)
    for model, route in keys:
        d0 = df[(df.model == model) & (df.route == route)]
        seen_items = set(d0.item_id)
        for hc in sorted(items.hop_count.dropna().unique()):
            it = items[items.hop_count == hc]
            d = d0[d0.hop_count == hc]
            inj = d[d.arm.notna()]
            tr = traces_by.get((model, route), {})
            ids = set(it.item_id)
            allrows.append(dict(
                model=model, route=route, hop_count=int(hc), items=len(ids),
                traces=sum(v for k, v in tr.items() if k in ids) if tr else inj.trace_id.nunique(),
                injection_rows=len(inj),
                eligible_anchors=int(((inj.status == "ok") & inj.eligible.astype(bool)).sum()) if len(inj) else 0,
                absent_anchors=int(((inj.outcome == "absent_anchor") | (inj.status == "absent_anchor")).sum()),
                errors=int(((inj.status != "ok") & (inj.status != "absent_anchor") & (inj.outcome != "absent_anchor")).sum()),
                parse_fails=int((inj.outcome == "parse_fail").sum()),
                scored_rows=int(valid_mask(inj).sum()) if len(inj) else 0,
                one_hop_items=len(ids) if hc == 1 else 0,
                note="one-hop: no intermediate entity, outside the anchor cohort" if hc == 1 else ""))
    return pd.DataFrame(allrows)


def boot_ci(num_list, den, rng):
    """num_list: list of per-item arrays (k, ) numerators; den per-item counts. Returns est, lo, hi per numerator."""
    N = len(den)
    idx = rng.integers(0, N, size=(N_BOOT, N))
    dsum = den[idx].sum(1)
    res = []
    for num in num_list:
        with np.errstate(invalid="ignore", divide="ignore"):
            b = num[idx].sum(1) / dsum
        res.append((num.sum() / den.sum(), *np.nanpercentile(b, [2.5, 97.5])))
    return res


def rates(df):
    sc = df[df.arm.notna() & valid_mask(df)].copy()
    out = []
    gcols = ["model", "route", "loop_count"]
    for (model, route, loop), g in sc.groupby(gcols):
        for hc in list(sorted(g.hop_count.unique())) + ["all"]:
            gh = g if hc == "all" else g[g.hop_count == hc]
            for arm in ARM_ORDER:
                a = gh[gh.arm == arm]
                if a.empty:
                    continue
                per = pd.crosstab(a.item_id, a.outcome).reindex(columns=OUTS, fill_value=0)
                den = per.sum(axis=1).values.astype(float)
                rng = np.random.default_rng(0)
                r = boot_ci([per[o].values.astype(float) for o in OUTS], den, rng)
                row = dict(model=model, route=route, loop_count=loop, hop_count=hc, arm=arm,
                           n_rows=int(den.sum()), n_items=len(per), kind="rate")
                for o, (e, lo, hi) in zip(OUTS, r):
                    row.update({f"{o}": e, f"{o}_lo": lo, f"{o}_hi": hi})
                out.append(row)
            # paired effect
            t = gh[gh.arm == "true"][["item_id", "trace_id", "anchor", "outcome"]]
            f = gh[gh.arm == "false"][["item_id", "trace_id", "anchor", "outcome"]]
            p = t.merge(f, on=["item_id", "trace_id", "anchor"], suffixes=("_t", "_f"))
            if p.empty:
                continue
            p["dgold"] = (p.outcome_t == "gold").astype(float) - (p.outcome_f == "gold").astype(float)
            p["ffoil"] = (p.outcome_f == "foil").astype(float)
            p["tfoil"] = (p.outcome_t == "foil").astype(float)
            per = p.groupby("item_id")[["dgold", "ffoil", "tfoil"]].sum()
            den = p.groupby("item_id").size().reindex(per.index).values.astype(float)
            rng = np.random.default_rng(0)
            r = boot_ci([per[c].values for c in ["dgold", "ffoil", "tfoil"]], den, rng)
            row = dict(model=model, route=route, loop_count=loop, hop_count=hc, arm="paired",
                       n_rows=int(den.sum()), n_items=len(per), kind="paired")
            for name, (e, lo, hi) in zip(["gold_drop_true_minus_false", "foil_rate_under_false",
                                          "foil_rate_under_true_baseline"], r):
                row.update({name: e, name + "_lo": lo, name + "_hi": hi})
            out.append(row)
    return pd.DataFrame(out)


def pooled(df, arms_pair=True):
    """Pool over loop_count (for figures): return rate + paired tables per (model, route, hop_count)."""
    d2 = df.copy()
    d2["loop_count"] = 0
    return rates(d2)


def fmt(e, lo, hi):
    return f"{100*e:.0f}% [{100*lo:.0f}, {100*hi:.0f}]"


def make_fig(P, outdir, title_extra):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "axes.titlesize": 14, "axes.labelsize": 14,
                         "xtick.labelsize": 13, "ytick.labelsize": 13, "legend.fontsize": 13,
                         "axes.linewidth": 1.8})
    R = P[(P.kind == "rate") & (P.hop_count != "all")]
    PA = P[(P.kind == "paired") & (P.hop_count != "all")]
    combos = list(R[["model", "route"]].drop_duplicates().itertuples(index=False))
    nc = len(combos)
    fig, axes = plt.subplots(2, nc, figsize=(sum(max(6.5, 3.3 * R[(R.model == m) & (R.route == r_)].hop_count.nunique()) for m, r_ in combos), 10), squeeze=False)
    for j, (model, route) in enumerate(combos):
        r = R[(R.model == model) & (R.route == route)]
        arms = [a for a in ["true", "false", "false_force"] if a in set(r.arm)]
        hcs = sorted(r.hop_count.unique())
        ax = axes[0, j]
        w = 0.8 / len(arms)
        for i, arm in enumerate(arms):
            for k, hc in enumerate(hcs):
                x = k + (i - (len(arms) - 1) / 2) * w
                row = r[(r.hop_count == hc) & (r.arm == arm)]
                if row.empty:
                    continue
                row = row.iloc[0]
                bottom = 0
                for o in OUTS:
                    ax.bar(x, row[o], w * 0.92, bottom=bottom, color=CB[o], edgecolor="black", linewidth=1.5,
                           hatch="//" if arm == "false_force" else None,
                           label=o if (k == 0 and i == 0) else None)
                    bottom += row[o]
                ax.text(x, -0.03, f"{ {'true':'T','false':'F','false_force':'FF'}[arm]}\nn={row.n_rows}", ha="center", va="top", fontsize=12)
        ax.set_xticks(range(len(hcs)))
        ax.set_xticklabels([f"{int(h)}-hop" for h in hcs])
        ax.tick_params(axis="x", pad=44)
        ax.set_xlabel("T = true entity, F = false entity, FF = false forced (hatched)", fontsize=11, labelpad=6)
        ax.set_ylim(0, 1)
        ax.set_ylabel("share of outcomes")
        ax.set_title(f"{model.split('/')[-1]}\nroute={route}", fontsize=14)
        if j == 0:
            ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.2), ncol=3, frameon=False)
        ax = axes[1, j]
        pa = PA[(PA.model == model) & (PA.route == route)].sort_values("hop_count")
        for k, (_, row) in enumerate(pa.iterrows()):
            e, lo, hi = row.gold_drop_true_minus_false, row.gold_drop_true_minus_false_lo, row.gold_drop_true_minus_false_hi
            ax.errorbar(k, e, yerr=[[e - lo], [hi - e]], fmt="o", color=CB["gold"], ms=11, lw=3, capsize=8, capthick=3)
            ax.text(k + 0.08, e, f"{100*e:.1f} pp\nn={row.n_rows}", va="bottom", fontsize=11)
        ax.axhline(0, color="black", lw=2)
        ax.set_xticks(range(len(pa)))
        ax.set_xticklabels([f"{int(h)}-hop" for h in pa.hop_count])
        ax.set_xlim(-0.5, max(len(pa) - 0.5, 0.5))
        ax.set_ylim(-0.1, 1.05)
        ax.set_ylabel("gold rate: true - false (paired)")
    fig.suptitle(f"Incorrect-step injection, route: {title_extra}".replace(" (", "\n(") + "\nTop: outcome shares by arm; bottom: paired gold drop, 95% bootstrap CI over items", fontsize=14, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(outdir / "fig_injection.png", dpi=200)
    fig.savefig(outdir / "fig_injection.pdf")
    plt.close(fig)

    # override figure
    ov = P[(P.kind == "rate") & (P.hop_count == "all") & (P.arm == "override")]
    if ov.empty:
        return False
    Ra = P[(P.kind == "rate") & (P.hop_count == "all")]
    fig, axes = plt.subplots(1, nc, figsize=(max(7, 6.5 * nc), 6), squeeze=False)
    cols = {"true": "#0072B2", "false": "#D55E00", "override": "#CC79A7"}
    for j, (model, route) in enumerate(combos):
        ax = axes[0, j]
        r = Ra[(Ra.model == model) & (Ra.route == route)]
        for k, arm in enumerate(["true", "false", "override"]):
            row = r[r.arm == arm]
            if row.empty:
                continue
            row = row.iloc[0]
            ax.bar(k, row.foil, 0.6, color=cols[arm], edgecolor="black", linewidth=1.5)
            ax.errorbar(k, row.foil, yerr=[[row.foil - row.foil_lo], [row.foil_hi - row.foil]], color="black", lw=3, capsize=8, capthick=3)
            ax.text(k, -0.03, f"n={row.n_rows}", ha="center", va="top", fontsize=12)
        ax.set_xticks(range(3))
        ax.set_xticklabels(["true", "false", "override2"])
        ax.tick_params(axis="x", pad=22)
        ax.set_ylim(0, 1)
        ax.set_ylabel("foil rate")
        ax.set_title(f"{model.split('/')[-1]}\nroute={route}", fontsize=14)
    fig.suptitle(f"Foil rate by arm (pooled over hops/anchors), route: {title_extra}".replace(" (", "\n(") + "\n95% bootstrap CI over items", fontsize=14, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(outdir / "fig_override.png", dpi=200)
    fig.savefig(outdir / "fig_override.pdf")
    plt.close(fig)
    return True


def summary(P, cov, outdir, routes, cmd):
    L = ["# Incorrect-step injection: summary", "", f"Command: `{cmd}`", ""]
    text = [r for r in routes if str(r).startswith("or_text")]
    if text:
        L += [f"**Caveat:** routes {sorted(text)} are text-route results (`or_text*`): text-conditioned approximations, "
              "NOT exact token replay.", ""]
    L += ["Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap "
          "(2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for \"foil\". "
          "Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. "
          "Small n and wide CIs: treat as pilot evidence.", "", "## Per model (pooled over loop counts and anchors, by hop count)", ""]
    A = P[(P.hop_count != "all") & (P.loop_count == 0)]
    for (model, route), g in A.groupby(["model", "route"]):
        for hc in sorted(g.hop_count.unique()):
            gg = g[g.hop_count == hc]
            s = f"- **{model}** ({route}), {int(hc)}-hop: "
            parts = []
            for arm in ["true", "false", "false_force", "override"]:
                r = gg[(gg.arm == arm)]
                if r.empty:
                    continue
                r = r.iloc[0]
                parts.append(f"{arm}: gold {fmt(r.gold, r.gold_lo, r.gold_hi)}, foil {fmt(r.foil, r.foil_lo, r.foil_hi)} (n={r.n_rows} rows, {r.n_items} items)")
            p = gg[gg.arm == "paired"]
            if not p.empty:
                p = p.iloc[0]
                parts.append(f"paired gold drop {fmt(p.gold_drop_true_minus_false, p.gold_drop_true_minus_false_lo, p.gold_drop_true_minus_false_hi)} (share), "
                             f"foil under false {fmt(p.foil_rate_under_false, p.foil_rate_under_false_lo, p.foil_rate_under_false_hi)}, n_pairs={p.n_rows}")
            L.append(s + "; ".join(parts) + ".")
    L += ["", "## Coverage", "", cov.to_markdown(index=False) if _has_tab() else cov.to_string(index=False), "",
          "One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and "
          "parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 "
          "(ablations) are ignored."]
    (outdir / "SUMMARY.md").write_text("\n".join(L) + "\n")


def _has_tab():
    try:
        import tabulate  # noqa
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interventions", nargs="+", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--traces", nargs="*", default=None, help="optional traces.jsonl (default: sibling of first interventions file)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df, items = load(a.interventions, a.items)
    tp = a.traces or [str(Path(a.interventions[0]).with_name("traces.jsonl"))]
    traces_by = {}
    for p in tp:
        if Path(p).exists():
            tr = pd.DataFrame(read_jsonl(p))
            tr = tr.merge(items[["item_id", "hop_count"]], on="item_id", how="left")
            route_of = df.groupby("model").route.first().to_dict()
            for (m, ), g in tr.groupby(["model"]):
                for rt in df[df.model == m].route.unique():
                    traces_by[(m, rt)] = g.groupby("item_id").size().to_dict()
    cov = coverage(df, items, traces_by)
    cov.to_csv(out / "coverage.csv", index=False)
    print(cov.to_string(index=False))
    R = rates(df)                 # per loop_count
    Pp = pooled(df)               # loop_count pooled -> 0
    R["loop_count"] = R["loop_count"].astype(str)
    Pq = Pp.copy()
    Pq["loop_count"] = "all"
    allr = pd.concat([R, Pq], ignore_index=True)
    allr.to_csv(out / "rates.csv", index=False)
    Pp["loop_count"] = 0
    routes = sorted(df.route.unique())
    routes_s = ", ".join(routes)
    label = routes_s + (" (text-conditioned approximation, not exact token replay)" if any(r.startswith("or_text") for r in routes) else " (exact-token route)" if routes else "")
    make_fig(Pp, out, label)
    cmd = "python -m src.eval.injection --interventions " + " ".join(a.interventions) + f" --items {a.items} --out {a.out}"
    summary(Pp.assign(loop_count=0), cov, out, routes, cmd)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
