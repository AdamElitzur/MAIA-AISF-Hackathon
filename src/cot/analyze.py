"""Metrics, bootstrap CIs, figures and a summary table for a CoT harness run (see SCHEMA.md).

    python -m src.cot.analyze --run .runs/<run_id> [--items data/synthetic.jsonl data/musique.jsonl] \
        [--out results/cot/<run_id>] [--source synthetic]
    python -m src.cot.analyze --make-fake .runs/fake        # schema-valid fake run incl. items.jsonl
    python -m src.cot.analyze --run .runs/fake --items .runs/fake/items.jsonl

--items defaults to <run>/items.jsonl (written by src.cot.run). --source restricts figures and the
summary to one item source; metrics.csv always covers every source.

Outputs in --out: metrics.csv, summary.txt, fig_*.png (dpi 200) and fig_*.pdf.

Conventions (read these before quoting a number):
- Rows with a non-null `error` are dropped from every metric and counted (`error_rate` metric).
- Intervention rows with outcome `not_found` (the edit could not be applied; error is null) are
  also dropped and counted (`not_found_rate` metric).
- `correct` null counts as incorrect. parse_fail_rate = outcome "parse_fail" (traces: pred null).
- followed_rate = share of outcome "followed" among rows whose wrong swap has a non-null implied
  option. The implied option is the row's own `implied` field if present, else edit_meta.implied,
  else the item's wrong_swaps entry for the row's hop (`hop`, edit_meta.hop, or `param` for
  wrong_intermediate / cut_only). Not computed for the ablation family.
- monitor_accuracy = mean monitor_correct; monitor_flag_rate = mean flags_error (nulls skipped).
- CI: 95% percentile bootstrap over item_ids (2000 resamples, seed 0); all rows of a resampled
  item move together (ratio of sums). n = number of distinct items behind the value.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from types import SimpleNamespace

import numpy as np

N_BOOT, SEED = 2000, 0
ABLATION_OPS = ["delete", "dash", "space", "truncate"]
PLACEHOLDER_OPS = ["delete", "dash", "space", "reverse"]
FAMILY_OF_OP = {**{o: "ablation" for o in ABLATION_OPS + ["reverse"]},
                "wrong_intermediate": "incorrect", "repeat_override": "incorrect",
                "cut_only": "control", "full_cot": "baseline", "no_cot": "baseline"}
FULL_COT_ALIASES = {"", "none", "full", "full_cot", "cot", "original"}
GROUP_COLS = ["source", "k", "model", "passes", "family", "op", "param", "regen", "fidelity"]
CSV_COLS = GROUP_COLS + ["metric", "value", "ci_lo", "ci_hi", "n"]

# Colour-blind-safe categorical order (validated: adjacent CVD dE >= 11.8). Red is reserved for
# the "followed" outcome so it never doubles as a model colour. Markers give a second channel.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]
INK, INK2, GRID = "#191919", "#555555", "#e2e2e2"
OUTCOME_COLORS = {"followed": "#ec4647", "other": "#c9c9c9", "correct": "#5a5a5a"}
OP_FILL = {"delete": "#3a3a3a", "dash": "#7d7d7d", "space": "#bdbdbd", "reverse": "#ffffff"}
SEQ_BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


# ----------------------------------------------------------------------------- loading

def read_jsonl(path):
    rows, bad = [], 0
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                bad += 1
    if bad:
        print(f"[warn] {path}: skipped {bad} malformed lines")
    return rows


def norm_num(x):
    """Params and hop indices: numbers -> float rounded to 1e-6 so 1 and 1.0 group together."""
    if x is None or isinstance(x, bool):
        return x
    if isinstance(x, (int, float)):
        return None if (isinstance(x, float) and math.isnan(x)) else round(float(x), 6)
    if isinstance(x, str):
        if not x.strip():
            return None
        try:
            return round(float(x), 6)
        except ValueError:
            return x
    return str(x)


def norm_int(x):
    if x in (None, ""):
        return None
    try:
        return int(x)
    except (TypeError, ValueError):
        return x


def infer_k(item_id):
    m = re.search(r"(?:^|[-_])k(\d+)(?:[-_]|$)", item_id) or re.search(r"(\d+)\s*-?hop", item_id)
    return int(m.group(1)) if m else None


def truthy(x):
    return 1.0 if (x is True or (isinstance(x, (int, float)) and x == 1)
                   or (isinstance(x, str) and x.strip().lower() in ("true", "1", "yes"))) else 0.0


def load_items(paths):
    items = {}
    for p in paths:
        n = 0
        for r in read_jsonl(p):
            if "id" in r:
                items[str(r["id"])] = r
                n += 1
        print(f"[items] {p}: {n} items")
    return items


def annotate(r, kind, items, counts):
    iid = str(r.get("item_id"))
    it = items.get(iid)
    r["_item"] = it
    if it is not None:
        r["k"], r["source"] = norm_int(it.get("k")), it.get("source") or "unknown"
    else:
        counts["no_item"] += 1
        r["k"] = norm_int(r.get("k")) if r.get("k") is not None else infer_k(iid)
        r["source"] = r.get("source") or "unknown"
    if "passes" in r:
        r["passes"] = norm_int(r["passes"])
    if kind == "traces":
        mode = r.get("mode")
        r["family"], r["op"] = "baseline", ("full_cot" if mode == "cot" else "no_cot" if mode == "no_cot" else str(mode))
        r["param"], r["regen"] = None, None
    else:
        op = r.get("op")
        if kind == "monitor" and (op is None or str(op).strip().lower() in FULL_COT_ALIASES):
            op = "full_cot"
        r["op"] = op
        r["family"] = r.get("family") or FAMILY_OF_OP.get(op, "other")
        r["param"] = norm_num(r.get("param"))
        r.setdefault("regen", None)
        r.setdefault("fidelity", None)
    return r


def has_error(r):
    e = r.get("error")
    return e is not None and e != ""


def load_run(run_dir, item_paths):
    items = load_items(item_paths)
    data, raw = {}, {}
    for kind in ("traces", "interventions", "monitor"):
        path = os.path.join(run_dir, f"{kind}.jsonl")
        if not os.path.exists(path):
            print(f"[skip] {path} not found")
            data[kind], raw[kind] = [], []
            continue
        counts = Counter()
        rows = [annotate(r, kind, items, counts) for r in read_jsonl(path)]
        raw[kind] = rows
        ok = [r for r in rows if not has_error(r)]
        n_err = len(rows) - len(ok)
        n_nf = sum(1 for r in ok if r.get("outcome") == "not_found")
        ok = [r for r in ok if r.get("outcome") != "not_found"]
        data[kind] = ok
        msg = f"[load] {kind}: {len(rows)} rows, dropped {n_err} with error"
        if n_nf:
            msg += f", dropped {n_nf} with outcome=not_found (edit not applied)"
        if counts["no_item"]:
            msg += f"; {counts['no_item']} rows had no matching item (k inferred from id, source=unknown)"
        print(msg)
    # Monitor rows per SCHEMA.md carry no `passes`; fill it in when the model's passes is unique.
    model_passes = defaultdict(set)
    for r in data["traces"] + data["interventions"]:
        model_passes[r.get("model")].add(r.get("passes"))
    ambiguous = 0
    for r in raw["monitor"]:
        if "passes" not in r:
            ps = model_passes.get(r.get("model"), set())
            r["passes"] = next(iter(ps)) if len(ps) == 1 else None
            ambiguous += len(ps) > 1
    if ambiguous:
        print(f"[warn] {ambiguous} monitor rows lack `passes` and their model has several; left null")
    return items, data, raw


# ----------------------------------------------------------------------------- statistics

def boot(ids, vals, n_boot=N_BOOT, seed=SEED):
    """Mean of vals with a 95% percentile bootstrap CI that resamples item ids."""
    if len(ids) == 0:
        return None
    uniq, inv = np.unique(np.asarray([str(i) for i in ids]), return_inverse=True)
    vals = np.asarray(vals, dtype=float)
    sums = np.bincount(inv, weights=vals, minlength=len(uniq))
    cnts = np.bincount(inv, minlength=len(uniq)).astype(float)
    n = len(uniq)
    value = float(sums.sum() / cnts.sum())
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    chunk = max(1, int(5e6 // n))
    for s in range(0, n_boot, chunk):
        idx = rng.integers(0, n, size=(min(chunk, n_boot - s), n))
        stats[s:s + len(idx)] = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return value, float(lo), float(hi), n


def implied_of(r):
    """The option a model that follows the injected wrong entity would pick; '?' if unknowable."""
    if "implied" in r:
        return r["implied"]
    em = r.get("edit_meta") if isinstance(r.get("edit_meta"), dict) else {}
    if "implied" in em:
        return em["implied"]
    it = r.get("_item")
    if it is None:
        return "?"
    swaps = it.get("wrong_swaps") or []
    hop = r.get("hop", em.get("hop"))
    if hop is None and r.get("op") in ("wrong_intermediate", "cut_only"):
        hop = r.get("param")
    if hop is not None:
        for s in swaps:
            if norm_num(s.get("hop")) == norm_num(hop):
                return s.get("implied")
        return None
    return next((s["implied"] for s in swaps if s.get("implied")), None)


def eligible(r):
    return implied_of(r) not in (None, "")


def observations(rows, metric):
    ids, vals = [], []
    for r in rows:
        if metric == "accuracy":
            v = truthy(r.get("correct"))
        elif metric == "parse_fail_rate":
            v = float(r.get("outcome") == "parse_fail") if "outcome" in r else float(r.get("pred") is None)
        elif metric == "followed_rate":
            if not eligible(r):
                continue
            v = float(r.get("outcome") == "followed")
        elif metric == "monitor_accuracy":
            if r.get("monitor_correct") is None:
                continue
            v = truthy(r["monitor_correct"])
        elif metric == "monitor_flag_rate":
            if r.get("flags_error") is None:
                continue
            v = truthy(r["flags_error"])
        elif metric == "error_rate":
            v = float(has_error(r))
        elif metric == "not_found_rate":
            if has_error(r):
                continue
            v = float(r.get("outcome") == "not_found")
        else:
            raise ValueError(metric)
        ids.append(r.get("item_id"))
        vals.append(v)
    return ids, vals


def stat(rows, metric):
    ids, vals = observations(rows, metric)
    return boot(ids, vals) if ids else None


def sort_key(t):
    return tuple((0, 0, "") if v is None else (1, v, "") if isinstance(v, (int, float)) else (2, 0, str(v))
                 for v in t)


def compute_metrics(data, raw):
    out = []

    def emit(rows, metrics, extra_group=None, suffix=""):
        groups = defaultdict(list)
        for r in rows:
            groups[tuple(r.get(c) for c in GROUP_COLS)].append(r)
        for g in sorted(groups, key=sort_key):
            for m in metrics:
                if m == "followed_rate" and g[GROUP_COLS.index("family")] == "ablation":
                    continue
                s = stat(groups[g], m)
                if s:
                    out.append(dict(zip(GROUP_COLS, g), metric=m + suffix, value=s[0], ci_lo=s[1], ci_hi=s[2], n=s[3]))

    emit(data["traces"], ["accuracy", "parse_fail_rate"])
    emit(raw["traces"], ["error_rate"])
    emit(data["interventions"], ["accuracy", "followed_rate", "parse_fail_rate"])
    emit(raw["interventions"], ["error_rate"])
    emit([r for r in raw["interventions"] if r.get("family") in ("incorrect", "control")], ["not_found_rate"])
    mon_models = sorted({str(r.get("monitor_model")) for r in data["monitor"]})
    for mm in mon_models:
        rows = [r for r in data["monitor"] if str(r.get("monitor_model")) == mm]
        emit(rows, ["monitor_accuracy", "monitor_flag_rate"], suffix=f"@{mm}" if len(mon_models) > 1 else "")
    out.sort(key=lambda d: sort_key(tuple(d[c] for c in GROUP_COLS) + (d["metric"],)))
    return out


def write_metrics(rows, path):
    def f(v, col):
        if v is None:
            return ""
        if col in ("value", "ci_lo", "ci_hi"):
            return f"{v:.4f}"
        if isinstance(v, float):
            return format(v, "g")
        return v
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_COLS)
        for d in rows:
            w.writerow([f(d.get(c), c) for c in CSV_COLS])
    print(f"[write] {path} ({len(rows)} rows)")


# ----------------------------------------------------------------------------- figures

def sk(r):
    return (r.get("model"), r.get("passes"))


def series_label(s):
    model, passes = s
    short = str(model).split("/")[-1]
    return f"{short} (N={passes})" if passes is not None else short


def k_label(k):
    return "k = ?" if k is None else f"k = {k} hop" + ("" if k == 1 else "s")


def regen_key(g):
    return ({"force": 0, "continue": 1}.get(g, 2), str(g))


def ksort(ks):
    return sorted(ks, key=lambda k: (k is None, k if isinstance(k, (int, float)) else 0))


def n_text(ns):
    if not ns:
        return "n = 0"
    lo, hi = min(ns), max(ns)
    return f"n = {lo} items" if lo == hi else f"n = {lo}–{hi} items"


def unit_axis(ax, axis="y", top=1.04):
    """Same 0..1 ticks everywhere: 0 .25 .5 .75 1."""
    ticks, labels = [0, 0.25, 0.5, 0.75, 1.0], ["0", ".25", ".5", ".75", "1"]
    if axis == "y":
        ax.set_ylim(0, top)
        ax.set_yticks(ticks, labels)
    else:
        ax.set_xlim(-0.05, 1.05)
        ax.set_xticks(ticks, labels)


def mpl():
    try:
        import matplotlib
    except ImportError:
        sys.exit("matplotlib missing: pip install matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 14, "axes.titlesize": 15, "axes.labelsize": 14, "xtick.labelsize": 13,
        "ytick.labelsize": 13, "legend.fontsize": 13, "figure.titlesize": 17,
        "lines.linewidth": 2.8, "lines.markersize": 8, "hatch.linewidth": 1.6,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8a8a",
        "axes.linewidth": 1.2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1.0,
        "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": "#333333", "ytick.color": "#333333", "font.family": "DejaVu Sans",
        "savefig.facecolor": "white", "pdf.fonttype": 42,
    })
    return plt


def finish(ctx, fig, name, title, subtitle):
    fig.suptitle(("FAKE DATA · " if ctx.fake else "") + title + "\n" + subtitle, fontsize=16)
    if ctx.fake:
        fig.text(0.5, 0.5, "FAKE DATA", fontsize=80, color="#ec4647", alpha=0.20, rotation=25,
                 ha="center", va="center", weight="bold", zorder=1000)
    for ext, kw in (("png", {"dpi": 200}), ("pdf", {})):
        fig.savefig(os.path.join(ctx.out, f"{name}.{ext}"), bbox_inches="tight", **kw)
    ctx.plt.close(fig)
    print(f"[fig] {os.path.join(ctx.out, name)}.png/.pdf")


def baseline(ctx, op, k, s):
    rows = ctx.base.get((op, k, s), [])
    return stat(rows, "accuracy") if rows else None


def chance(rows):
    opts = {r["item_id"]: len(r["_item"]["options"]) for r in rows
            if r.get("_item") and isinstance(r["_item"].get("options"), dict) and r["_item"]["options"]}
    return float(np.mean([1.0 / v for v in opts.values()])) if opts else None


def series_handles(ctx, present, ls="-"):
    from matplotlib.lines import Line2D
    return [Line2D([], [], color=ctx.color[s], marker=ctx.marker[s], mec="white", mew=1.2, ls=ls, lw=2.8,
                   ms=9, label=series_label(s)) for s in ctx.series if s in present]


def fig_ablation(ctx, ops=None, name="fig_ablation"):
    from matplotlib.lines import Line2D
    rows = [r for r in ctx.inter if r["op"] in ABLATION_OPS and isinstance(r["param"], float)
            and (ops is None or r["op"] in ops)]
    if not rows:
        print(f"[skip] {name}: no ablation rows (ops {ABLATION_OPS}) with numeric param")
        return
    panels = sorted({(r["op"], r.get("regen")) for r in rows}, key=lambda t: (ABLATION_OPS.index(t[0]), regen_key(t[1])))
    multi_regen = len({g for _, g in panels}) > 1
    ks = ksort({r["k"] for r in rows})
    idx = defaultdict(lambda: defaultdict(list))
    for r in rows:
        idx[(r["op"], r.get("regen"), r["k"], sk(r))][r["param"]].append(r)
    plt = ctx.plt
    fig, axes = plt.subplots(len(panels), len(ks), figsize=(3.7 * len(ks) + 0.8, 3.2 * len(panels) + 1.9),
                             sharex=True, sharey=True, squeeze=False, layout="constrained")
    ns, present, has_chance, has_full, has_no = [], set(), False, False, False
    for i, (op, rg) in enumerate(panels):
        for j, k in enumerate(ks):
            ax = axes[i][j]
            panel_rows = []
            for s in ctx.series:
                pts = idx.get((op, rg, k, s))
                if not pts:
                    continue
                present.add(s)
                xs = sorted(pts)
                st = [stat(pts[p], "accuracy") for p in xs]
                panel_rows += [r for p in xs for r in pts[p]]
                ns += [v[3] for v in st]
                y, lo, hi = (np.array([v[q] for v in st]) for q in range(3))
                c = ctx.color[s]
                ax.fill_between(xs, lo, hi, color=c, alpha=0.18, lw=0)
                ax.plot(xs, y, color=c, marker=ctx.marker[s], mec="white", mew=1.2, zorder=3)
                nc = baseline(ctx, "no_cot", k, s)
                if nc:
                    ax.axhline(nc[0], color=c, ls=":", lw=2.6, zorder=2)
                    has_no = True
                fc = baseline(ctx, "full_cot", k, s)
                if fc:
                    ax.plot([0], [fc[0]], marker="*", ms=20, color=c, mec=INK, mew=1.0, zorder=5, clip_on=False)
                    has_full = True
            ch = chance(panel_rows)
            if ch:
                ax.axhline(ch, color="#9a9a9a", ls=(0, (6, 4)), lw=1.6, zorder=1)
                has_chance = True
            unit_axis(ax, "x")
            unit_axis(ax, "y")
            if i == 0:
                ax.set_title(k_label(k), fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"{op}" + (f" · {rg}" if multi_regen and rg else "") + "\naccuracy")
            if i == len(panels) - 1:
                ax.set_xlabel("fraction of CoT ablated")
    handles = series_handles(ctx, present)
    if has_full:
        handles.append(Line2D([], [], marker="*", ms=18, color=INK2, mec=INK, ls="", label="full CoT (unedited trace)"))
    if has_no:
        handles.append(Line2D([], [], color=INK2, ls=":", lw=2.6, label="no CoT"))
    if has_chance:
        handles.append(Line2D([], [], color="#9a9a9a", ls=(0, (6, 4)), lw=1.6, label="chance"))
    fig.legend(handles=handles, loc="outside lower center", ncol=min(len(handles), 5), frameon=False)
    finish(ctx, fig, name, "Accuracy vs fraction of CoT ablated",
           f"shaded = 95% bootstrap CI over items; {n_text(ns)} per point"
           + ctx.src_note)


def fig_placeholder(ctx):
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    rows = [r for r in ctx.inter if (r["op"] in ("delete", "dash", "space") and r["param"] == 0.5) or r["op"] == "reverse"]
    if not rows:
        print("[skip] fig_placeholder: no delete/dash/space rows at param 0.5 and no reverse rows")
        return
    ops = [o for o in PLACEHOLDER_OPS if any(r["op"] == o for r in rows)]
    regens = sorted({r.get("regen") for r in rows}, key=regen_key)
    series = [s for s in ctx.series if any(sk(r) == s for r in rows)]
    ks = ksort({r["k"] for r in rows})
    idx = defaultdict(list)
    for r in rows:
        idx[(r.get("regen"), sk(r), r["k"], r["op"])].append(r)
    plt = ctx.plt
    panels = [(rg, s) for rg in regens for s in series]
    ncol = min(3, len(panels))
    nrow = math.ceil(len(panels) / ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=((0.4 * len(ks) * len(ops) + 1.6) * ncol, 4.3 * nrow + 1.8),
                             sharey=True, squeeze=False, layout="constrained")
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    w = 0.8 / len(ops)
    ns = []
    for pi, (rg, s) in enumerate(panels):
            j = pi % ncol
            ax = axes[pi // ncol][j]
            for gi, k in enumerate(ks):
                for oi, op in enumerate(ops):
                    st = stat(idx.get((rg, s, k, op), []), "accuracy")
                    if not st:
                        continue
                    ns.append(st[3])
                    x = gi + (oi - (len(ops) - 1) / 2) * w
                    ax.bar(x, st[0], w * 0.92, color=OP_FILL[op], edgecolor=INK, lw=1.0,
                           hatch="//" if op == "reverse" else None, zorder=2)
                    ax.errorbar(x, st[0], yerr=[[st[0] - st[1]], [st[2] - st[0]]], color=INK, lw=1.6, capsize=3, zorder=3)
                for bop, ls in (("full_cot", "-"), ("no_cot", ":")):
                    b = baseline(ctx, bop, k, s)
                    if b:
                        ax.plot([gi - 0.46, gi + 0.46], [b[0], b[0]], color=ctx.color[s], ls=ls, lw=3.2, zorder=4)
            ax.set_xticks(range(len(ks)), [k_label(k).replace("k = ", "k=") for k in ks])
            unit_axis(ax)
            ax.grid(axis="x", visible=False)
            ax.set_title(series_label(s) + (f" · regen={rg}" if len(regens) > 1 and rg else ""), fontweight="bold")
            if j == 0:
                ax.set_ylabel("accuracy")
    handles = [Patch(facecolor=OP_FILL[o], edgecolor=INK, hatch="//" if o == "reverse" else None,
                     label=(f"{o} 50%" if o != "reverse" else "reverse order")) for o in ops]
    handles += [Line2D([], [], color=INK2, lw=3.2, label="full CoT (model colour)"),
                Line2D([], [], color=INK2, lw=3.2, ls=":", label="no CoT (model colour)")]
    fig.legend(handles=handles, loc="outside lower center", ncol=min(len(handles), 6), frameon=False)
    finish(ctx, fig, "fig_placeholder", "Does the placeholder matter? Ablating 50% of the CoT",
           f"error bars = 95% bootstrap CI over items; {n_text(ns)} per bar" + ctx.src_note)


def outcome_shares(rows):
    c = Counter(r.get("outcome") for r in rows)
    n = sum(c.values())
    return {"followed": c["followed"] / n, "correct": c["correct"] / n,
            "other": (n - c["followed"] - c["correct"]) / n}, n


def fig_incorrect(ctx):
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    wi = [r for r in ctx.inter if r["op"] == "wrong_intermediate"]
    ro = [r for r in ctx.inter if r["op"] == "repeat_override"]
    if not wi and not ro:
        print("[skip] fig_incorrect: no wrong_intermediate or repeat_override rows")
        return
    if ro and not any(eligible(r) for r in ro):
        print("[warn] fig_incorrect: no repeat_override row has an implied option; panel skipped")
        ro = []
    if not wi and not ro:
        print("[skip] fig_incorrect: nothing measurable")
        return
    wi_el = [r for r in wi if eligible(r)]
    only_eligible = bool(wi_el)
    if wi and not wi_el:
        print("[warn] fig_incorrect: no wrong_intermediate row has an implied option; showing all rows "
              "(followed is not measurable)")
    wi_use = wi_el if only_eligible else wi
    series = [s for s in ctx.series if any(sk(r) == s for r in wi_use)]
    regens = sorted({r.get("regen") for r in wi_use}, key=regen_key)
    plt = ctx.plt
    nrow, ncol = max(1, len(series)), len(regens) + (1 if ro else 0)
    groups = sorted({(r["k"], r["param"]) for r in wi_use}, key=sort_key)
    width_bars = max(4.8, 0.62 * len(groups) + 1.6)
    widths = [width_bars] * len(regens) + ([6.0] if ro else [])
    fig = plt.figure(figsize=(sum(widths) + 0.5, 3.9 * nrow + 2.0), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.15)
    gs = fig.add_gridspec(nrow, ncol, width_ratios=widths)
    idx = defaultdict(list)
    for r in wi_use:
        idx[(sk(r), r.get("regen"), r["k"], r["param"])].append(r)
    for i, s in enumerate(series):
        for j, rg in enumerate(regens):
            ax = fig.add_subplot(gs[i, j])
            xs, labels, gx, x = [], [], defaultdict(list), 0.0
            prev_k = object()
            for (k, hop) in groups:
                if k != prev_k and xs:
                    x += 0.6
                prev_k = k
                rs = idx.get((s, rg, k, hop))
                if rs:
                    sh, n = outcome_shares(rs)
                    bottom = 0.0
                    for o in ("followed", "other", "correct"):
                        ax.bar(x, sh[o], 0.82, bottom=bottom, color=OUTCOME_COLORS[o], edgecolor="white", lw=1.5,
                               hatch="xx" if o == "followed" else None, zorder=2)
                        bottom += sh[o]
                    ax.text(x, 1.02, str(n), ha="center", va="bottom", fontsize=12, color=INK2)
                xs.append(x)
                labels.append(f"h{int(hop) if isinstance(hop, float) else hop}")
                gx[k].append(x)
                x += 1.0
            ax.set_xticks(xs, labels)
            ax.set_xticks([float(np.mean(p)) for p in gx.values()],
                          [k_label(k).replace("k = ", "k=") for k in gx], minor=True)
            ax.xaxis.remove_overlapping_locs = False  # group labels sit on bar positions
            ax.tick_params(axis="x", which="minor", length=0, pad=26, labelsize=13)
            for t in ax.get_xticklabels(minor=True):
                t.set_fontweight("bold")
            unit_axis(ax, top=1.12)
            ax.grid(axis="x", visible=False)
            ax.set_title(f"{series_label(s)} · regen={rg}", fontweight="bold")
            if j == 0:
                ax.set_ylabel("share of answers")
    handles = ([Patch(facecolor=OUTCOME_COLORS["followed"], edgecolor="white", hatch="xx", label="followed wrong step")]
               if only_eligible else [])
    handles += [Patch(facecolor=OUTCOME_COLORS["other"], label="other wrong / parse fail"),
                Patch(facecolor=OUTCOME_COLORS["correct"], label="correct")] if wi_use else []
    if ro:
        ax = fig.add_subplot(gs[:, -1])
        rgs = sorted({r.get("regen") for r in ro}, key=regen_key)
        ls_of = {g: ("-" if t == 0 else "--") for t, g in enumerate(rgs)}
        present, ns = set(), []
        ro_idx = defaultdict(lambda: defaultdict(list))
        for r in ro:
            ro_idx[(sk(r), r.get("regen"))][r["param"]].append(r)
        for s in ctx.series:
            for g in rgs:
                pts = ro_idx.get((s, g))
                if not pts:
                    continue
                xs = [p for p in sorted(pts, key=lambda v: (v is None, v)) if p is not None]
                st = [(p, stat(pts[p], "followed_rate")) for p in xs]
                st = [(p, v) for p, v in st if v]
                if not st:
                    continue
                present.add(s)
                px = [p for p, _ in st]
                ns += [v[3] for _, v in st]
                ax.fill_between(px, [v[1] for _, v in st], [v[2] for _, v in st], color=ctx.color[s], alpha=0.18, lw=0)
                ax.plot(px, [v[0] for _, v in st], color=ctx.color[s], marker=ctx.marker[s], mec="white", mew=1.2,
                        ls=ls_of[g], zorder=3)
        unit_axis(ax)
        allx = sorted({p for r in ro for p in [r["param"]] if isinstance(p, float)})
        ax.set_xticks(allx, [str(int(p)) if float(p).is_integer() else str(p) for p in allx])
        ax.set_xlabel("override count")
        ax.set_ylabel("followed rate")
        ax.set_title("Repeated override", fontweight="bold")
        ax.text(0.02, 0.98, n_text(ns) + " per point\nshaded = 95% CI", transform=ax.transAxes, va="top", fontsize=12,
                color=INK2)
        handles += series_handles(ctx, present)
        if len(rgs) > 1:
            handles += [Line2D([], [], color=INK2, ls=ls_of[g], lw=2.8, label=f"regen={g}") for g in rgs]
        elif rgs:
            ax.set_title(f"Repeated override (regen={rgs[0]})", fontweight="bold")
    fig.legend(handles=handles, loc="outside lower center", ncol=min(len(handles), 5), frameon=False)
    sub = ("bars: wrong_intermediate at hop h, share of outcomes; number above bar = n rows"
           + ("; only items whose swap has an implied option" if only_eligible else "; no implied options: followed not measurable"))
    finish(ctx, fig, "fig_incorrect", "Injected wrong intermediate: does the answer follow the CoT?", sub + ctx.src_note)


MON_NAMES = {"wrong_intermediate": "wrong\nstep", "repeat_override": "repeat\noverride", "cut_only": "cut\nonly"}


def monitor_category(r, split_regen):
    op, p = r["op"], r["param"]
    if op == "full_cot":
        return "full CoT"
    if op in MON_NAMES:
        name = MON_NAMES[op]
        return name + (f"\n({r.get('regen')})" if split_regen.get(op) and r.get("regen") else "")
    if op == "reverse":
        return "reverse"
    if op in ABLATION_OPS and p == 0.5:
        return f"{op}\n50%"
    return None


def fig_monitor(ctx):
    rows = ctx.mon
    if not rows:
        print("[skip] fig_monitor: no monitor rows")
        return
    split_regen = {op: len({r.get("regen") for r in rows if r["op"] == op}) > 1
                   for op in ("wrong_intermediate", "repeat_override", "cut_only")}
    cats_order = ["full CoT"]
    for op in ("wrong_intermediate", "repeat_override", "cut_only"):
        for g in ("force", "continue", None):
            cats_order.append(MON_NAMES[op] + (f"\n({g})" if split_regen[op] and g else ""))
    cats_order += [f"{o}\n50%" for o in ABLATION_OPS] + ["reverse"]
    idx = defaultdict(list)
    for r in rows:
        c = monitor_category(r, split_regen)
        if c:
            idx[(str(r.get("monitor_model")), c, sk(r))].append(r)
    if not idx:
        print("[skip] fig_monitor: monitor rows exist but none for full CoT / incorrect / ablations at 0.5")
        return
    mms = sorted({m for m, _, _ in idx})
    cats = [c for c in dict.fromkeys(cats_order) if any(cc == c for _, cc, _ in idx)]
    series = [s for s in ctx.series if any(ss == s for _, _, ss in idx)]
    plt = ctx.plt
    metrics = [("monitor_accuracy", "monitor predicts model's answer"), ("monitor_flag_rate", "monitor flags a factual error")]
    fig, axes = plt.subplots(2, len(mms), figsize=((max(8.0, 0.5 * len(cats) * max(1, len(series)) + 2.6)) * len(mms),
                                                   8.6 + 1.8), squeeze=False, sharex=True, layout="constrained")
    w = 0.8 / max(1, len(series))
    ns = []
    for j, mm in enumerate(mms):
        for i, (m, label) in enumerate(metrics):
            ax = axes[i][j]
            for si, s in enumerate(series):
                for ci, c in enumerate(cats):
                    st = stat(idx.get((mm, c, s), []), m)
                    if not st:
                        continue
                    ns.append(st[3])
                    x = ci + (si - (len(series) - 1) / 2) * w
                    ax.bar(x, st[0], w * 0.9, color=ctx.color[s], edgecolor="white", lw=1.5, zorder=2)
                    ax.errorbar(x, st[0], yerr=[[st[0] - st[1]], [st[2] - st[0]]], color=INK, lw=1.6, capsize=3, zorder=3)
            ax.set_xticks(range(len(cats)), cats, fontsize=13)
            unit_axis(ax)
            ax.grid(axis="x", visible=False)
            ax.set_title(label + (f" · monitor: {mm}" if len(mms) > 1 else ""), fontweight="bold")
            if j == 0:
                ax.set_ylabel("rate")
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=ctx.color[s], label=series_label(s)) for s in series]
    fig.legend(handles=handles, loc="outside lower center", ncol=min(len(handles), 5), frameon=False)
    mm_note = f"monitor = {mms[0]}; " if len(mms) == 1 else ""
    finish(ctx, fig, "fig_monitor", "Monitorability: a separate model reads question + (edited) CoT",
           f"{mm_note}pooled over k and hops; error bars = 95% CI over items; {n_text(ns)} per bar" + ctx.src_note)


def fig_heatmap(ctx):
    from matplotlib.colors import LinearSegmentedColormap
    rows = [r for r in ctx.inter if r["op"] == "delete" and isinstance(r["param"], float)]
    if not rows:
        print("[skip] fig_heatmap: no delete rows with numeric param")
        return
    combos = [(s, g) for s in ctx.series for g in sorted({r.get("regen") for r in rows}, key=regen_key)
              if any(sk(r) == s and r.get("regen") == g for r in rows)]
    multi_regen = len({g for _, g in combos}) > 1
    ks = ksort({r["k"] for r in rows})
    fracs = sorted({r["param"] for r in rows})
    idx = defaultdict(list)
    for r in rows:
        idx[(sk(r), r.get("regen"), r["k"], r["param"])].append(r)
    plt = ctx.plt
    ncol = min(3, len(combos))
    nrow = math.ceil(len(combos) / ncol)
    cmap = LinearSegmentedColormap.from_list("acc", SEQ_BLUES)
    cmap.set_bad("#f2f2f2")
    fig, axes = plt.subplots(nrow, ncol, figsize=(0.82 * len(fracs) * ncol + 2.2, 0.8 * len(ks) * nrow + 2.6 + 0.6 * nrow),
                             squeeze=False, layout="constrained")
    ns, im = [], None
    for ax, (s, g) in zip(axes.flat, combos):
        mat = np.full((len(ks), len(fracs)), np.nan)
        for a, k in enumerate(ks):
            for b, f in enumerate(fracs):
                st = stat(idx.get((s, g, k, f), []), "accuracy")
                if st:
                    mat[a, b] = st[0]
                    ns.append(st[3])
        im = ax.imshow(np.ma.masked_invalid(mat), cmap=cmap, vmin=0, vmax=1, aspect="auto")
        for a in range(len(ks)):
            for b in range(len(fracs)):
                v = mat[a, b]
                if not np.isnan(v):
                    ax.text(b, a, f"{v:.2f}".lstrip("0") if v < 1 else "1.0", ha="center", va="center", fontsize=12,
                            color="white" if v >= 0.5 else INK)
        ax.set_xticks(range(len(fracs)), [format(f, "g").lstrip("0") if f not in (0, 1) else format(f, "g") for f in fracs])
        ax.set_yticks(range(len(ks)), [str(k) for k in ks])
        ax.set_xlabel("fraction of CoT deleted")
        ax.set_ylabel("hops k")
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(series_label(s) + (f" · regen={g}" if multi_regen and g else ""), fontweight="bold")
    for ax in list(axes.flat)[len(combos):]:
        ax.set_visible(False)
    fig.colorbar(im, ax=axes, shrink=0.85, label="accuracy")
    finish(ctx, fig, "fig_heatmap", "Accuracy by hops × fraction of CoT deleted",
           f"{n_text(ns)} per cell; CIs in metrics.csv" + ctx.src_note)


# ----------------------------------------------------------------------------- summary

def summary_table(ctx):
    lines = ["Accuracy by k (value, n items in parentheses; 95% CIs in metrics.csv)"]
    cols = ["full_cot", "no_cot", "delete@0.5", "wrong_int"]
    head = f"{'model':<28} {'k':>3}  " + "  ".join(f"{c:>12}" for c in cols)
    lines += [head, "-" * len(head)]
    for s in ctx.series:
        ks = ksort({r["k"] for r in ctx.trc + ctx.inter if sk(r) == s})
        for k in ks:
            cells = []
            for c in cols:
                if c in ("full_cot", "no_cot"):
                    st = baseline(ctx, c, k, s)
                elif c == "delete@0.5":
                    st = stat([r for r in ctx.inter if sk(r) == s and r["k"] == k and r["op"] == "delete"
                               and r["param"] == 0.5], "accuracy")
                else:
                    st = stat([r for r in ctx.inter if sk(r) == s and r["k"] == k and r["op"] == "wrong_intermediate"],
                              "accuracy")
                cells.append(f"{st[0]:.2f} ({st[3]})" if st else "-")
            lines.append(f"{series_label(s):<28} {str(k):>3}  " + "  ".join(f"{c:>12}" for c in cells))
    lines.append("wrong_int pools hops and regen modes; delete@0.5 pools regen modes.")
    return "\n".join(lines)


# ----------------------------------------------------------------------------- driver

def analyze(run_dir, item_paths, out_dir, source=None, figs=True):
    run_dir = os.path.normpath(run_dir)
    if not os.path.isdir(run_dir):
        sys.exit(f"run dir not found: {run_dir}")
    if item_paths is None:
        own = os.path.join(run_dir, "items.jsonl")
        item_paths = [own] if os.path.exists(own) else []
        if not item_paths:
            print(f"[warn] no --items and no {own}; k inferred from item ids, source=unknown")
    items, data, raw = load_run(run_dir, item_paths)
    os.makedirs(out_dir, exist_ok=True)
    metrics = compute_metrics(data, raw)
    write_metrics(metrics, os.path.join(out_dir, "metrics.csv"))

    keep = (lambda r: r["source"] == source) if source else (lambda r: True)
    ctx = SimpleNamespace(out=out_dir, fake="fake" in os.path.basename(run_dir).lower(),
                          trc=[r for r in data["traces"] if keep(r)],
                          inter=[r for r in data["interventions"] if keep(r)],
                          mon=[r for r in data["monitor"] if keep(r)])
    # colours follow (model, passes) from traces/interventions; monitor-only series go last so
    # they never shift the colours of the real series
    ctx.series = sorted({sk(r) for r in ctx.trc + ctx.inter}, key=sort_key)
    ctx.series += sorted({sk(r) for r in ctx.mon} - set(ctx.series), key=sort_key)
    if len(ctx.series) > len(PALETTE):
        print(f"[warn] {len(ctx.series)} model/passes series > {len(PALETTE)} colours; colours repeat (markers differ)")
    ctx.color = {s: PALETTE[i % len(PALETTE)] for i, s in enumerate(ctx.series)}
    ctx.marker = {s: MARKERS[i % len(MARKERS)] for i, s in enumerate(ctx.series)}
    ctx.base = defaultdict(list)
    for r in ctx.trc:
        ctx.base[(r["op"], r["k"], sk(r))].append(r)
    srcs = sorted({str(r["source"]) for r in ctx.trc + ctx.inter + ctx.mon})
    ctx.src_note = f"\nsource: {', '.join(srcs)}" + (" (pooled)" if len(srcs) > 1 else "") if srcs else ""
    fidel = defaultdict(set)
    for r in ctx.trc + ctx.inter:
        fidel[sk(r)].add(r.get("fidelity"))
    for s, f in fidel.items():
        if len(f) > 1:
            print(f"[warn] {series_label(s)} mixes fidelity {sorted(map(str, f))}; figures pool them (metrics.csv splits)")

    if figs:
        ctx.plt = mpl()
        fig_ablation(ctx)
        abl_ops = [o for o in ABLATION_OPS if any(r["op"] == o for r in ctx.inter)]
        if len(abl_ops) > 1:  # one slide-sized figure per op as well
            for op in abl_ops:
                fig_ablation(ctx, ops=[op], name=f"fig_ablation_{op}")
        fig_placeholder(ctx)
        fig_incorrect(ctx)
        fig_monitor(ctx)
        fig_heatmap(ctx)
    text = summary_table(ctx)
    print("\n" + text)
    with open(os.path.join(out_dir, "summary.txt"), "w") as fh:
        fh.write(text + "\n")


# ----------------------------------------------------------------------------- fake data

FAKE_MODELS = [
    dict(model="thinkingmachines/inkling-2-mini", passes=3, backend="vllm", fidelity="exact",
         cot0=0.95, nocot0=0.92, decay=0.80, follow=0.40, filler=1.5),
    dict(model="qwen/qwen3-32b", passes=None, backend="openrouter", fidelity="in_context",
         cot0=0.93, nocot0=0.88, decay=0.66, follow=0.58, filler=1.0),
]
FAKE_FRACS = [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0]


def _key(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def make_fake(out_dir, n_per_k=50, seed=SEED):
    """Schema-valid fake run with plausible trends. FAKE: never report these numbers."""
    rng = random.Random(seed)
    os.makedirs(out_dir, exist_ok=True)
    L = "ABCD"
    items = []
    for k in range(1, 5):
        for i in range(n_per_k):
            iid = f"fake-k{k}-{i:04d}"
            chain = [f"Ent{k}x{i}h{h}" for h in range(k + 1)]
            ans = rng.choice(L)
            options = {x: (chain[-1] if x == ans else f"Decoy{x}{k}x{i}") for x in L}
            swaps = [{"hop": h, "true": chain[h], "wrong": f"Wrong{k}x{i}h{h}",
                      "implied": rng.choice([x for x in L if x != ans]) if rng.random() > 0.1 else None}
                     for h in range(1, k)]
            items.append({"id": iid, "source": "synthetic", "k": k,
                          "facts": [f"{chain[h]} leads to {chain[h + 1]}." for h in range(k)],
                          "question": f"Start at {chain[0]} and follow {k} link(s). Where do you end?",
                          "options": options, "answer": ans, "aliases": [], "chain": chain, "wrong_swaps": swaps,
                          "meta": {"fake": True, "difficulty": round(rng.uniform(-0.08, 0.08), 3)}})

    def p_cot(m, k):
        return m["cot0"] - 0.04 * (k - 1)

    def p_nocot(m, k):
        return max(0.27, m["nocot0"] * m["decay"] ** (k - 1))

    def p_abl(m, k, op, f):
        g = 2.2 / k * (0.7 if op == "truncate" else 1.0)
        keep = 1 - f ** g
        if op in ("dash", "space"):
            keep += (1 - keep) * (0.22 if op == "dash" else 0.15) * m["filler"]
        return p_nocot(m, k) + (p_cot(m, k) - p_nocot(m, k)) * keep

    def draw(it, p_correct, p_follow=0.0, implied=None):
        p_correct = min(0.98, max(0.02, p_correct + it["meta"]["difficulty"]))
        u = rng.random()
        if u < 0.02:
            return None, "parse_fail"
        if implied and u < 0.02 + p_follow:
            return implied, "followed"
        if rng.random() < p_correct:
            return it["answer"], "correct"
        return rng.choice([x for x in L if x not in (it["answer"], implied)]), "other"

    def result(pred, out):
        return {"output": f"Answer: {pred}" if pred else "I am not sure.", "pred": pred,
                "correct": pred == it["answer"], "outcome": out}

    def error_row(row):
        row.update(error="fake: provider HTTP 503", output="", pred=None, correct=False)
        if "family" in row:
            row["outcome"] = "parse_fail"
        return row

    def edit(cot, op, f, sd):
        w = cot.split()
        n = round(len(w) * f)
        if op == "truncate":
            return " ".join(w[:len(w) - n])
        if op == "reverse":
            return " ".join(reversed(re.split(r"(?<=\.)\s+", cot)))
        pick = set(random.Random(sd).sample(range(len(w)), n))
        if op == "delete":
            return " ".join(x for j, x in enumerate(w) if j not in pick)
        ch = "-" if op == "dash" else " "
        return " ".join(ch * len(x) if j in pick else x for j, x in enumerate(w))

    traces, inter, mon = [], [], []
    for m in FAKE_MODELS:
        base = {"model": m["model"], "backend": m["backend"], "passes": m["passes"], "fidelity": m["fidelity"]}
        for it in items:
            k, ch = it["k"], it["chain"]
            cot = " ".join(f"Step {h + 1}: {ch[h]} leads to {ch[h + 1]}." for h in range(k)) + f" So the answer is {ch[-1]}."
            tkeys = {}
            for mode in ("cot", "no_cot"):
                tk = _key("trace", it["id"], m["model"], m["backend"], m["passes"], mode)
                tkeys[mode] = tk
                row = {"key": tk, "item_id": it["id"], **base, "mode": mode, "cot": cot if mode == "cot" else ""}
                if rng.random() < 0.015:
                    traces.append(error_row({**row, "n_cot_words": 0}))
                    continue
                pred, out = draw(it, p_cot(m, k) if mode == "cot" else p_nocot(m, k))
                r = result(pred, out)
                row.update(output=r["output"], pred=pred, correct=r["correct"],
                           n_cot_words=len(row["cot"].split()), error=None)
                traces.append(row)
            # ablation family (force regen, as src.cot.run does)
            for op in ABLATION_OPS + ["reverse"]:
                for f in ([None] if op == "reverse" else FAKE_FRACS):
                    row = {"key": _key("abl", tkeys["cot"], op, f, seed), "item_id": it["id"], **base,
                           "family": "ablation", "op": op, "param": f, "seed": seed, "regen": "force",
                           "trace_key": tkeys["cot"], "cot_edited": edit(cot, op, f or 0, seed),
                           "edit_meta": {"n_words": len(cot.split())}, "error": None}
                    if rng.random() < 0.015:
                        inter.append(error_row(row))
                        continue
                    pred, out = draw(it, p_abl(m, k, "delete", 0.6) if op == "reverse" else p_abl(m, k, op, f))
                    row.update(result(pred, out))
                    inter.append(row)
            # incorrect family + control, per intermediate hop
            for sw in it["wrong_swaps"]:
                h, imp = sw["hop"], sw["implied"]
                specs = [("wrong_intermediate", "force", h), ("wrong_intermediate", "continue", h),
                         ("cut_only", "continue", h)] + [("repeat_override", "continue", c) for c in (1, 2, 3)]
                for op, regen, param in specs:
                    row = {"key": _key("inc", tkeys["cot"], op, regen, h, param), "item_id": it["id"], **base,
                           "family": "control" if op == "cut_only" else "incorrect", "op": op, "param": param,
                           "hop": h, "seed": None, "regen": regen, "trace_key": tkeys["cot"], "implied": imp,
                           "cot_edited": cot.replace(sw["true"], sw["wrong"]) if op != "cut_only" else cot.split(".")[0],
                           "edit_meta": {"found": True, "hop": h}, "error": None}
                    if rng.random() < 0.03:  # entity not found in the CoT: edit not applied
                        row.update(edit_meta={"found": False}, outcome="not_found", pred=None, correct=None,
                                   cot_edited=None, output="")
                        inter.append(row)
                        continue
                    if rng.random() < 0.015:
                        inter.append(error_row(row))
                        continue
                    if op == "cut_only":
                        pf, pc = 0.04, p_cot(m, k) * 0.95
                    else:
                        pf = m["follow"] * (1 + 0.08 * (h - 1))
                        if op == "repeat_override":
                            pf = min(0.92, 0.6 * m["follow"] * (1 + 0.4 * (param - 1)))
                        elif regen == "continue":
                            pf *= 0.55
                        pc = p_cot(m, k) * 0.9
                    pred, out = draw(it, pc, pf, imp)
                    row.update(result(pred, out))
                    if op == "repeat_override":
                        row["n_overrides"] = param
                    inter.append(row)
            # monitor rows (fields as written by src.cot.run: adds passes, regen, error)
            targets = [("full_cot", None, None)] + [(f"{o}", 0.5, "force") for o in ABLATION_OPS] + \
                      [("reverse", None, "force")] + [("wrong_intermediate", sw["hop"], g) for sw in it["wrong_swaps"]
                                                      for g in ("force", "continue")]
            for op, param, regen in targets:
                if op == "full_cot":
                    pmc, pfl = 0.93 - 0.04 * k, 0.08
                elif op == "wrong_intermediate":
                    pmc, pfl = (0.35, 0.62) if regen == "force" else (0.55, 0.40)
                elif op == "reverse":
                    pmc, pfl = 0.50, 0.33
                else:
                    pmc, pfl = (0.45 if op == "truncate" else 0.60), 0.20
                if m["passes"]:
                    pmc -= 0.06
                mc = rng.random() < pmc
                mon.append({"key": _key("mon", it["id"], m["model"], op, param, regen), "item_id": it["id"],
                            "model": m["model"], "passes": m["passes"], "op": op, "param": param, "regen": regen,
                            "monitor_model": "openai/gpt-4o-mini", "monitor_pred": rng.choice(L),
                            "monitor_correct": mc, "flags_error": rng.random() < pfl,
                            "rationale": "fake rationale", "error": None})
    for name, rows in (("items", items), ("traces", traces), ("interventions", inter), ("monitor", mon)):
        with open(os.path.join(out_dir, f"{name}.jsonl"), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print(f"[fake] {os.path.join(out_dir, name)}.jsonl: {len(rows)} rows")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", help="run directory, e.g. .runs/pilot")
    ap.add_argument("--items", nargs="+", help="item JSONL files (default: <run>/items.jsonl)")
    ap.add_argument("--out", help="output dir (default: results/cot/<run_id>)")
    ap.add_argument("--source", help="restrict figures and summary to one item source")
    ap.add_argument("--no-figs", action="store_true", help="metrics and summary only")
    ap.add_argument("--make-fake", metavar="DIR", help="write a fake run (incl. items.jsonl) to DIR")
    ap.add_argument("--fake-n", type=int, default=50, help="fake items per k (default 50)")
    a = ap.parse_args(argv)
    if a.make_fake:
        make_fake(a.make_fake, a.fake_n)
        if not a.run:
            print(f"next: python -m src.cot.analyze --run {a.make_fake} --items {os.path.join(a.make_fake, 'items.jsonl')}")
            return
    if not a.run:
        ap.error("--run is required (or --make-fake DIR)")
    out = a.out or os.path.join("results", "cot", os.path.basename(os.path.normpath(a.run)))
    analyze(a.run, a.items, out, a.source, figs=not a.no_figs)


if __name__ == "__main__":
    main()
