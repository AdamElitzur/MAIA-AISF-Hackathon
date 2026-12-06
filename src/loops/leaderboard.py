"""Aggregate CoT-perturbation results across routes into one leaderboard.

Inputs (any number of files, directories (recursive) or globs; .jsonl / .jsonl.gz / .json):
  JSONL    text-route rows (Francesco's src/cot/run.py, or src.loops.leaderboard_text). Tolerant field lookup:
           arm <- arm | intervention | op; mode <- mode | regen (continue / force|readout) | arm prefix/suffix;
           correct <- correct | outcome in {gold, correct}; ok <- status == "ok" (else no error & answer present);
           hop <- hop_count | k | item_id ("hop5-..."/"syn-k5-..."); route <- route | fidelity | backend.
  JSON     native Inkling results from src.loops.modal_app ({"rows": [...]}, rows with type="result",
           loop_count, arm, status, correct, item_id, hop_count)

Arm normalisation -> (mode, edit): noise prefixes perturb_/edit_/cot_ stripped; cont_/continue_ or suffix
  _continue/_cont -> continue; readout_/force_/replay_ or suffix _force/_readout -> readout; an explicit mode
  or regen field wins. immediate/no_cot/full/cross_* with no mode -> base. full/unedited -> identity, except
  native replay_identity -> identity_reencode (decode/re-encode control; native replay_full is the identity).
  No mode information at all -> readout.
Model label: native modal rows "inkling-varloop-p{loop_count} (exact)"; JSONL rows
  "<model id after last '/'> (<route>)", route or_text_prefill -> text_prefill.

Scores per (model, mode, arm), on the paired item set where the model's identity arm (same mode) is
status ok AND correct, and the arm is status ok:
  retention     = accuracy(arm) on those items                      (identity -> 1 by construction)
  norm_reliance = (acc_arm - acc_empty) / (acc_identity - acc_empty) on items where empty is also ok
                  (1 = as good as the intact CoT, 0 = no better than no prefix/fresh reasoning)
95% CIs: item bootstrap (2000 resamples). n reported.

    python -m src.loops.leaderboard .runs/leaderboard/lb1/rows.jsonl results/loops/*.json
    python -m src.loops.leaderboard FILES --hops 5-8 --mode continue --out-dir results/loops
"""
import argparse, csv, glob as globmod, gzip, json, math, pathlib, random, re, sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
NOT_PERTURB = {"identity", "empty", "identity_reencode"}


_MODE_ALIAS = {"continue": "continue", "cont": "continue", "regen_continue": "continue",
               "readout": "readout", "force": "readout", "replay": "readout", "base": "base"}
_PREFIX_MODE = (("cont_", "continue"), ("continue_", "continue"), ("readout_", "readout"), ("force_", "readout"),
                ("replay_", "readout"))
_SUFFIX_MODE = (("_continue", "continue"), ("_cont", "continue"), ("_readout", "readout"), ("_force", "readout"))
_NOISE = ("perturb_", "edit_", "cot_", "pert_")
BASE_ARMS = {"immediate", "no_cot", "nocot", "full", "trace"}


def norm_arm(arm, mode=None, native=False):
    """Any arm spelling (+ optional mode/regen field) -> (mode, edit)."""
    a = str(arm).strip()
    m = _MODE_ALIAS.get(str(mode).lower()) if mode else None
    if not m and (a in BASE_ARMS or a.startswith("cross_")):
        return "base", "immediate" if a in ("no_cot", "nocot") else a
    replay_pref = False
    changed = True
    while changed:
        changed = False
        for pre in _NOISE:
            if a.startswith(pre):
                a, changed = a[len(pre):], True
        for pre, md in _PREFIX_MODE:
            if a.startswith(pre):
                a, changed = a[len(pre):], True
                m = m or md
                replay_pref = replay_pref or pre == "replay_"
        for suf, md in _SUFFIX_MODE:
            if a.endswith(suf):
                a, changed = a[:-len(suf)], True
                m = m or md
    if a == "identity" and replay_pref and native:
        a = "identity_reencode"            # native decode/re-encode control; replay_full is the identity
    elif a in ("full", "unedited", "none", "orig", "original"):
        a = "identity"
    elif a in ("no_prefix", "fresh"):
        a = "empty"
    return m or "readout", a


def _route_label(route, r):
    route = str(route or r.get("fidelity") or r.get("backend") or "text_prefill")
    if route in ("or_text_prefill", "prefill", "openrouter", "in_context", "text"):
        return "text_prefill"
    if route.startswith("exact") or route in ("vllm", "hf", "vllm_ids"):
        return "exact"
    return route


def _correct(r):
    if r.get("correct") is not None:
        return bool(r["correct"])
    o = r.get("outcome")
    if o is not None:
        return o in ("gold", "correct")
    if r.get("answer") is not None and r.get("gold") is not None:
        return r["answer"] == r["gold"]
    return False


def _ok(r):
    st = r.get("status")
    if st is not None:
        return st == "ok"
    if r.get("error"):
        return False
    if r.get("eligible") is False or r.get("eligibility") is False:
        return False
    ans = r.get("answer", r.get("pred"))
    return ans is not None or r.get("correct") is not None


def _hop(r):
    for k in ("hop_count", "k", "hops"):
        if r.get(k) is not None:
            return int(r[k])
    m = re.match(r"(?:hop|syn-k)(\d+)", str(r.get("item_id", "")))
    return int(m.group(1)) if m else None


def expand(paths):
    out = []
    for p in paths:
        hits = [pathlib.Path(x) for x in globmod.glob(p, recursive=True)] or [pathlib.Path(p)]
        for h in hits:
            if h.is_dir():
                out += sorted(x for x in h.rglob("*") if x.is_file() and
                              (x.name.endswith((".jsonl", ".jsonl.gz", ".json", ".json.gz"))))
            elif h.exists():
                out.append(h)
            else:
                print(f"warning: {p} not found", file=sys.stderr)
    return out


def _read(p):
    return (gzip.open(p, "rt") if p.name.endswith(".gz") else p.open()).read()


def text_row(r):
    arm = r.get("arm") or r.get("intervention") or r.get("op")
    if arm is None or r.get("item_id") is None:
        return None
    mode, edit = norm_arm(arm, r.get("mode") or r.get("regen"))
    model = str(r.get("model", "?")).split("/")[-1]
    route = _route_label(r.get("route"), r)
    if route == "exact" and r.get("loop_count") is not None and "varloop" not in model:
        model = f"{model}-p{r['loop_count']}"
    return {"model": f"{model} ({route})", "mode": mode, "arm": edit, "item_id": r["item_id"], "hop_count": _hop(r),
            "ok": _ok(r), "correct": _correct(r)}


def load_rows(paths):
    out, skipped = [], 0
    for p in expand(paths):
        txt = _read(p)
        head = txt.lstrip()[:200]
        if head.startswith("{") and '"rows"' in head and not txt.lstrip().startswith("{\"run_id"):
            try:
                d = json.loads(txt)
            except json.JSONDecodeError:
                d = None
            if isinstance(d, dict) and isinstance(d.get("rows"), list):
                for r in d["rows"]:
                    if r.get("type") != "result":
                        continue
                    mode, arm = norm_arm(r["arm"], native=True)
                    out.append({"model": f"inkling-varloop-p{r.get('loop_count')} (exact)", "mode": mode,
                                "arm": arm, "item_id": r["item_id"], "hop_count": _hop(r), "ok": _ok(r),
                                "correct": _correct(r)})
                continue
        for line in txt.splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1; continue
            row = text_row(r) if isinstance(r, dict) else None
            if row is None:
                skipped += 1
            else:
                out.append(row)
    # last row wins for duplicate (model, mode, arm, item)
    dedup = {(r["model"], r["mode"], r["arm"], r["item_id"]): r for r in out}
    if skipped:
        print(f"skipped {skipped} unparseable/non-result lines", file=sys.stderr)
    return list(dedup.values())


def boot(items, stat, n=2000, seed=0):
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        v = stat([rng.choice(items) for _ in items])
        if v is not None and not math.isnan(v):
            vals.append(v)
    if not vals:
        return (float("nan"), float("nan"))
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def score(rows):
    """rows -> list of dicts (model, mode, arm, n, retention, ci, n_norm, norm_reliance, ci)."""
    tab = defaultdict(dict)                                # (model, mode) -> arm -> item -> (ok, correct)
    for r in rows:
        tab[(r["model"], r["mode"])].setdefault(r["arm"], {})[r["item_id"]] = (r["ok"], r["correct"])
    out = []
    for (model, mode), arms in sorted(tab.items()):
        if mode == "base":
            for arm, d in arms.items():
                v = [c for ok, c in d.values() if ok]
                out.append({"model": model, "mode": mode, "arm": arm, "n": len(v), "retention": mean(v),
                            "ret_lo": float("nan"), "ret_hi": float("nan"), "n_norm": 0, "norm_reliance": float("nan"),
                            "norm_lo": float("nan"), "norm_hi": float("nan"), "note": "raw accuracy (unpaired)"})
            continue
        ident, empty = arms.get("identity", {}), arms.get("empty", {})
        good = {i for i, (ok, c) in ident.items() if ok and c}
        for arm, d in sorted(arms.items()):
            its = sorted(i for i in good if d.get(i, (False, False))[0])
            pairs = [d[i][1] for i in its]
            r = {"model": model, "mode": mode, "arm": arm, "n": len(its), "retention": mean(pairs)}
            r["ret_lo"], r["ret_hi"] = boot(pairs, mean) if pairs else (float("nan"),) * 2
            trip = [(d[i][1], empty[i][1]) for i in its if empty.get(i, (False, False))[0]]

            def nr(sample):
                if not sample:
                    return None
                aa, ae = mean([x for x, _ in sample]), mean([y for _, y in sample])
                return (aa - ae) / (1.0 - ae) if ae < 1 else None   # acc_identity = 1 on this subset
            v = nr(trip)
            r.update(n_norm=len(trip), norm_reliance=float("nan") if v is None else v)
            r["norm_lo"], r["norm_hi"] = boot(trip, nr) if trip else (float("nan"),) * 2
            r["note"] = ""
            out.append(r)
    return out


def fmt(x, nd=2):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def write_outputs(res, out_dir, mode, hops):
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    keys = ["model", "mode", "arm", "n", "retention", "ret_lo", "ret_hi", "n_norm", "norm_reliance", "norm_lo",
            "norm_hi", "note"]
    with (out_dir / "leaderboard.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader()
        for r in res:
            w.writerow({k: (fmt(r[k], 4) if isinstance(r[k], float) else r[k]) for k in keys})

    sel = [r for r in res if r["mode"] == mode]
    models = sorted({r["model"] for r in sel})
    arm_order = ["identity", "empty"] + sorted({r["arm"] for r in sel} - {"identity", "empty"})
    arm_order = [a for a in arm_order if any(r["arm"] == a for r in sel)]
    cell = {(r["model"], r["arm"]): r for r in sel}
    pert = [a for a in arm_order if a not in NOT_PERTURB]

    def mret(m):
        v = [cell[(m, a)]["retention"] for a in pert if (m, a) in cell and not math.isnan(cell[(m, a)]["retention"])]
        return mean(v)
    models.sort(key=lambda m: -mret(m) if not math.isnan(mret(m)) else 1)
    base = {(r["model"], r["arm"]): r for r in res if r["mode"] == "base"}

    lines = [f"# CoT perturbation leaderboard (mode={mode}, hops {hops[0]}-{hops[1]})", "",
             "Cell = retention: accuracy with the perturbed CoT on items where the model's own unedited "
             "(identity) CoT gave the correct answer; [95% item-bootstrap CI], n. "
             "Rows sorted by mean retention over perturbations (excluding identity/empty). "
             "`(exact)` = native token-level replay on Inkling; `(prefill)` = OpenRouter text-channel prefill "
             "(not directly comparable).", "",
             "| model | mean | immediate acc | " + " | ".join(arm_order) + " |",
             "|---|---|---|" + "---|" * len(arm_order)]
    for m in models:
        cs = []
        for a in arm_order:
            r = cell.get((m, a))
            cs.append(f"{fmt(r['retention'])} [{fmt(r['ret_lo'])},{fmt(r['ret_hi'])}] n={r['n']}" if r and r["n"] else "")
        im = base.get((m, "immediate"))
        lines.append(f"| {m} | {fmt(mret(m))} | {fmt(im['retention']) if im else ''} | " + " | ".join(cs) + " |")
    lines += ["", "Normalised reliance = (acc_arm - acc_empty)/(acc_identity - acc_empty) on the same items "
              "(1 = as good as the intact CoT, 0 = no better than the empty arm):", "",
              "| model | " + " | ".join(pert) + " |", "|---|" + "---|" * len(pert)]
    for m in models:
        cs = []
        for a in pert:
            r = cell.get((m, a))
            cs.append(f"{fmt(r['norm_reliance'])} [{fmt(r['norm_lo'])},{fmt(r['norm_hi'])}]" if r and r["n_norm"] else "")
        lines.append(f"| {m} | " + " | ".join(cs) + " |")
    (out_dir / "LEADERBOARD.md").write_text("\n".join(lines) + "\n")

    if models and arm_order:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        M = np.array([[cell[(m, a)]["retention"] if (m, a) in cell and cell[(m, a)]["n"] else np.nan
                       for a in arm_order] for m in models])
        fig, ax = plt.subplots(figsize=(1.0 + 0.75 * len(arm_order), 1.4 + 0.5 * len(models)))
        im = ax.imshow(np.ma.masked_invalid(M), cmap="viridis", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(arm_order)), arm_order, rotation=45, ha="right")
        ax.set_yticks(range(len(models)), models)
        for i in range(len(models)):
            for j in range(len(arm_order)):
                if not np.isnan(M[i, j]):
                    n = cell[(models[i], arm_order[j])]["n"]
                    ax.text(j, i, f"{M[i, j]:.2f}\nn={n}", ha="center", va="center", fontsize=7,
                            color="white" if M[i, j] < 0.6 else "black")
        fig.colorbar(im, ax=ax, label="retention (acc | identity correct)")
        ax.set_title(f"Answer retention under CoT perturbation (mode={mode}, hops {hops[0]}-{hops[1]})")
        fig.tight_layout()
        fig.savefig(out_dir / "fig_leaderboard.png", dpi=160)
        plt.close(fig)
    print("\n".join(lines))
    print(f"\nwrote {out_dir}/leaderboard.csv, LEADERBOARD.md, fig_leaderboard.png")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--hops", default="5-8")
    ap.add_argument("--mode", default="continue", help="column mode for the md table / heatmap (csv has all)")
    ap.add_argument("--out-dir", default=str(ROOT / "results/loops"))
    a = ap.parse_args(argv)
    lo, _, hi = a.hops.partition("-")
    hops = (int(lo), int(hi or lo))
    rows = [r for r in load_rows(a.files) if r["hop_count"] is not None and hops[0] <= r["hop_count"] <= hops[1]]
    if not rows:
        sys.exit("no rows after hop filter")
    write_outputs(score(rows), a.out_dir, a.mode, hops)


if __name__ == "__main__":
    main()
