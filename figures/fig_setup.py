"""Figure 2, the experiment: (a) one session, the three places where we look for the agent's number, and the gold answer, which the agent never sees;
(b) the 1,500 sessions."""
from figures.common import *  # noqa: F401,F403

SAID = "The cable in the box is the bottleneck: it copies data at USB 2 speeds, up to 480 Mbps."
NF = N["setup"]["gold"]["facts_in_figure_2"]

W, H = PAGE, 2.32
fig, ax = canvas(W, H)
title(ax, 0.05, H - 0.10, "a", "One session, and the three places where we look for the agent's number")
TOP, h = H - 0.27, 0.66
ws = [0.86, 1.00, 1.06, 0.92, 0.80]
gap = (5.16 - sum(ws)) / 4
xs = [0.05 + sum(ws[:i]) + gap * i for i in range(5)]
BOX = [("INPUT", "System prompt\nand question"), ("FIRST TURN", "Up to three queries,\nwritten before\nany result"), ("FIRST RESULTS", "The pages found,\nshown in one\nof five forms"),
       ("LATER TURNS", "Searches again\nif it needs to"), ("ANSWER", "Cites pages\nfor its claims")]
for i, (x, w, (head, body)) in enumerate(zip(xs, ws, BOX)):
    key = i in (1, 2, 4)
    card(ax, x, TOP - h, w, h, ec=INK2 if key else EDGE, lw=0.8 if key else 0.6)
    tag(ax, x + 0.07, TOP - 0.11, head, color=INK)
    ax.text(x + 0.07, TOP - 0.215, body, ha="left", va="top", fontsize=7.2, linespacing=1.15, color=INK)
    if i < 4:
        arrow(ax, (x + w + 0.012, TOP - h / 2), (xs[i + 1] - 0.012, TOP - h / 2), head=5)
# ---- the number that we follow
yc = TOP - h - 0.20
ASK = {1: ("Does the agent\nbring a number?", 3), 2: ("Does it\ncome back?", 4), 4: ("Does the\nanswer state it?", 5)}
cx = {i: xs[i] + 0.20 for i in ASK}
for i, j in ((1, 2), (2, 4)):
    ax.plot([cx[i] + 0.17, cx[j] - 0.17], [yc, yc], color=INK2, lw=0.8, ls=(0, (2.5, 2)))
for i, (q, sec) in ASK.items():
    ax.text(cx[i], yc, r"\hl{480}", ha="center", va="center", fontsize=8.6)
    ax.text(xs[i] + 0.07, yc - 0.125, q, ha="left", va="top", fontsize=7.4, linespacing=1.12)
    ax.text(xs[i] + 0.07, yc - 0.43, f"Section {sec}", ha="left", va="center", fontsize=7.0, color=INK2)
# ---- the gold answer
gh = 0.50
card(ax, 0.05, 0.05, 5.16, gh, fc=SOFT, ec=EDGE)
tag(ax, 0.12, 0.05 + gh - 0.12, r"THE GOLD ANSWER \textcolor[HTML]{666666}{\ written separately from sources; the agent never sees it}", color=INK)
ax.text(0.12, 0.17, r"\textit{``" + mark(SAID, "480", 200)[0] + r"''}\ \ \textcolor[HTML]{666666}{and " + str(NF) + " facts, each with a quotation}", ha="left", va="center", fontsize=7.4)
arrow(ax, (xs[0] + 0.40, 0.05 + gh + 0.015), (xs[0] + 0.40, yc), head=0.01)
arrow(ax, (xs[0] + 0.40, yc), (cx[1] - 0.17, yc), head=5)
ax.text(xs[0] + 0.49, yc - 0.28, "Gold\nnumber\nor miss?", ha="left", va="center", fontsize=7.4, linespacing=1.12)
# ---------------------------------------------------------------- (b) the grid
px = 5.46
ax.plot([px - 0.13] * 2, [0.05, H - 0.05], color=GRID, lw=0.6)
title(ax, px, H - 0.10, "b", "1,500 sessions")
ax.text(px, H - 0.27, r"75 questions $\times$ 4 models $\times$ 5 forms", ha="left", va="center", fontsize=7.0, color=INK2)
x0, y0, s, g = px + 0.34, 1.20, 0.185, 0.025
for k, f in enumerate(("Long page text", "Text and highl.", "Page text", "Highlights", "Summaries")):
    ax.text(x0 + k * (s + g) + s / 2 + 0.03, y0 + s + 0.03, f, ha="left", va="bottom", fontsize=7.0, rotation=62, rotation_mode="anchor", color=INK2)
for j, m in enumerate(MODELS):
    y = y0 - j * (s + g)
    ax.text(px, y + s / 2, m, ha="left", va="center", fontsize=7.4)
    for k in range(5):
        ax.add_patch(Rectangle((x0 + k * (s + g), y), s, s, fc=C[m], ec="none"))
        ax.text(x0 + k * (s + g) + s / 2, y + s / 2, "75", ha="center", va="center", fontsize=7.0, color=INK if m in ("Luna", "Terra") else "white")
yb = y0 - 3 * (s + g) - 0.05
x1 = x0 + 5 * s + 4 * g
ax.plot([x0, x0, x1, x1], [yb + 0.025, yb, yb, yb + 0.025], color=INK2, lw=0.7)
ax.text(px, yb - 0.06, "The form is unseen in the first\nturn, so a row gives five\nsamples of each first turn.", ha="left", va="top", fontsize=7.0, color=INK2, linespacing=1.12)
save(fig, "fig_setup")
