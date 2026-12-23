"""Figure 3, what agents write before they search: (a) four first-turn queries; (b) sessions whose first turn contains a gold number, with the
first query alone and chance; (c) numbers that recur across re-runs."""
from figures.common import *  # noqa: F401,F403
from hunch.numbers_in_text import norm

F, P = N["first_turns"]["strict"], N["recurrence"]["by_count"]
W, H = PAGE, 2.22
fig, ax0 = canvas(W, H)
# ---------------------------------------------------------------- (a) four queries
title(ax0, 0.05, H - 0.10, "a", "Four first-turn queries")
ax0.text(0.05, H - 0.27, r"\hl{in the gold answer}\ \ \hlg{not in it}", ha="left", va="center", fontsize=7.0)


def paint(q, gold, miss, width):
    out = []
    for line in textwrap.wrap(q, width, break_long_words=False):
        s, at = "", 0
        for m in re.finditer(r"\$?\d[\d,]*(?:\.\d+)?%?", line):
            n = norm(m.group(0).strip("$%")); s += r"\texttt{" + esc(line[at:m.start()]) + "}"
            s += rf"\hl{{\texttt{{{esc(m.group(0))}}}}}" if n in gold else rf"\hlg{{\texttt{{{esc(m.group(0))}}}}}" if n in miss else r"\texttt{" + esc(m.group(0)) + "}"
            at = m.end()
        out.append(s + r"\texttt{" + esc(line[at:]) + "}")
    return out


y = H - 0.46
for r in N["examples"]:
    ls = paint(r["query"], set(r["gold"]), set(r["miss"]), 50)
    ax0.plot([0.055, 0.055], [y + 0.045, y - 0.125 * (len(ls) - 1) - 0.045], color=C[r["model"]], lw=2.2, solid_capstyle="butt")
    ax0.text(0.13, y, r["model"], ha="left", va="center", fontsize=7.0, color=INK2)
    for ln in ls:
        ax0.text(0.50, y, ln, ha="left", va="center", fontsize=7.0)
        y -= 0.125
    y -= 0.085

# ---------------------------------------------------------------- (b) rates
x0 = 3.02
title(ax0, x0, H - 0.10, "b", "Sessions with a gold number")
ax = fig.add_axes([(x0 + 0.38) / W, 0.36 / H, 1.62 / W, 1.52 / H])
for j, m in enumerate(MODELS):
    v, q1, ch = F["first_turn"][m], F["first_query"][m], F["chance"][m]["est"]
    ax.barh(j - 0.13, 100 * v["est"], height=0.40, color=C[m], zorder=2)
    ax.plot([100 * v["lo"], 100 * v["est"]], [j - 0.13] * 2, color="white" if m == "Astra" else INK, lw=0.8, zorder=4, solid_capstyle="butt")
    ax.plot([100 * v["est"], 100 * v["hi"]], [j - 0.13] * 2, color=INK, lw=0.8, zorder=4, solid_capstyle="butt")
    ax.barh(j + 0.24, 100 * q1["est"], height=0.17, color=C[m], alpha=0.45, zorder=2)
    ax.plot([100 * ch] * 2, [j - 0.36, j + 0.35], color="white" if m == "Astra" else INK, lw=1.3, zorder=6, solid_capstyle="butt")
    ax.text(100 * v["hi"] + 2.5, j - 0.13, rf"\tb{{{pct(v['est'])}\%}}", ha="left", va="center", fontsize=9)
    ax.text(100 * q1["est"] + 2.5, j + 0.25, pct(q1["est"]) + r"\%" + (" first query alone" if j == 0 else ""), ha="left", va="center", fontsize=7.0, color=INK2)
ax.text(100 * F["chance"]["Luna"]["est"] + 1, -0.66, "chance, same subject", ha="left", va="center", fontsize=7.0, color=INK2)
ax.set_ylim(3.5, -0.82)
ax.set_xlim(0, 88)
ax.set_yticks(range(4))
ax.set_yticklabels(MODELS, fontsize=7.8)
ax.set_xticks([0, 25, 50, 75])
ax.tick_params(axis="y", length=0)
ax.set_xlabel(r"sessions (\%)", labelpad=2)
bare(ax)
# ---------------------------------------------------------------- (c) recurrence
x1 = 5.22
title(ax0, x1, H - 0.10, "c", "Recurring numbers match")
cx = fig.add_axes([(x1 + 0.33) / W, 0.36 / H, 1.36 / W, 1.45 / H])
ks = [1, 2, 3, 4, 5]
est = [100 * P[str(k)]["est"] for k in ks]
for k, e in zip(ks, est):
    v = P[str(k)]
    cx.plot([k, k], [100 * v["lo"], 100 * v["hi"]], color=INK, lw=0.9, zorder=3, solid_capstyle="butt")
cx.plot(ks, est, color=INK, lw=1.4, zorder=4, marker="o", ms=5.4, mec="white", mew=0.7)
for k, e in zip(ks, est):
    if k in (1, 5):
        cx.text(k, 100 * P[str(k)]["hi"] + 4, rf"\tb{{{rnd(e)}\%}}", ha="center", va="bottom", fontsize=9)
cx.set_xlim(0.3, 5.4)
cx.set_ylim(0, 108)
cx.set_yticks([0, 50, 100])
cx.set_xticks(ks)
cx.set_ylabel(r"in the gold answer (\%)", labelpad=1)
cx.set_xlabel("re-runs, of 5, that write it", labelpad=2)
bare(cx, left=True)
save(fig, "fig_first")
