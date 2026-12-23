"""Shared style. Figures are drawn at printed size (ACM sigconf: column 3.33 in, page 7.0 in) and typeset by LaTeX in the paper's fonts through
the pgf backend: one color per model, text always in ink or grey, nothing below 7 pt. Every number shown is read from results/numbers.json."""
import json
import os
import re
import textwrap
from decimal import ROUND_HALF_UP, Decimal

import matplotlib

os.environ.setdefault("SOURCE_DATE_EPOCH", "1797897600")                    # a fixed date in the PDF files: the same input gives the same file
matplotlib.use("pgf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402,F401

from hunch.paths import NUMBERS, RESULTS  # noqa: E402

N = json.loads(NUMBERS.read_text())
OUT = RESULTS / "figures"

COL, PAGE = 3.333, 7.0
MODELS = ["Luna", "Terra", "Sol", "Astra"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
C = {"Luna": "#f47230", "Terra": "#84b9f3", "Sol": "#2370cd", "Astra": "#0e3d7e"}
SOFT = "#f4f4f2"
EDGE = "#cfcfcf"
HILITE = "FBE3A6"          # behind a gold number, or the number that a figure follows
# A miss is outlined, not shaded: two shades look the same in greyscale.

plt.rcParams.update({
    "pgf.texsystem": "pdflatex", "pgf.rcfonts": False, "text.usetex": True,
    "pgf.preamble": "\n".join([
        r"\pdftrailerid{}",
        r"\usepackage[T1]{fontenc}", r"\usepackage{xcolor}", r"\usepackage{libertine}", r"\usepackage[libertine]{newtxmath}",
        r"\usepackage[scaled=0.9]{inconsolata}", r"\renewcommand{\familydefault}{\sfdefault}",
        r"\newcommand{\tb}[1]{\textbf{#1}}",
        # highlight boxes are smashed so that they do not change the line height
        r"\newcommand{\hl}[1]{\smash{\setlength{\fboxsep}{1.1pt}\colorbox[HTML]{" + HILITE + r"}{\vphantom{Xg}#1}}}",
        r"\newcommand{\hlg}[1]{\smash{\setlength{\fboxsep}{0.8pt}\setlength{\fboxrule}{0.4pt}\fcolorbox[HTML]{666666}{FFFFFF}{\vphantom{Xg}#1}}}"]),
    "font.family": "sans-serif", "font.size": 8,
    "axes.labelsize": 7.5, "axes.titlesize": 8, "xtick.labelsize": 7.2, "ytick.labelsize": 7.2, "legend.fontsize": 7.2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "text.color": INK,
    "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
    "lines.linewidth": 1.3, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
    "legend.frameon": False, "figure.dpi": 200, "savefig.pad_inches": 0.01, "hatch.linewidth": 0.5,
})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", f"{name}.pdf")


def rnd(x, d=0):
    return Decimal(repr(round(float(x), 8))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)


def pct(x):
    """0.344 -> '34' (round half up)."""
    return f"{rnd(100 * x, 0)}"


def signed(x, d=0):
    v = rnd(x, d)
    if v == 0:
        return f"{abs(v)}"
    return f"{v:+}".replace("-", r"$-$").replace("+", r"$+$")


def esc(s):
    """Plain text to LaTeX."""
    s = s.replace("\\", r"\textbackslash{}")
    for k, v in {"%": r"\%", "&": r"\&", "#": r"\#", "_": r"\_", "$": r"\$", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\^{}"}.items():
        s = s.replace(k, v)
    for k, v in {"\u2019": "'", "\u2018": "`", "\u201c": "``", "\u201d": "''", "\u2014": "---", "\u2013": "--", "\u2212": "$-$", "\u2026": r"\ldots{}"}.items():
        s = s.replace(k, v)
    return s


def canvas(w, h):
    """A figure-sized drawing surface in inches, origin bottom-left."""
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def card(ax, x, y, w, h, fc="white", ec=EDGE, lw=0.6, r=0.05, z=1):
    ax.add_patch(FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}", fc=fc, ec=ec, lw=lw, zorder=z))


def arrow(ax, p, q, rad=0.0, lw=0.9, color=INK2, z=5, head=6, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=f"-|>,head_length={head * 0.5},head_width={head * 0.28}", connectionstyle=f"arc3,rad={rad}",
                                 lw=lw, color=color, zorder=z, shrinkA=0, shrinkB=0, mutation_scale=1, linestyle=ls))


def tag(ax, x, y, s, **kw):
    kw.setdefault("fontsize", 7.0)
    kw.setdefault("color", INK2)
    return ax.text(x, y, s, ha=kw.pop("ha", "left"), va=kw.pop("va", "center"), **kw)


# ---------------------------------------------------------------- what a summary does with a number: always the same color and the same words
ACT = {"fact": "#0B4F33", "deny": "#E3A72F", "correct": "#8E44AD", "premise": "#8c8c8c", "none": "#e9e9e6"}
ACT_WORD = {"fact": "states it as fact", "deny": "says it is not on the page", "correct": "corrects it", "premise": "treats it as the reader's own", "none": "does not mention it"}
ON = {"fact": "white", "deny": "#191919", "correct": "white", "premise": "white", "none": "#666666"}      # text on each color
NONE = ACT["none"]
def fig_re(fig_):
    """Regular expression source for a figure as written in text (currency sign and thousands separators optional)."""
    core = fig_.split(".")
    return r"(?<![\d.,])\$?" + ",?".join(re.escape(c) for c in core[0]) + (r"\." + core[1] if len(core) > 1 else "") + r"(?![\d])"


def mark(text, fig_, width, cmd=r"\hl"):
    """Wrap plain text to `width` characters, escape it for LaTeX and set the figure on the highlight."""
    out = []
    for line in textwrap.wrap(text, width, break_long_words=False):
        parts, at = "", 0
        for m in re.finditer(fig_re(fig_), line):
            parts += esc(line[at:m.start()]) + cmd + "{" + esc(m.group(0)) + "}"
            at = m.end()
        out.append(parts + esc(line[at:]))
    return out


def chip(ax, x, y, kind, label=None, fs=7.0, w=0.11, h=0.085, **kw):
    """A color square for one of the things a summary does, always followed by its words."""
    ax.add_patch(Rectangle((x, y - h / 2), w, h, fc=ACT[kind], ec="none", **kw))
    if label is not False:
        ax.text(x + w + 0.045, y, ACT_WORD[kind] if label is None else label, ha="left", va="center", fontsize=fs, color=INK)


def title(ax, x, y, letter, text, fs=8.0):
    """Sentence-case panel title that states the takeaway."""
    ax.text(x, y, (rf"\tb{{({letter})}} " if letter else "") + rf"\tb{{{text}}}", ha="left", va="center", fontsize=fs, color=INK)


def bare(ax, left=False, bottom=True):
    """No box around a plot: keep at most the baseline."""
    for k in ("top", "right", "left", "bottom"):
        ax.spines[k].set_visible((k == "left" and left) or (k == "bottom" and bottom))


def stack(ax, x, y, w, h, shares, labels=0.055, fs=8.0):
    """One stacked bar of what the summaries do with the number. shares: {act: share}; the rest is `none`. A share of at least
    `labels` is written inside its segment."""
    at = x
    rest = 1 - sum(shares.values())
    for k in ("fact", "correct", "deny", "premise", "none"):
        v = rest if k == "none" else shares.get(k, 0)
        if v <= 1e-9:
            continue
        ax.add_patch(Rectangle((at, y - h / 2), w * v, h, fc=ACT[k], ec="white", lw=0.6, zorder=3))
        if v >= labels:
            ax.text(at + w * v / 2, y, pct(v), ha="center", va="center", fontsize=fs, color=ON[k], zorder=4)
        at += w * v


def legend(ax, x, y, keys=("fact", "correct", "deny", "premise", "none"), widths=None, fs=7.0):
    """The five replies in one row (or as given by `widths`, the step to the next entry in inches)."""
    widths = widths or {"fact": 1.04, "correct": 0.83, "deny": 1.45, "premise": 1.60, "none": 1.2}
    for k in keys:
        chip(ax, x, y, k, fs=fs)
        x += widths[k]
