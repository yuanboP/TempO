"""One style for every figure in the paper, so they read as one system.

The old figures were each styled where they were written: five different greys,
three font sizes, boxed legends, a full frame on some and none on others, and a
rainbow where the data was ordinal. This module is the single place those
decisions live.

Colour follows the job the category does, not its rank:

  efficient   blue    the outcome we want
  cost gap    orange  the focal category -- the thing the paper is about
  incorrect   grey    a different failure, deliberately recessive

Two chromatic hues plus a neutral rather than three hues: the pair clears the
colour-vision gates with room to spare (CVD dE 24.7, normal-vision 33.6 against
the light surface), and a third hue would have put two warm slots side by side.
Every categorical fill is also direct-labelled, so identity never rests on
colour alone.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# -- palette ------------------------------------------------------------------
BLUE   = "#2a78d6"      # PASS(efficient)
ORANGE = "#eb6834"      # FAIL(cost-gap)
GREY   = "#8d9196"      # FAIL(correctness); neutral, 3.0:1 on white
INK    = "#16181a"      # primary text
INK2   = "#5b5f63"      # secondary text
RULE   = "#c9ccce"      # axes and rules
GRID   = "#e6e8ea"      # grid lines

VERDICT = {"PASS(efficient)": BLUE, "FAIL(regressed)": ORANGE,
           "FAIL(correctness)": GREY}
VERDICT_LABEL = {"PASS(efficient)": "efficient",
                 "FAIL(regressed)": "cost gap",
                 "FAIL(correctness)": "incorrect"}

# Papers printed from this set are one column 3.35in wide, two columns 7.0in.
COL, FULL = 3.35, 7.0


def apply():
    """Recessive chrome, thin marks, no boxes. Call once per figure script."""
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,          # embed as TrueType, not Type 3
        "ps.fonttype": 42,
        "font.size": 8,
        "axes.titlesize": 8.5,
        "axes.labelsize": 8,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": RULE,
        "axes.linewidth": 0.6,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 2.5,
        "ytick.major.size": 2.5,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "legend.frameon": False,      # a box around a legend is chart junk
        "axes.spines.top": False,
        "axes.spines.right": False,
        "lines.linewidth": 1.4,
        "lines.markersize": 4,
        "patch.linewidth": 0,
    })
    # The paper is set in a Charter-like serif; matching it keeps the figures
    # from reading as pasted-in screenshots. font.family must be the generic
    # slot with the concrete face listed under it, or matplotlib silently falls
    # back to DejaVu Sans.
    have = {f.name for f in font_manager.fontManager.ttflist}
    for face in ("Charter", "XCharter", "Palatino", "STIX Two Text", "DejaVu Serif"):
        if face in have:
            plt.rcParams["font.family"] = "serif"
            plt.rcParams["font.serif"] = [face] + plt.rcParams["font.serif"]
            plt.rcParams["mathtext.fontset"] = "custom"
            plt.rcParams["mathtext.rm"] = face
            plt.rcParams["mathtext.it"] = f"{face}:italic"
            break


def bare(ax, keep=("left", "bottom")):
    """Drop every spine the reader does not need to decode the marks."""
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(side in keep)


def legend_row(ax, handles, labels, **kw):
    """Legend as a single row above the plot, never a box beside it."""
    opts = dict(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(labels),
                handlelength=1.0, handletextpad=0.45, columnspacing=1.1,
                borderpad=0, borderaxespad=0)
    opts.update(kw)
    return ax.legend(handles, labels, **opts)
