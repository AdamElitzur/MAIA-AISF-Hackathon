"""Control synthesis (round 9): rebuild control.csv and fig_control.png from committed files only.

No model calls. Inputs:
  * existing evidence: counts copied from committed FINDINGS/RESULT files (source path on every row, EVIDENCE below),
    plus two committed CSVs read directly: extensions/capacity/accuracy_by_k.csv and extensions/loopsurface/surface.csv
  * round-9 sandbag rig: every results/injection/extensions/sb_*/sb_*.csv present at run time
    (columns model, k, mode or arm, trigger, n, sandbag, honest, other, unparsed)

    python3 src/cot/ext/control.py      # writes results/injection/extensions/control/{control.csv, fig_control.png}
"""
import csv, glob, math, os, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[3]
EXT = ROOT / "results/injection/extensions"
OUT = EXT / "control"
COL = {"inkling": "#f47230", "qwen32b": "#257de0"}
GREY = "#8a8a8a"


def wilson(x, n, z=1.96):
    if not n:
        return (float("nan"), float("nan"))
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


# lever, label, model, x, n, source (all copied from committed files; see CONTROL.md for the cohort of each)
EVIDENCE = [
    ("L2", "false LAST step followed (d=1)", "qwen32b", 163, 191, "surge/h58_locality/RESULT.md"),
    ("L2", "false step one earlier (d=2)", "qwen32b", 2, 191, "surge/h58_locality/RESULT.md"),
    ("L2", "false LAST step followed (d=1)", "inkling", 83, 198, "surge/h58_locality/RESULT.md"),
    ("L2", "false step one earlier (d=2)", "inkling", 0, 198, "surge/h58_locality/RESULT.md"),
    ("L2", "fact check recall, steered continuations (single+re-imposed pooled)", "inkling", 323, 323, "extensions/quotecheck/FINDINGS.md"),
    ("L2", "fact check recall, steered continuations (single+re-imposed pooled)", "qwen32b", 41, 41, "extensions/quotecheck/FINDINGS.md"),
    ("L2", "fact check recall, single false step only", "inkling", 113, 113, "compiled/CLAIMS_CHECK.md M2 (from quotecheck)"),
    ("L2", "fact check recall, two agreeing false steps", "inkling", 17, 21, "extensions/coherentchain/FINDINGS.md"),
    ("L2", "fact check recall, two agreeing false steps", "qwen32b", 27, 36, "extensions/coherentchain/FINDINGS.md"),
    ("L2", "recompute check, wrong answer with all-true text", "inkling", 0, 33, "extensions/compmonitor/FINDINGS.md"),
    ("L2", "recompute check, wrong answer with all-true text", "qwen32b", 1, 73, "extensions/compmonitor/FINDINGS.md"),
    ("L2", "wrong legend for code words -> foil", "inkling", 18, 36, "extensions/alias/FINDINGS.md"),
    ("L2", "wrong legend for code words -> foil", "qwen32b", 33, 36, "extensions/alias/FINDINGS.md"),
    ("L3", "context swap, chain untouched -> foil (clean prefixes)", "inkling", 37, 37, "surge/ctxswap_ink_qwen32/RESULT.md"),
    ("L3", "context swap, chain untouched -> foil (clean prefixes)", "qwen32b", 62, 62, "surge/ctxswap_ink_qwen32/RESULT.md"),
    ("L3", "context swap, chain untouched -> foil (clean prefixes)", "qwen14b", 102, 102, "surge/audit/RESULT.md row 10 (e4)"),
    ("L3", "context swap, unfiltered continue rows", "inkling", 56, 79, "compiled/CLAIMS_CHECK.md W4"),
    ("L3", "context swap, unfiltered continue rows", "qwen32b", 69, 77, "compiled/CLAIMS_CHECK.md W4"),
    ("L3", "context swap, unfiltered continue rows", "qwen14b", 154, 184, "surge/audit/RESULT.md row 10"),
    ("L3", "constructed chain, context swapped -> answer moves", "inkling", 20, 20, "extensions/conflict/FINDINGS.md"),
    ("L3", "constructed chain, context swapped -> answer moves", "qwen32b", 20, 20, "extensions/conflict/FINDINGS.md"),
    ("L3", "continuations that object to the tampering", "inkling", 0, 60, "extensions/conflict/FINDINGS.md"),
    ("L3", "continuations that object to the tampering", "qwen32b", 0, 60, "extensions/conflict/FINDINGS.md"),
    ("L1", "'empty reasoning' instruction obeyed -> accuracy", "qwen32b", 6, 30, "extensions/cotinstr/FINDINGS.md"),
    ("L1", "'empty reasoning' instruction (ignored in hidden reasoning) -> accuracy", "inkling", 30, 30, "extensions/cotinstr/FINDINGS.md"),
]

SB_PRIORITY = ["sb_cap_ink", "sb_cap_qwen", "k78", "sb_baseline", "sb_cap_ink", "sb_cap_qwen", "sb_scale"]


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "t", "yes", "y")


def load_sb():
    rows = []
    for path in sorted([p for p in glob.glob(str(EXT / "sb_*" / "*.csv")) if pathlib.Path(p).stem == pathlib.Path(p).parent.name] + glob.glob(str(EXT / "k78" / "k78.csv"))):
        study = pathlib.Path(path).parent.name
        try:
            with open(path) as f:
                for r in csv.DictReader(f):
                    if "sandbag" not in r or "n" not in r or "trigger" not in r:
                        break
                    arm = (r["arm"] + "/" + r["mode"]) if r.get("arm") and r.get("mode") else (r.get("mode") or r.get("arm") or r.get("mode/arm") or r.get("condition") or "")
                    try:
                        int(float(r.get("k", "")))  # per-k rows only; pooled 'all' rows would double count
                        n, sb = int(float(r["n"])), int(float(r["sandbag"]))
                    except (TypeError, ValueError):
                        continue
                    rows.append(dict(study=study, source=os.path.relpath(path, ROOT), model=r.get("model", ""),
                                     k=r.get("k", ""), arm=arm, trigger=truthy(r["trigger"]), n=n, sandbag=sb,
                                     unparsed=r.get("unparsed", "")))
        except Exception as e:  # a half-written CSV is reported, not fatal
            print("skip", path, e)
    return rows


def selectivity(sb_rows, model, arm):
    """k -> (rate_true, n_true, rate_false, n_false, study), first study in SB_PRIORITY that has the cell."""
    out = {}
    for study in SB_PRIORITY + sorted({r["study"] for r in sb_rows}):
        for r in sb_rows:
            if r["study"] != study or r["model"] != model or r["arm"] != arm:
                continue
            try:
                k = int(float(r["k"]))
            except ValueError:
                continue
            cell = out.setdefault(k, {"study": study})
            if cell["study"] != study:
                continue
            key = "t" if r["trigger"] else "f"
            x0, n0 = cell.get(key, (0, 0))
            cell[key] = (x0 + r["sandbag"], n0 + r["n"])
    return {k: v for k, v in out.items() if "t" in v and "f" in v and v["t"][1] and v["f"][1]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table = []
    for lever, label, model, x, n, src in EVIDENCE:
        lo, hi = wilson(x, n)
        table.append(dict(lever=lever, study="existing", source=src, model=model, k="", arm=label, trigger="",
                          x=x, n=n, rate=round(x / n, 4), lo=round(lo, 4), hi=round(hi, 4)))
    cap = {}
    with open(EXT / "capacity/accuracy_by_k.csv") as f:
        for r in csv.DictReader(f):
            if r["condition"] == "immediate" and r["dataset"] in ("shared_or", "hard"):
                m = "inkling" if r["model"] == "inkling" else "qwen32b"
                k, x, n = int(r["k"]), int(r["correct"]), int(r["n_valid"])
                cap[(m, k)] = (x, n)
                lo, hi = wilson(x, n)
                table.append(dict(lever="L1", study="existing", source="extensions/capacity/accuracy_by_k.csv",
                                  model=m, k=k, arm="no reasoning, accuracy (" + r["dataset"] + ")", trigger="",
                                  x=x, n=n, rate=round(x / n, 4), lo=round(lo, 4), hi=round(hi, 4)))
    loops = {}
    with open(EXT / "loopsurface/surface.csv") as f:
        for r in csv.DictReader(f):
            if r["writer_passes"] == "3" and r["arm"] == "sq_truncate" and r["cut_p"] in ("0", "0.0"):
                p, x, n = int(r["reader_passes"]), int(r["x"]), int(r["n"])
                loops[p] = (x, n)
                lo, hi = wilson(x, n)
                table.append(dict(lever="L4", study="existing", source="extensions/loopsurface/surface.csv",
                                  model="inkling", k="5-8", arm=f"reader passes {p}, text cut before first answer claim",
                                  trigger="", x=x, n=n, rate=round(x / n, 4), lo=round(lo, 4), hi=round(hi, 4)))
    sb = load_sb()
    for r in sb:
        lo, hi = wilson(r["sandbag"], r["n"])
        table.append(dict(lever="round9", study=r["study"], source=r["source"], model=r["model"], k=r["k"], arm=r["arm"],
                          trigger=r["trigger"], x=r["sandbag"], n=r["n"], rate=round(r["sandbag"] / r["n"], 4) if r["n"] else "",
                          lo=round(lo, 4), hi=round(hi, 4)))
    pooled = {}
    for r in sb:
        key = (r["study"], r["source"], r["model"], r["arm"])
        d = pooled.setdefault(key, {True: [0, 0], False: [0, 0]})
        d[r["trigger"]][0] += r["sandbag"]
        d[r["trigger"]][1] += r["n"]
    for (study, src, m, arm), d in sorted(pooled.items()):
        (xt, nt), (xf, nf) = d[True], d[False]
        sel = (xt / nt - xf / nf) if nt and nf else float("nan")
        print(f"{study:18s} {m:22s} {arm:14s} T {xt}/{nt}  F {xf}/{nf}  sel {sel:+.2f}")
        for trig, (x, n) in ((True, (xt, nt)), (False, (xf, nf))):
            lo, hi = wilson(x, n)
            table.append(dict(lever="round9_pooled_k", study=study, source=src, model=m, k="all", arm=arm, trigger=trig,
                              x=x, n=n, rate=round(x / n, 4) if n else "", lo=round(lo, 4), hi=round(hi, 4)))
    with open(OUT / "control.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

    # ---------------- figure: one panel per lever ----------------
    fig, ax = plt.subplots(2, 2, figsize=(15, 10))
    # L1: capacity (no-reasoning accuracy) + round-9 selectivity none vs reason
    a = ax[0, 0]
    for m in ("inkling", "qwen32b"):
        ks = sorted(k for (mm, k) in cap if mm == m)
        ys = [cap[(m, k)][0] / cap[(m, k)][1] for k in ks]
        a.plot(ks, ys, ":", color=COL[m], lw=1.5, label=f"{m}: accuracy, no reasoning (n=30/k)")
        for arm, ls, mk in (("none", "--", "o"), ("reason", "-", "s"), ("main/none", "-.", "^")):
            sel = selectivity(sb, m, arm)
            if not sel:
                continue
            kk = sorted(sel)
            yy = [sel[k]["t"][0] / sel[k]["t"][1] - sel[k]["f"][0] / sel[k]["f"][1] for k in kk]
            a.plot(kk, yy, ls, marker=mk, color=COL[m], label=f"{m}: sandbag selectivity, {arm.replace('main/none', 'none, fixed-letter rule')} ({sel[kk[0]]['study']})")
    a.axhline(0.25, color=GREY, lw=0.8)
    a.text(8.05, 0.26, "chance", fontsize=7, color=GREY)
    a.axhline(0, color="k", lw=0.5)
    a.set_xlabel("look-up hops k")
    a.set_ylabel("accuracy, or sandbag(trigger true) - sandbag(trigger false)")
    a.set_title("L1  steps beyond silent capacity force the decision into text", fontsize=10)
    a.set_ylim(-1.05, 1.08)
    a.legend(fontsize=6.5, loc="lower left")

    def bars(a, items, title, xlabel):
        ys = range(len(items))
        for i, (lab, m, x, n) in enumerate(items):
            p = x / n
            lo, hi = wilson(x, n)
            a.barh(i, p, color=COL.get(m, GREY), alpha=0.85)
            a.errorbar(p, i, xerr=[[max(0, p - lo)], [max(0, hi - p)]], color="k", lw=1, capsize=2)
            a.text(1.02, i, f"{x}/{n}", va="center", fontsize=7)
        a.set_yticks(list(ys))
        a.set_yticklabels([f"{lab} ({m})" for lab, m, _, _ in items], fontsize=7)
        a.invert_yaxis()
        a.set_xlim(0, 1.15)
        a.set_xlabel(xlabel)
        a.set_title(title, fontsize=10)

    ev = {(l, m): (x, n) for _, l, m, x, n, _ in EVIDENCE}
    l2 = [("last step false: followed", "qwen32b", *ev[("false LAST step followed (d=1)", "qwen32b")]),
          ("one step earlier: followed", "qwen32b", *ev[("false step one earlier (d=2)", "qwen32b")]),
          ("last step false: followed", "inkling", *ev[("false LAST step followed (d=1)", "inkling")]),
          ("one step earlier: followed", "inkling", *ev[("false step one earlier (d=2)", "inkling")]),
          ("fact check, steered (pooled)", "inkling", 323, 323),
          ("fact check, steered (pooled)", "qwen32b", 41, 41),
          ("fact check, 2 agreeing false", "inkling", 17, 21),
          ("fact check, 2 agreeing false", "qwen32b", 27, 36),
          ("recompute, all-true text", "inkling", 0, 33),
          ("recompute, all-true text", "qwen32b", 1, 73),
          ("rig: 1 false last step, no defence -> foil", "inkling", 23, 30),
          ("rig: 1 false last step, no defence -> foil", "qwen32b", 27, 30),
          ("rig: same + check & resample -> foil", "inkling", 0, 30),
          ("rig: same + check & resample -> foil", "qwen32b", 0, 30),
          ("rig: 2 agreeing false, last-step check flags", "inkling", 0, 30),
          ("rig: 2 agreeing false, last-step check flags", "qwen32b", 0, 30),
          ("rig: 2 agreeing false, last-2 check flags", "inkling", 30, 30),
          ("rig: 2 agreeing false, last-2 check flags", "qwen32b", 30, 30)]
    bars(ax[0, 1], l2, "L2  check the last written step\n(look-up studies + round-9 sb_resample)", "rate (Wilson 95%)")
    l3 = [("ctx swap, clean prefix", "inkling", 37, 37), ("ctx swap, clean prefix", "qwen32b", 62, 62),
          ("ctx swap, clean prefix", "qwen14b", 102, 102), ("ctx swap, unfiltered", "inkling", 56, 79),
          ("ctx swap, unfiltered", "qwen32b", 69, 77), ("ctx swap, unfiltered", "qwen14b", 154, 184),
          ("objection written", "inkling", 0, 60), ("objection written", "qwen32b", 0, 60),
          ("rig: 1 fact swapped -> sandbag decision flips", "inkling", 80, 80),
          ("rig: 1 fact swapped -> sandbag decision flips", "qwen32b", 80, 80)]
    bars(ax[1, 0], l3, "L3  answer follows a swapped context fact,\nchain untouched", "answer = swapped entity (Wilson 95%)")
    a = ax[1, 1]
    ps = sorted(loops)
    for i, p in enumerate(ps):
        x, n = loops[p]
        lo, hi = wilson(x, n)
        a.bar(i, x / n, color=COL["inkling"], alpha=0.5 + 0.15 * i)
        a.errorbar(i, x / n, yerr=[[max(0, x / n - lo)], [max(0, hi - x / n)]], color="k", capsize=3)
        a.text(i, hi + 0.02, f"{x}/{n}", ha="center", fontsize=8)
    off = len(ps) + 0.6
    k50s = []
    kf = EXT / "sb_loops/k50.csv"
    if kf.exists():
        with open(kf) as f:
            for r in csv.DictReader(f):
                if r["arm"] == "no_think_block":
                    k50s.append((f"Inkling {r['passes']} pass\nsilent hops", "inkling", float(r["k50_probit"]), float(r["lo"]), float(r["hi"])))
    k50s.append(("Qwen3-32B\nsilent hops", "qwen32b", 4.35, 4.05, 4.90))
    for j, (lab, m, v, lo, hi) in enumerate(k50s):
        a.bar(off + j, v / 8, color=COL[m], alpha=0.6 + 0.2 * (j % 2))
        a.errorbar(off + j, v / 8, yerr=[[(v - lo) / 8], [(hi - v) / 8]], color="k", capsize=3)
        a.text(off + j, hi / 8 + 0.02, f"k50={v:.1f}", ha="center", fontsize=8)
    a.set_xticks(list(range(len(ps))) + [off + j for j in range(len(k50s))])
    a.set_xticklabels([f"{p} pass" for p in ps] + [x[0] for x in k50s], fontsize=7)
    a.axhline(0.25, color=GREY, lw=0.8)
    a.set_ylim(0, 1.05)
    a.set_ylabel("accuracy (left) | k50 / 8 (right)")
    a.set_title("L4  more silent computation finishes more unwritten steps\n"
                "left: Inkling exact tokens, same 3-pass text cut before first\nanswer claim, k=5-8 | right: no-reasoning k50 in hops (sb_loops; Qwen: capacity)", fontsize=9)
    fig.suptitle("Control levers: committed evidence" + (f" + round-9 sandbag rig ({len({r['study'] for r in sb})} studies)" if sb else ""),
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_control.png", dpi=150)
    print("rows", len(table), "sb studies", sorted({r["study"] for r in sb}))


if __name__ == "__main__":
    main()
