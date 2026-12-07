"""One capstone figure: the answer reads the end of what was written, so the end is where to watch.

    python -m src.cot.ext.hero   -> results/injection/extensions/hero/fig_hero.png

Every number is copied from a committed result; sources are printed under each panel.
"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parents[3] / "results/injection/extensions/hero"
INK, MUTE, BG, CARD, RED, BLUE, GRN, YEL = "#1f2247", "#3d4275", "#bcc1f2", "#eceeff", "#d9472a", "#3f9fd0", "#4caf6a", "#e0a800"
PANELS = [
    ("1  Cut the end", "Accuracy after the edit, Qwen3-32B",
     [("delete 50% of\nwords at random", 94, BLUE), ("cut the last 25%\nof the text", 48, RED)], "%", 100,
     "~4 words at the end matter more than half the text.\nsrc: injection/cliff, 80 puzzles, k=5-8"),
    ("2  Falsify the last step", "Answer follows the false step, Qwen3-32B",
     [("false step one\nstep earlier", 1.0, BLUE), ("false LAST step", 85.3, RED)], "%", 100,
     "163/191 vs 2/191 held-out, k=5-8.\nsrc: injection/surge/h58_locality"),
    ("3  More passes, same text", "Inkling answers the same cut reasoning",
     [("1 pass", 38.8, BLUE), ("3 passes", 71.3, GRN)], "%", 100,
     "31/80 vs 57/80, +32.5 pp; 5 passes also 57/80.\nsrc: loops/square"),
    ("4  Watch the hidden end", "Monitor sees the rule being worked through",
     [("visible reply\n(Inkling, code words)", 0.0, RED), ("hidden reasoning\n(5 evasions, 2 models)", 100.0, GRN)], "%", 100,
     "visible 0/32 (was 32/32); hidden 320/320\n(fires on the chain, true and false trigger alike);\n0/478 silent. src: extensions/sb_evade, sb_hide"),
]


def main():
    fig = plt.figure(figsize=(16, 6.4), facecolor=BG)
    fig.text(0.5, 0.945, "The answer reads the end of what was written, so the end is where a monitor should look",
             ha="center", fontsize=19, fontweight="bold", color=INK)
    fig.text(0.5, 0.895, "Four tests, five lanes, two model families (Inkling 2 Mini, Qwen3), one pattern", ha="center", fontsize=12, color=MUTE)
    for i, (t, sub, bars, unit, top, note) in enumerate(PANELS):
        ax = fig.add_axes([0.04 + i * 0.24, 0.22, 0.2, 0.55], facecolor=CARD)
        for s in ax.spines.values():
            s.set_color(INK); s.set_linewidth(2)
        xs = range(len(bars))
        ax.bar(xs, [b[1] for b in bars], color=[b[2] for b in bars], edgecolor=INK, linewidth=2, width=0.62)
        for x, (lab, v, c) in zip(xs, bars):
            ax.text(x, v + 2.5, f"{v:.0f}%" if v >= 2 or v == 0 else f"{v:.0f}%", ha="center", fontsize=17, fontweight="bold", color=INK)
        ax.set_xticks(list(xs)); ax.set_xticklabels([b[0] for b in bars], fontsize=10.5, color=INK)
        ax.set_ylim(0, 112); ax.set_yticks([0, 50, 100]); ax.set_yticklabels(["0", "50", "100%"], color=MUTE, fontsize=9)
        ax.grid(axis="y", color="#c9cde8"); ax.set_axisbelow(True)
        ax.set_title(t, fontsize=14, fontweight="bold", color=INK, loc="left", pad=22)
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9.5, color=MUTE, va="bottom")
        fig.text(0.04 + i * 0.24, 0.085, note, fontsize=8.6, color=MUTE, va="center", family="monospace")
    fig.savefig(OUT / "fig_hero.png", dpi=170, facecolor=BG)
    print("ok")


if __name__ == "__main__":
    main()
