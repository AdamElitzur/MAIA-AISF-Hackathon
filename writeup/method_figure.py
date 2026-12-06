"""Render a data-free schematic of the three hackathon methods."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch


NAVY = "#18324B"
INK = "#253746"
TEAL = "#007C78"
TEAL_LIGHT = "#D7F0EC"
ORANGE = "#C85D20"
ORANGE_LIGHT = "#FBE4D6"
BLUE = "#3769A6"
BLUE_LIGHT = "#E3ECF8"
GRAY = "#657581"
PALE = "#F4F7F9"
WHITE = "#FFFFFF"


def box(ax, xy, wh, text, *, face=WHITE, edge=NAVY, color=INK,
        fontsize=11, weight="normal", radius=0.08, lw=1.5, z=2):
    x, y = xy
    w, h = wh
    patch = FancyBboxPatch((x, y), w, h,
                           boxstyle=f"round,pad=0.02,rounding_size={radius}",
                           linewidth=lw, edgecolor=edge, facecolor=face, zorder=z)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            color=color, fontsize=fontsize, weight=weight, linespacing=1.2,
            zorder=z + 1)


def arrow(ax, start, end, *, color=GRAY, lw=1.7, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style,
                                 connectionstyle=f"arc3,rad={rad}",
                                 mutation_scale=13, linewidth=lw,
                                 color=color, zorder=1))


def panel(ax, x, title, subtitle):
    ax.add_patch(FancyBboxPatch((x, 0.14), 3.75, 5.78,
                                boxstyle="round,pad=0.025,rounding_size=0.13",
                                linewidth=1.2, edgecolor="#D7E0E6",
                                facecolor=WHITE, zorder=0))
    ax.text(x + 0.22, 5.38, title, color=NAVY, fontsize=17, weight="bold",
            ha="left", va="center")
    ax.text(x + 0.22, 5.00, subtitle, color=GRAY, fontsize=10.2,
            ha="left", va="center")


def make_figure():
    fig = plt.figure(figsize=(16, 9), facecolor=PALE)
    ax = fig.add_axes([0.025, 0.035, 0.95, 0.93])
    ax.set_xlim(0, 12.25)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    ax.text(0.25, 6.52, "Three controlled interventions on model reasoning",
            fontsize=24, weight="bold", color=NAVY, ha="left", va="center")
    ax.text(0.27, 6.15, "METHODS OVERVIEW · paired items · fixed model · schematic only",
            fontsize=11, weight="bold", color=GRAY, ha="left", va="center",
            fontfamily="DejaVu Sans")

    panel(ax, 0.10, "Trace edits", "Same selected positions, different edit")
    panel(ax, 4.25, "Intermediate branch", "Shared history, matched continuation budget")
    panel(ax, 8.40, "Internal passes", "Vary compute while holding the task fixed")

    # Panel 1: one selected index set feeds deletion and one-for-one substitution.
    ax.text(0.36, 4.34, "Original trace", color=GRAY, fontsize=10, weight="bold")
    tokens = [("we", None, 0.48), ("follow", None, 0.59), ("[node]", TEAL, 0.69),
              ("then", None, 0.48), ("answer", None, 0.57)]
    xpos = 0.35
    for label, selected, w in tokens:
        box(ax, (xpos, 3.77), (w, 0.43), label,
            face=TEAL_LIGHT if selected else PALE,
            edge=TEAL if selected else "#D7E0E6", color=TEAL if selected else INK,
            fontsize=9.7, weight="bold" if selected else "normal", radius=0.05, lw=1.2)
        xpos += w + 0.08
    box(ax, (0.38, 2.77), (1.42, 0.52), "Delete selected", face=BLUE_LIGHT,
        edge=BLUE, color=BLUE, fontsize=10.2, weight="bold")
    box(ax, (2.08, 2.77), (1.49, 0.52), "Substitute 1:1", face=ORANGE_LIGHT,
        edge=ORANGE, color=ORANGE, fontsize=10.2, weight="bold")
    arrow(ax, (1.72, 3.73), (1.12, 3.34), color=BLUE)
    arrow(ax, (1.72, 3.73), (2.77, 3.34), color=ORANGE)
    box(ax, (0.38, 1.92), (1.42, 0.45), "we follow then answer", face=BLUE_LIGHT,
        edge=BLUE, color=INK, fontsize=9.1)
    box(ax, (2.08, 1.92), (1.49, 0.45), "we follow _ then answer", face=ORANGE_LIGHT,
        edge=ORANGE, color=INK, fontsize=9.1)
    ax.text(0.39, 1.42, "Same index set  ·  content removed or", fontsize=9.4, color=GRAY)
    ax.text(0.39, 1.20, "one-for-one placeholder", fontsize=9.4, color=GRAY)

    # Panel 2: compact vertical split keeps every branch inside its panel.
    box(ax, (4.58, 3.86), (1.27, 0.50), "Shared prefix", face=BLUE_LIGHT,
        edge=BLUE, color=NAVY, fontsize=10.2, weight="bold")
    box(ax, (6.10, 3.86), (0.92, 0.50), "Anchor", face=TEAL_LIGHT,
        edge=TEAL, color=TEAL, fontsize=10.2, weight="bold")
    arrow(ax, (5.88, 4.11), (6.06, 4.11), color=GRAY)
    box(ax, (5.03, 2.96), (1.20, 0.48), "True node", face=TEAL_LIGHT,
        edge=TEAL, color=TEAL, fontsize=9.5, weight="bold")
    box(ax, (6.48, 2.96), (1.20, 0.48), "False node", face=ORANGE_LIGHT,
        edge=ORANGE, color=ORANGE, fontsize=9.5, weight="bold")
    arrow(ax, (6.30, 3.82), (5.66, 3.48), color=TEAL)
    arrow(ax, (6.78, 3.82), (7.08, 3.48), color=ORANGE)
    box(ax, (4.57, 2.07), (1.55, 0.62), "True readout\n(equal budget)", face=TEAL_LIGHT,
        edge=TEAL, color=NAVY, fontsize=9.7, weight="bold")
    box(ax, (6.28, 2.07), (1.55, 0.62), "False readout\n(equal budget)", face=ORANGE_LIGHT,
        edge=ORANGE, color=NAVY, fontsize=9.7, weight="bold")
    arrow(ax, (5.63, 2.92), (5.35, 2.73), color=TEAL)
    arrow(ax, (7.08, 2.92), (7.05, 2.73), color=ORANGE)
    ax.text(4.58, 1.45, "Prefix before the anchor stays unchanged.",
            color=GRAY, fontsize=9.2)

    # Panel 3: two independent branches from the same input to one readout.
    box(ax, (9.18, 4.05), (2.52, 0.54), "Same input", face=BLUE_LIGHT,
        edge=BLUE, color=NAVY, fontsize=10.5, weight="bold")
    ax.text(8.78, 3.36, "1 pass", ha="left", va="center", color=TEAL,
            fontsize=10.2, weight="bold")
    box(ax, (10.12, 3.12), (1.30, 0.44), "Model", face=TEAL_LIGHT,
        edge=TEAL, color=TEAL, fontsize=10.2, weight="bold")
    arrow(ax, (10.02, 4.03), (10.43, 3.59), color=TEAL, rad=-0.12)
    ax.text(8.78, 2.42, "3 passes", ha="left", va="center", color=ORANGE,
            fontsize=10.2, weight="bold")
    for idx, x in enumerate((9.77, 10.42, 11.07), start=1):
        box(ax, (x, 2.18), (0.48, 0.46), str(idx), face=ORANGE_LIGHT,
            edge=ORANGE, color=ORANGE, fontsize=10, weight="bold", radius=0.05, lw=1.3)
        if idx < 3:
            arrow(ax, (x + 0.48, 2.45), (x + 0.54, 2.45), color=ORANGE, lw=1.3)
    arrow(ax, (11.20, 4.03), (10.01, 2.67), color=ORANGE, rad=0.12)
    box(ax, (9.22, 1.05), (2.62, 0.52), "Fixed answer readout", face=PALE,
        edge="#B9C7D0", color=NAVY, fontsize=10, weight="bold")
    arrow(ax, (10.22, 3.08), (9.82, 1.59), color=TEAL, rad=0.16)
    arrow(ax, (11.31, 2.14), (11.23, 1.59), color=ORANGE)
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path,
                        help="directory for methods_overview.png and .svg")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fig = make_figure()
    for suffix in ("png", "svg"):
        fig.savefig(args.out / f"methods_overview.{suffix}", dpi=180,
                    facecolor=fig.get_facecolor(), bbox_inches=None)
    plt.close(fig)
    print(f"wrote {args.out / 'methods_overview.png'}")
    print(f"wrote {args.out / 'methods_overview.svg'}")


if __name__ == "__main__":
    main()
