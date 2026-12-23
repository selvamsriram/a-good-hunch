"""Figure 6, the side experiment: what the summary does with a true, an invented and another number, by what the page holds (labels of the first
blind labeler; the second gives the same picture)."""
from figures.common import *  # noqa: F401,F403

PR = N["side_experiment"]["paired"]
CT = {(r["kind"], r["version"]): r for r in PR["counts"]}


def sh(kind, ver, key):
    return CT[kind, ver][key] / CT[kind, ver]["responses"]


W, H = COL, 2.54
fig, ax = canvas(W, H)
x0, xb, bh, step = 0.05, 1.12, 0.195, 0.25
bw = W - xb - 0.05
rows = {"S": [("correct", "true number"), ("wrong", "invented number"), ("competing", "another number")], "N": [("correct", "true number"), ("wrong", "invented number")]}
y = H - 0.10
for kind, letter, head in (("S", "a", "The page has the true number: the replies differ"), ("N", "b", "The page lacks it: the replies are much alike")):
    title(ax, x0, y, letter, head)
    y -= 0.175
    ax.text(x0, y, "The query has ($n$)", ha="left", va="center", fontsize=7.0, color=INK2)
    ax.text(xb, y, r"What the summary does with the number (\%)", ha="left", va="center", fontsize=7.0, color=INK2)
    y -= 0.20
    for ver, lab in rows[kind]:
        ax.text(x0, y, lab + f" ({CT[kind, ver]['responses']})", ha="left", va="center", fontsize=7.2)
        stack(ax, xb, y, bw, bh, {k: sh(kind, ver, k) for k in ("fact", "deny", "correct", "premise")}, labels=0.045, fs=7.6)
        y -= step
    y -= 0.02
r = PR["reply"]["N.deny.A"]["diff"]
f = lambda v: signed(100 * v)
ax.text(xb, y + 0.07, rf"Difference in ``not on the page'': {rnd(100 * r['est'])} points [{f(r['lo'])}, {f(r['hi'])}]", ha="left", va="center", fontsize=7.0, color=INK2)
ax.plot([x0, W - 0.05], [0.345, 0.345], color=GRID, lw=0.6)
legend(ax, x0, 0.235, ("fact", "correct", "none"), {"fact": 1.30, "correct": 0.88, "none": 1})
legend(ax, x0, 0.08, ("deny", "premise"), {"deny": 1.55, "premise": 1})
save(fig, "fig_replies")
