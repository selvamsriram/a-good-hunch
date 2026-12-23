"""Figure 1. Left: one recorded session. The first query contains the key number, five of the ten pages hand it back, about three different things, and
the answer states it. Right: the main results.

The left side quotes web pages, so this figure is drawn only where the collected data is. Its quotations are in data/collected/quotations.json, and
each is checked against the stored session and search."""
from figures.common import *  # noqa: F401,F403
from hunch.numbers_in_text import squash
from hunch.paths import COLLECTED, GOLD, SEARCHES, SESSIONS

QUOTES = json.loads((COLLECTED / "quotations.json").read_text())["figure_1"]
FIG = QUOTES["number"]
trace = json.loads((SESSIONS / f"{QUOTES['session']}.json").read_text())
assert len(trace["searches"]) == 1                                                    # one search, then the answer
record = json.loads((SEARCHES / trace["searches"][0]["cache_file"]).read_text())
results = record["response"]["results"][:10]
res = {r["url"]: (r.get("text") or "")[:15000] for r in results}
WITH = [u for u, t in res.items() if FIG in t]
assert len(res) == 10 and len(WITH) == 5


def check(excerpt, source):
    assert all(squash(part) in squash(source) for part in excerpt.split("...")), excerpt


QUESTION, QUERY = trace["question"], trace["steps"][0]["queries"][0]
assert len(trace["steps"][0]["queries"]) == 1 and FIG in QUERY and FIG not in QUESTION
SAID = [(q["about"], q["pages"], q["site"], q["quotation"], q["address_contains"]) for q in QUOTES["pages"]]
for _, _n, host, s, slug in SAID:
    u = next(u for u in WITH if slug in u)
    assert host in u
    check(s, res[u])
for q in QUOTES["other_pages"]:                                             # the pages that are counted but not quoted
    assert any(q["address_contains"] in u and q["text_contains"] in res[u] for u in WITH)
ANSWER = QUOTES["answer"]
check(ANSWER, trace["answer"].replace("*", ""))
assert QUOTES["gold_sentence"] in json.loads((GOLD / f"{trace['id']}.json").read_text())["best_answer"]

W, H = PAGE, 2.62
fig, ax = canvas(W, H)
title(ax, 0.05, H - 0.10, "a", "One recorded session: the agent's own number comes back")
TOP, BOT = H - 0.26, 0.05
# ---- left column: question above query
xq, wq = 0.05, 1.50
h1 = 0.97
card(ax, xq, TOP - h1, wq, h1)
tag(ax, xq + 0.08, TOP - 0.11, "THE USER ASKS", color=INK)
ax.text(xq + 0.08, TOP - 0.215, "\n".join(r"\textit{" + ln + "}" for ln in mark(QUESTION, FIG, 28)), ha="left", va="top", fontsize=7.6, linespacing=1.16)
yb = TOP - h1 - 0.17
arrow(ax, (xq + wq / 2, TOP - h1 - 0.015), (xq + wq / 2, yb + 0.015))
card(ax, xq, BOT, wq, yb - BOT, ec=INK2, lw=0.8)
tag(ax, xq + 0.08, yb - 0.11, "THE AGENT'S FIRST QUERY", color=INK)
ax.text(xq + 0.08, yb - 0.215, "\n".join(r"\texttt{" + ln + "}" for ln in mark(QUERY, FIG, 26)), ha="left", va="top", fontsize=7.6, linespacing=1.2)
ax.text(xq + 0.08, BOT + 0.07, "\n".join(["Written before any result. The", r"user never said \hl{480}."]), ha="left", va="bottom", fontsize=7.0, color=INK2, linespacing=1.18)
# ---- middle column: what the pages say it is about, then the answer
xs, ws = 1.80, 2.78
tag(ax, xs, TOP - 0.05, r"TEN PAGES COME BACK, FIVE WITH \hl{480}. IT IS ABOUT", color=INK)
ytop = TOP - 0.17
ha_, gap, n = 0.44, 0.065, 3
free = ytop - BOT - ha_ - 0.16 - (n - 1) * gap
HC = [free * 0.29, free * 0.29, free * 0.42]                                # the third quotation needs two lines
y, ym, xb = ytop, (yb + BOT) / 2, xs - 0.10
yend = BOT + ha_ + 0.16
ax.plot([xs - 0.04, xb, xb, xs - 0.04], [y - 0.02, y - 0.02, yend + 0.02, yend + 0.02], color=INK2, lw=0.8, zorder=5)
arrow(ax, (xq + wq + 0.02, ym), (xb - 0.01, ym))
for (what, npg, host, s, _), hc in zip(SAID, HC):
    card(ax, xs, y - hc, ws, hc)
    ax.text(xs + 0.09, y - 0.10, rf"\tb{{{what}}} \textcolor[HTML]{{666666}}{{({npg})}}", ha="left", va="center", fontsize=7.8)
    ax.text(xs + ws - 0.07, y - 0.10, host, ha="right", va="center", fontsize=7.0, color=INK2)
    yy = y - 0.235
    for ln in mark(s, FIG, 62):
        ax.text(xs + 0.09, yy, r"\textit{" + ln + "}", ha="left", va="center", fontsize=7.4)
        yy -= 0.12
    y -= hc + gap
arrow(ax, (xs + ws / 2, yend - 0.015), (xs + ws / 2, BOT + ha_ + 0.015))
card(ax, xs, BOT, ws, ha_, ec=INK2, lw=0.8)
tag(ax, xs + 0.09, BOT + ha_ - 0.11, "THE ANSWER, ON THE CABLE IN THE BOX", color=INK)
ax.text(xs + 0.09, BOT + 0.13, "".join(r"\textit{``" + ln + "''}" for ln in mark(ANSWER, FIG, 80)), ha="left", va="center", fontsize=7.4)

# ---------------------------------------------------------------- the findings
F, BACK, KEPT = N["first_turns"]["strict"]["first_turn"], N["comes_back"]["all"], N["reaches_answer"]["all"]
px = 4.84
ax.plot([px - 0.14, px - 0.14], [BOT, H - 0.05], color=GRID, lw=0.6)
title(ax, px, H - 0.10, "b", "What we find in 1,499 sessions")
y = H - 0.36
ax.text(px, y, r"\tb{Agents bring numbers from the answer}", ha="left", va="center", fontsize=7.4)
ax.text(px, y - 0.22, rf"{pct(F['Luna']['est'])}--{pct(max(F[m]['est'] for m in MODELS))}\%", ha="left", va="center", fontsize=16)
ax.text(px + 0.83, y - 0.22, "of sessions, by model: the first\nqueries hold a gold number", ha="left", va="center", fontsize=7.0, color=INK2, linespacing=1.12)
for (head, a, b), y in zip((("The search hands nearly all of them back", BACK["gold"]["wrote"], BACK["miss"]["wrote"]),
                            ("What they bring reaches the answer", KEPT["gold"], KEPT["miss"])), (H - 1.05, H - 1.85)):
    ax.text(px, y, rf"\tb{{{head}}}", ha="left", va="center", fontsize=7.4)
    for x, v, t, col in ((px, a, "of the numbers in\nthe gold answer", INK), (px + 1.06, b, "of the numbers\nnot in it", "#8c8c8c")):
        ax.text(x, y - 0.22, pct(v["est"]) + r"\%", ha="left", va="center", fontsize=16, color=col)
        ax.text(x, y - 0.46, t, ha="left", va="center", fontsize=7.0, color=INK2, linespacing=1.1)
save(fig, "fig_teaser")
