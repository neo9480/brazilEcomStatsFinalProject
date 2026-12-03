"""Shared figure style: dark navy background, white type, no black ink."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG = "#0E2A47"  # slide / figure background
PANEL = "#17395F"  # plot area
INK = "#FFFFFF"  # all text
MUTED = "#B9CBE0"  # secondary text, ticks
GRID = "#2C527D"
ACCENT = ["#7FB3D5", "#F4B860", "#7FD1AE", "#E8767C", "#C9A6E8", "#8FD9E8"]
HI = "#F4B860"  # highlight


def apply():
    """Set shared Matplotlib colors, typography and export defaults."""
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "savefig.facecolor": BG,
            "axes.facecolor": PANEL,
            "axes.edgecolor": GRID,
            "axes.linewidth": 0.8,
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "text.color": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.alpha": 0.7,
            "axes.grid": True,
            "axes.axisbelow": True,
            "font.family": "serif",
            "font.serif": ["Liberation Serif", "DejaVu Serif"],
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "legend.facecolor": PANEL,
            "legend.edgecolor": GRID,
            "legend.labelcolor": INK,
            "legend.framealpha": 0.9,
            "figure.dpi": 150,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.25,
        }
    )


def finish(fig, path):
    """Apply final axis styling, save a figure and close it."""
    for ax in fig.axes:
        for s in ("top", "right"):
            if s in ax.spines:
                ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            if s in ax.spines:
                ax.spines[s].set_color(GRID)
    fig.savefig(path)
    plt.close(fig)
    print("  figure ->", path)
