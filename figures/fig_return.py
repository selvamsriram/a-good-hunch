"""Figure 4, the numbers of the first queries, looked up in what the first turn shows the agent: (a) by form of results, in sessions that wrote
the number and in sessions on the same question that did not; (b) numbers that are in the gold answer, by how many of the pages shown have them."""
from figures.common import *  # noqa: F401,F403

BACK, PRECISION = N["comes_back"], N["spread"]["all"]["in_gold_by_spread"]
W, H = PAGE, 1.86
fig, ax = canvas(W, H)
NAMES = [("broad", "Long page text"), ("text_highlights", "Text and highlights"), ("text", "Page text"), ("highlights", "Highlights"), ("summary", "Summaries")]
DARK, SOFTER = INK, "#9a9a9a"
# ---------------------------------------------------------------- (a)
title(ax, 0.05, H - 0.10, "a", "In the gold answer or not, the number comes back")
ax.text(0.05, H - 0.27, r"Numbers that appear in the first results (\%)", ha="left", va="center", fontsize=7.0, color=INK2)
y0, dy = H - 0.72, 0.225
for x0, grp, head in ((1.30, "gold", "Gold numbers"), (3.02, "miss", "Misses")):
    w = 1.30
    ax.text(x0, H - 0.50, rf"\tb{{{head}}}", ha="left", va="center", fontsize=7.6)
    for k, (f, name) in enumerate(NAMES):
        y = y0 - dy * k
        a, b = BACK[f][grp]["wrote"]["est"], BACK[f][grp]["did_not_write"]["est"]
        if grp == "gold":
            ax.text(0.05, y, name, ha="left", va="center", fontsize=7.4)
        ax.plot([x0, x0 + w], [y, y], color=GRID, lw=0.6, zorder=1)
        ax.plot([x0 + w * b, x0 + w * a], [y, y], color=SOFTER, lw=1.4, zorder=2, solid_capstyle="butt")
        ax.plot(x0 + w * b, y, marker="o", ms=4.6, mfc="white", mec=INK2, mew=0.9, lw=0, zorder=4)
        ax.plot(x0 + w * a, y, marker="o", ms=5.0, mfc=DARK, mec="white", mew=0.5, lw=0, zorder=5)
        ax.text(x0 + w * b - 0.065, y, pct(b), ha="right", va="center", fontsize=7.2, color=INK2, bbox=dict(fc="white", ec="none", pad=0.6), zorder=3)
        ax.text(x0 + w + 0.07, y, rf"\tb{{{pct(a)}}}", ha="left", va="center", fontsize=7.6)
yl = 0.09
ax.plot(1.34, yl, marker="o", ms=5.0, mfc=DARK, mec="white", mew=0.5, lw=0)
ax.text(1.42, yl, "the session wrote the number", ha="left", va="center", fontsize=7.0)
ax.plot(3.06, yl, marker="o", ms=4.6, mfc="white", mec=INK2, mew=0.9, lw=0)
ax.text(3.14, yl, "it did not (same question)", ha="left", va="center", fontsize=7.0)
# ---------------------------------------------------------------- (b)
px = 4.86
ax.plot([px - 0.13] * 2, [0.05, H - 0.05], color=GRID, lw=0.6)
title(ax, px, H - 0.10, "b", "Spread says more than return")
ax.text(px, H - 0.27, r"Numbers that are in the gold answer (\%)", ha="left", va="center", fontsize=7.0, color=INK2)
base, top, bw = 0.42, 1.36, 0.50
for k, (key, lab) in enumerate((("quarter_or_fewer", "a quarter\nor fewer"), ("up_to_half", "up to\nhalf"), ("over_half", "over\nhalf"))):
    v, x = PRECISION[key], px + 0.06 + 0.68 * k
    s = top - base
    ax.add_patch(Rectangle((x, base), bw, s * v["est"], fc=[ "#c9c9c9", "#8f8f8f", INK][k], ec="none", zorder=2))
    xm = x + bw * 0.80
    ax.plot([xm, xm], [base + s * v["lo"], base + s * v["hi"]], color=INK if k < 2 else "#9a9a9a", lw=0.8, zorder=3)
    ax.text(x + bw * 0.36, base + s * v["est"] + 0.035, rf"\tb{{{pct(v['est'])}}}", ha="center", va="bottom", fontsize=9)
    ax.text(x + bw / 2, base - 0.035, lab, ha="center", va="top", fontsize=7.0, color=INK2, linespacing=1.0)
ax.plot([px, px + 2.02], [base, base], color=AXIS, lw=0.6)
ax.text(px, 0.09, "of the pages shown carry the number", ha="left", va="center", fontsize=7.0, color=INK2)
save(fig, "fig_return")
