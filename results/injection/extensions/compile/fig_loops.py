"""fig_loops: reader passes x % reasoning cut (Inkling). Data: ../loopsurface/{surface,paired}.csv (owner: Milly)."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(H, "..", "loopsurface")
INK = "#f47230"
SHADE = {1: "#c9c9c9", 3: INK, 5: "#6b6b6b"}  # reader passes; 3 = Inkling default
STY = {1: "-", 3: "-", 5: "--"}

surf = [r for r in csv.DictReader(open(os.path.join(D, "surface.csv"))) if r["cut_p"]]
pair = list(csv.DictReader(open(os.path.join(D, "paired.csv"))))

fig = plt.figure(figsize=(13, 8.6))
gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1], hspace=0.38, wspace=0.12)
axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
arms = [("sq_truncate", "Tail truncation (keep the first part of the trace)"),
        ("sq_delete", "Random deletion of words")]
for ax, (arm, ttl) in zip(axes, arms):
    for rp in (1, 3, 5):
        rows = sorted([r for r in surf if r["arm"] == arm and int(r["reader_passes"]) == rp],
                      key=lambda r: float(r["cut_p"]))
        x = [100 * float(r["cut_p"]) for r in rows]
        y = [float(r["acc"]) for r in rows]
        lo = [float(r["lo"]) for r in rows]; hi = [float(r["hi"]) for r in rows]
        ax.fill_between(x, lo, hi, color=SHADE[rp], alpha=0.18, lw=0)
        ax.plot(x, y, STY[rp], color=SHADE[rp], marker="o", ms=4, lw=2,
                label=f"{rp} reader pass{'es' if rp > 1 else ''} (n=80 each point)")
    ax.axhline(0.25, color="k", ls=":", lw=1)
    ax.text(101, 0.255, "chance 25%", ha="right", va="bottom", fontsize=8)
    ax.set_title(ttl, fontsize=10.5)
    ax.set_xlabel("% of the trace cut (on top of the cut before the first answer claim)")
    ax.set_ylim(0, 1); ax.set_xlim(-2, 102)
    ax.grid(alpha=0.25)
axes[0].set_ylabel("Accuracy, one forced letter (Inkling)")
axes[1].set_yticklabels([])
axes[0].legend(loc="upper right", fontsize=8.5, frameon=False)

# paired panel
axp = fig.add_subplot(gs[1, :])
cuts = [0.0, 0.25, 0.5, 1.0]
groups = [("sq_truncate", "3 vs 1 passes", "truncate: 3 vs 1", INK, "o"),
          ("sq_delete", "3 vs 1 passes", "delete: 3 vs 1", INK, "s"),
          ("sq_truncate", "5 vs 3 passes", "truncate: 5 vs 3", "#6b6b6b", "o"),
          ("sq_delete", "5 vs 3 passes", "delete: 5 vs 3", "#6b6b6b", "s")]
off = [-0.21, -0.07, 0.07, 0.21]
for (arm, con, lab, col, mk), o in zip(groups, off):
    xs, ys, el, eh = [], [], [], []
    for i, c in enumerate(cuts):
        r = [r for r in pair if r["arm"] == arm and r["contrast"] == con and abs(float(r["cut_p"]) - c) < 1e-9][0]
        d, l, h = float(r["diff"]), float(r["lo"]), float(r["hi"])
        xs.append(i + o); ys.append(d); el.append(d - l); eh.append(h - d)
    axp.errorbar(xs, ys, yerr=[el, eh], fmt=mk, color=col, mfc=col if arm == "sq_truncate" else "white",
                 capsize=3, lw=1.5, label=lab)
axp.axhline(0, color="k", lw=1)
axp.set_xticks(range(len(cuts)))
axp.set_xticklabels([f"{int(100*c)}% cut" for c in cuts])
axp.set_ylabel("Paired difference in accuracy\n(item bootstrap 95%, n=80)")
axp.set_title("Three passes beat one by about 0.2 to 0.3 until the trace is cut away; five vs three: no detectable change",
              fontsize=10.5)
axp.legend(ncol=4, fontsize=8.5, frameon=False, loc="upper right")
axp.grid(alpha=0.25)

fig.suptitle("More reader passes help only while reasoning is left; five passes add nothing over three",
             fontsize=13, fontweight="bold", y=0.985)
fig.text(0.01, 0.005,
         "Inkling varloop, native exact tokens, temperature 0, hops 5-8, 80 items, one forced letter. Trace written with 3 passes; reader passes vary. "
         "'0% cut' is NOT full reasoning:\nit is the trace cut before its first answer claim (median 29% into the trace; exactcut: pre-answer cut median 0.28 at 3 passes, range 0.05-0.79), "
         "so even 0% leaves only the early part. Data: Milly (loops lane), loopsurface/.\nBands and error bars: Wilson 95% (lines), item bootstrap (paired panel). "
         "Source: results/injection/extensions/loopsurface/{surface,paired}.csv.",
         fontsize=7.6, va="bottom", ha="left")
fig.subplots_adjust(left=0.07, right=0.98, top=0.92, bottom=0.12)
fig.savefig(os.path.join(H, "fig_loops.png"), dpi=150)
