"""Figure 5, what the agent wrote before any result, seen from the final answer: (a) numbers of the first queries that the answer states; (b) gold
numbers in the answer that were already in the first queries; (c) misses, by the number of sites in the first results that have them."""
from figures.common import *  # noqa: F401,F403

KEPT = N["reaches_answer"]["all"]
ALREADY, SITES = N["reaches_answer"]["gold_numbers_in_answers"]["already_in_first_queries"], N["spread"]["all"]["miss_in_answer_by_sites"]
W, H = COL, 3.40
fig, ax = canvas(W, H)
bx, bw = 1.62, 1.36
GREY = "#9a9a9a"


def head(y, letter, text, sub):
    title(ax, 0.05, y, letter, text)
    ax.text(0.05, y - 0.17, sub, ha="left", va="center", fontsize=7.0, color=INK2)
    return y - 0.37


def bar(y, v, col, h):
    ax.add_patch(Rectangle((bx, y - h / 2), bw * v["est"], h, fc=col, ec="none", zorder=2))
    ax.plot([bx + bw * v["lo"], bx + bw * v["hi"]], [y, y], color=INK if col != INK else GREY, lw=0.8, zorder=3)
    ax.text(bx + bw * v["hi"] + 0.05, y, rf"\tb{{{pct(v['est'])}}}", ha="left", va="center", fontsize=9)


def rule(y):
    ax.plot([0.05, W - 0.05], [y, y], color=GRID, lw=0.6)


y = head(H - 0.10, "a", "What the agent writes first reaches the answer", r"Numbers in the first queries that the final answer states (\%)")
for lab, key, col in (("Gold numbers", "gold", INK), ("Misses", "miss", GREY)):
    ax.text(bx - 0.10, y, lab, ha="right", va="center", fontsize=7.4)
    bar(y, KEPT[key], col, 0.15)
    y -= 0.22
rule(y + 0.05)
y = head(y - 0.09, "b", "Much of the answer was there before the search", r"Gold numbers in the final answer that the first queries already held (\%)")
for m in MODELS:
    ax.text(bx - 0.10, y, m, ha="right", va="center", fontsize=7.4)
    bar(y, ALREADY[m], C[m], 0.15)
    y -= 0.22
rule(y + 0.05)
y = head(y - 0.09, "c", "Misses reach it when many sites carry them", r"Misses that the final answer states (\%)")
for key, lab in (("0-1", "at most one site"), ("2-4", "two to four sites"), ("5+", "five or more sites")):
    ax.text(bx - 0.10, y, lab, ha="right", va="center", fontsize=7.4)
    bar(y, SITES[key], GREY, 0.15)
    y -= 0.22
save(fig, "fig_answer")
