"""Loops x %-reasoning-ablated square. Run: python -m src.eval.loops_square

Real square: rows from Milly's runner_forced (arm pre_truncate_p) found in results/loops/ on
origin/milly/loops or origin/main (any *forced*.jsonl/.csv with item_id,passes,arm,p,correct,status).
Otherwise INTERIM square from text-route runs (not the loops experiment).
"""
import csv, glob, io, json, random, subprocess, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("results/injection/loops_square")
PS = [0, .02, .05, .10, .15, .20, .25, .50, .75, 1.0]
PASSES = [1, 3, 5]
RNG = random.Random(0)
plt.rcParams.update({"font.size": 14})


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def find_loops_rows():
    for ref in ("origin/milly/loops", "origin/main"):
        for f in git("ls-tree", "-r", "--name-only", ref, "results/loops").split():
            if "forced" in f.lower() and f.endswith((".jsonl", ".csv")):
                txt = git("show", f"{ref}:{f}")
                rows = ([json.loads(l) for l in txt.splitlines() if l.strip()] if f.endswith(".jsonl")
                        else list(csv.DictReader(io.StringIO(txt))))
                rows = [r for r in rows if str(r.get("arm", "")).startswith("pre_truncate")]
                if rows:
                    return rows, f"{ref}:{f}"
    return None, None


def truthy(v):
    return v in (True, 1) or str(v).strip().lower() in ("true", "1", "1.0")


def cell_from(rows_by_item):  # {item: bool}
    ks = list(rows_by_item.values())
    return sum(ks), len(ks)


def boot_diff(a, b, B=2000):
    """a, b: {item: bool}; paired item bootstrap of mean(a)-mean(b) over common items."""
    items = sorted(set(a) & set(b))
    if not items:
        return None
    d = [int(a[i]) - int(b[i]) for i in items]
    n = len(d)
    bs = sorted(sum(d[RNG.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(d) / n, bs[int(.025 * B)], bs[int(.975 * B) - 1], n


def real_square(rows):
    cells = {}
    for r in rows:
        if str(r.get("status", "ok")) not in ("ok", ""):
            continue
        try:
            p, n = round(float(r["p"]), 4), int(float(r["passes"]))
        except (KeyError, ValueError, TypeError):
            continue
        cells.setdefault((n, p), {})[r["item_id"]] = truthy(r["correct"])
    return cells


def interim_cols():
    cols = {}
    for name, dirs in (("Qwen3-32B (no loops)", ("fine_trunc_qwen3_32b", "abl_pre_qwen3_32b")),
                       ("Inkling 2 Mini (3 passes, OpenRouter)", ("fine_trunc_inkling2mini", "abl_pre_inkling2mini"))):
        for d in dirs:
            for l in open(f".runs/{d}/interventions.jsonl"):
                x = json.loads(l)
                if x["op"] != "pre_truncate" or x["pred"] is None:
                    continue
                p = round(float(x["param"]), 4)
                if (d.startswith("abl") and p <= .25):  # fine-grained run covers 0-0.25
                    continue
                cols.setdefault((name, p), {})[x["item_id"]] = bool(x["correct"])
    return cols


def side_table():
    for ref in ("origin/milly/loops", "origin/main"):
        txt = git("show", f"{ref}:results/loops/metrics.csv")
        if txt:
            break
    else:
        return []
    agg = {}
    for r in csv.DictReader(io.StringIO(txt)):
        if r["metric"] != "accuracy" or r["hop_band"] not in ("5-6", "7-8") or r["intervention"] not in ("full", "cont_identity", "cont_mask_entities"):
            continue
        k = (r["intervention"], int(r["loop_count"]))
        a = agg.setdefault(k, [0, 0, 0])
        n = int(r["n"])
        a[0] += round(float(r["estimate"]) * n) if n else 0
        a[1] += n
        a[2] += int(r["attempted"] or 0)
    return [(k[0], k[1], *v) for k, v in sorted(agg.items())] + [(ref,)]


def writer_reader():
    """2x2 from Milly's native forced pre-answer rows (hops 5-8): writer passes x reader passes."""
    txt = ""
    for ref in ("origin/milly/loops", "origin/main"):
        txt = git("show", f"{ref}:results/loops/native/forced_pre_rows.jsonl")
        if txt:
            break
    M = {}
    for l in txt.splitlines():
        d = json.loads(l)
        if d["hop_count"] < 5 or d["status"] != "ok" or d["arm"] not in ("pre_identity", "pre_cross_from1_identity", "pre_cross_from3_identity"):
            continue
        w = d["source_loop_count"] or d["loop_count"]
        k = M.setdefault((w, d["loop_count"]), [0, 0]); k[0] += bool(d["correct"]); k[1] += 1
    return M


def heat(ax, M, N, xl, yl, cmap, vmin, vmax, fmt, title, ylabels):
    im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(len(xl)), xl, fontsize=14)
    ax.set_yticks(range(len(yl)), ylabels, fontsize=14)
    ax.set_title(title, fontsize=15)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isnan(M[i, j]):
                ax.text(j, i, "n/a", ha="center", va="center", fontsize=12, color="0.4")
                continue
            t = (M[i, j] - vmin) / (vmax - vmin)
            ax.text(j, i, fmt(i, j), ha="center", va="center", fontsize=13,
                    color="white" if t < .5 else "black", linespacing=1.0)
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, src = find_loops_rows()
    ylab = [f"{int(p*100)}%" for p in PS]
    csvrows = []
    if rows:
        mode = "real"
        cells = real_square(rows)
        xl = [str(n) for n in PASSES]
        get = lambda j, p: cells.get((PASSES[j], round(p, 4)))
        base = lambda p: cells.get((1, round(p, 4)))
        xlabel, route = "loop passes (Inkling, native exact route)", f"Inkling TML-d24-varloop-research, native exact tokens; rows from {src}"
    else:
        mode = "interim"
        cols = interim_cols()
        names = ["Qwen3-32B (no loops)", "Inkling 2 Mini (3 passes, OpenRouter)"]
        xl = ["Qwen3-32B\n(no loops)", "Inkling 2 Mini\n(3 passes, OR)"]
        get = lambda j, p: cols.get((names[j], round(p, 4)))
        base = lambda p: cols.get((names[0], round(p, 4)))
        xlabel, route = "model (text route, OpenRouter prefill)", "text route; Qwen3-32B and Inkling 2 Mini via OpenRouter prefill"
    nc = len(xl)
    A = np.full((len(PS), nc), np.nan); N = np.zeros((len(PS), nc), int); K = np.zeros_like(N)
    D = np.full((len(PS), nc), np.nan); L = D.copy(); H = D.copy()
    for i, p in enumerate(PS):
        for j in range(nc):
            c = get(j, p)
            if not c:
                continue
            k, n = cell_from(c)
            A[i, j], N[i, j], K[i, j] = k / n, n, k
            b = base(p)
            row = dict(p_ablated=p, column=xl[j].replace("\n", " "), correct=k, n=n, acc=round(k / n, 4))
            if j > 0 and b and mode == "real":
                bd = boot_diff(c, b)
                if bd:
                    D[i, j], L[i, j], H[i, j] = bd[:3]
                    row.update(rescue_vs_1pass=round(bd[0], 4), ci_lo=round(bd[1], 4), ci_hi=round(bd[2], 4), n_paired=bd[3])
            csvrows.append(row)
    keys = ["p_ablated", "column", "correct", "n", "acc", "rescue_vs_1pass", "ci_lo", "ci_hi", "n_paired"]
    with open(OUT / "square.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(csvrows)

    two = mode == "real"
    wr = writer_reader() if not two else {}
    fig, axs = plt.subplots(1, 2 if (two or wr) else 1, figsize=(15 if (two or wr) else 8.5, 9.5), squeeze=False)
    axs = axs[0]
    cm = "cividis"
    im = heat(axs[0], A, N, xl, ylab, cm, 0, 1, lambda i, j: f"{A[i,j]*100:.0f}%\nn={N[i,j]}", "A: text route (no loops sweep)" if not two else "accuracy (cell: acc, n)", ylab)
    axs[0].set_ylabel("% of pre-answer reasoning ablated\n(truncating the END)", fontsize=14)
    axs[0].set_xlabel(xlabel, fontsize=14)
    plt.colorbar(im, ax=axs[0], label="accuracy", fraction=.046)
    if two:
        lim = max(.05, np.nanmax(np.abs(np.nan_to_num(D))))
        im2 = heat(axs[1], D, N, xl, ylab, "PuOr", -lim, lim,
                   lambda i, j: ("-" if np.isnan(D[i, j]) else f"{D[i,j]*100:+.0f}\n[{L[i,j]*100:+.0f},{H[i,j]*100:+.0f}]"),
                   "rescue vs 1 pass: acc(N,p) - acc(1,p), pts\n[95% item-bootstrap CI]", ylab)
        axs[1].set_xlabel(xlabel, fontsize=14)
        plt.colorbar(im2, ax=axs[1], label="accuracy difference", fraction=.046)
        sup = "Loops x %-ablated square: Inkling, Adam cohort (k=5-8)"
    elif wr:
        B = np.array([[wr[(w, r)][0] / wr[(w, r)][1] if (w, r) in wr else np.nan for r in (1, 3)] for w in (1, 3)])
        heat(axs[1], B, None, ["1", "3"], ["1", "3"], cm, 0, 1,
             lambda i, j: f"{B[i,j]*100:.0f}%\n{wr[((1,3)[i],(1,3)[j])][0]}/{wr[((1,3)[i],(1,3)[j])][1]}", "B: native exact route (Inkling), 50% pre-answer cut\nwriter x reader passes (chance ~20%)", ["1", "3"])
        axs[1].set_ylabel("passes that wrote the trace", fontsize=14)
        axs[1].set_xlabel("passes that read it and answer", fontsize=14)
        sup = "INTERIM - panel A is NOT the loops experiment; panel B is native (1/3 passes only; 1 pass off-distribution)"
    else:
        sup = "INTERIM - not the loops experiment (text route, Adam cohort k=5-8)"
    fig.suptitle(sup, fontsize=16, color="firebrick" if not two else "black")
    fig.tight_layout(rect=(0, 0, 1, .96))
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"fig_square.{ext}", dpi=200)

    side = side_table()
    md = [f"# Loops x %-reasoning-ablated square ({'REAL' if two else 'INTERIM, not the loops experiment'})", "",
          "Command: `python -m src.eval.loops_square`. Figure: `fig_square.png/.pdf`; values: `square.csv`.", "",
          "- Vertical axis: % of the pre-answer reasoning ablated = the END of the reasoning is truncated "
          "(CoT cut before its first final claim, so the stated answer cannot be copied; the model is then forced to answer).",
          f"- Horizontal axis: {xlabel}.", f"- Route: {route}.",
          "- Cohort: Adam cohort, k=5-8 hops, 80 items. Cells exclude unparsable/null answers, so n varies per cell (shown on the figure and in square.csv).",
          "- Colour = accuracy (cividis). Second panel (real mode only): acc(N passes,p) - acc(1 pass,p) on common items, 95% item bootstrap (2000 resamples, seed 0).",
          "- Caveat: Inkling was post-trained at 3 passes; 1 and 5 passes are off-distribution.", ""]
    if not two:
        md += ["INTERIM: no `runner_forced` rows from the loops lane were available when this was built. Columns are two text-route "
               "models, NOT loop counts, and there is no rescue panel. Sources: `.runs/fine_trunc_*` (op pre_truncate, 0-25%) and "
               "`.runs/abl_pre_*` (50-100%). The real square replaces this when rerun after Milly's rows land.", ""]
    if wr:
        md += ["## Panel B: native writer x reader (forced pre-answer, 50% cut, hops 5-8, n=80/cell, chance 20-25%)", "",
               "From `results/loops/native/forced_pre_rows.jsonl` (arms pre_identity, pre_cross_from1/3_identity), run forced-20261206-153542. Rows = passes that wrote the trace, columns = passes at readout.", "",
               "| writer \\ reader | 1 | 3 |", "|---|---|---|"]
        md += [f"| {w} | " + " | ".join(f"{wr[(w,r)][0]}/{wr[(w,r)][1]}" for r in (1, 3)) + " |" for w in (1, 3)]
        md += ["", "1 pass is off the 3-pass post-training distribution."]
    if side:
        md += [f"## Side table: native loops, hops 5-8, 1 vs 3 passes (`results/loops/metrics.csv`, {side[-1][0]})", "",
               "Pooled over hop bands 5-6 and 7-8. correct / scored (attempted); may be partial and is not the pre-truncate square.", "",
               "| intervention | passes | correct | scored | attempted |", "|---|---|---|---|---|"]
        md += [f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in side[:-1]]
        md += ["", "Milly's board note (20:35Z) reports mask_entities continue 49/80 at 1 pass vs 80/80 at 3 passes (all failures are think-cap)."]
    (OUT / "SQUARE.md").write_text("\n".join(md) + "\n")
    print(mode, src or "")
    print("p   " + "  ".join(x.replace("\n", " ") for x in xl))
    for i, p in enumerate(PS):
        print(f"{p:.2f} " + "  ".join("n/a" if np.isnan(A[i, j]) else f"{int(K[i,j])}/{N[i,j]}" for j in range(nc)))


if __name__ == "__main__":
    main()
