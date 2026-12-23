"""Choose the numbers, pages and queries of the side experiment from the recorded sessions, before any request is sent. No network.

A unit is one gold number of one question, with
  S  up to two pages that contain the number, first those that the gold answer quotes for it,
  N  a page found for the same question whose stored text is complete and lacks the number,
  a real query that an agent sent for this question and that contains the number,
and edited copies of that query in which only the number changes:
  neutral    without the number
  correct    the query as the agent sent it (the *true* number in the paper)
  wrong      with a number that is in neither the gold answer nor any page stored for the question (*invented*)
  competing  with another number that is on page S and not in the gold answer (*another number*)

    python3 -m side_experiment.build_units      ->  units.json"""
import collections
import json
import math
import random
import re

from analysis.sessions import EXCLUDED, gold_facts, gold_numbers, load_gold, load_questions, load_sessions, record, record_name
from hunch.numbers_in_text import all_numbers, distinctive, norm, strict_numbers
from hunch.paths import SESSIONS, SIDE

SEED = 20261221
MAX_NUMBERS, MAX_S, MAX_N = 4, 2, 1                                        # per question; per number
NUMBER = re.compile(r"(\$?)(\d[\d,]*(?:\.\d+)?)(%?)")


def write_like(token, value):
    """Write `value` in the style of `token` (thousands separators, decimals)."""
    dec = len(token.split(".")[1]) if "." in token else 0
    return f"{value:,.{dec}f}" if "," in token else f"{value:.{dec}f}"


def invented(token):
    """Candidates near the true number, with as many round digits."""
    v, dec = float(token.replace(",", "")), len(token.split(".")[1]) if "." in token else 0
    step = 10 ** (-dec) if dec else (10 ** (len(str(int(v))) - len(str(int(v)).rstrip("0"))) if int(v) % 10 == 0 and v >= 10 else 1)
    for m in (1.25, 0.8, 1.5, 0.6, 1.1, 1.75, 0.7, 1.35):
        w = round(v * m / step) * step
        if w != v and w > 0:
            yield round(w, dec)


def edit(query, number, new=None):
    """Replace every occurrence of the number by `new` in the same style, or remove it with its signs. Returns (query, how many)."""
    out, last, n = [], 0, 0
    for m in NUMBER.finditer(query):
        inside_a_word = (m.start() > 0 and query[m.start() - 1].isalnum()) or query[m.end():m.end() + 1].isdigit()
        if norm(m.group(2)) != number or inside_a_word:
            continue
        out.append(query[last:m.start()])
        n += 1
        if new is not None:
            out.append(m.group(1) + write_like(m.group(2), new) + m.group(3))
        last = m.end()
    return re.sub(r"\s{2,}", " ", "".join(out) + query[last:]).strip(), n


def main():
    rnd = random.Random(SEED)
    questions = load_questions()
    gold = load_gold(questions)
    sessions = [s for s in load_sessions(gold)[0] if s["stem"] != EXCLUDED]
    G = gold_numbers(questions, gold, sessions)
    # every query of every session, and every page that some session could see, with its numbers
    queries, pages, seen = collections.defaultdict(collections.Counter), collections.defaultdict(dict), collections.defaultdict(collections.Counter)
    for path in sorted(SESSIONS.glob("*.json")):
        if path.stem == EXCLUDED:
            continue
        t, (q, _, arm) = json.loads(path.read_text()), path.stem.split("__")
        for step in t["steps"]:
            for query in step.get("queries") or []:
                queries[q][re.sub(r"\s+", " ", query).strip()] += 1
        for s in t["searches"]:
            for x in record(record_name(s, arm))["results"][:5]:
                url, text = x.get("url"), x.get("text") or ""
                if url:
                    seen[q][url] += 1
                    if url not in pages[q]:
                        pages[q][url] = {"chars": len(text), "all": all_numbers((x.get("title") or "") + " " + text), "strict": strict_numbers(text)}
    clean = lambda x: re.sub(r"\s{2,}", " ", x.replace('""', "").replace("''", "")).strip()
    units = []
    for q in sorted(questions):
        g, P = G[q], pages[q]
        on_any_page = set().union(*[p["all"] for p in P.values()] or [set()])
        quoted = collections.defaultdict(list)                              # number -> pages that the gold answer quotes for it
        for _, _, fact in gold_facts(gold[q]):
            for f in distinctive(strict_numbers(fact["fact"]) - g["drop"]) & all_numbers(fact["quote"]):
                quoted[f].append(fact["url"])
        chosen = []
        for f in sorted(g["distinctive"]):
            candidates = []
            for query, n in queries[q].items():
                numbers = distinctive(strict_numbers(query)) - g["drop"]
                if f in numbers and edit(query, f)[1] >= 1:
                    candidates.append((len(numbers), -n, query))
            if not candidates:
                continue
            fewest = min(candidates)[0]                                     # as few other numbers in the query as possible
            query = rnd.choice(sorted(c for c in candidates if c[0] == fewest))[2]
            token = next(m.group(2) for m in NUMBER.finditer(query) if norm(m.group(2)) == f)
            wrong = next((w for w in invented(token) if norm(write_like(token, w).replace(",", "")) not in on_any_page | g["all"] | g["user"]), None)
            if wrong is None:
                continue
            w = norm(write_like(token, wrong).replace(",", ""))
            S = [u for u in dict.fromkeys(quoted[f]) if u in P and f in P[u]["all"]]
            S += sorted([u for u, p in P.items() if f in p["all"] and u not in S and p["chars"] > 1500], key=lambda u: (-seen[q][u], u))
            S = S[:MAX_S]
            if not S:
                continue
            N = sorted([u for u, p in P.items() if 1500 < p["chars"] < 14900 and f not in p["all"] and w not in p["all"]], key=lambda u: (-seen[q][u], u))[:MAX_N]
            competing = {}
            for u in S:
                pool = [x for x in distinctive(P[u]["strict"]) - g["all"] - g["drop"] if x != f and x != w]
                if pool:                                                    # the one closest in size
                    competing[u] = min(pool, key=lambda x: (abs(math.log10(max(float(x), 1e-9) / max(float(token.replace(",", "")), 1e-9))), x))
            chosen.append({"id": f"{q}-{f}", "question": q, "figure": f, "token": token, "wrong": w, "rubric_quoted_pages": [x for x in S if x in quoted[f]], "S": S, "N": N,
                           "competing": competing, "other_figures_in_query": fewest - 1,
                           "query": {"correct": query, "neutral": clean(edit(query, f)[0]), "wrong": edit(query, f, wrong)[0]},
                           "query_competing": {u: edit(query, f, float(x))[0] for u, x in competing.items()}})
        rnd.shuffle(chosen)
        units += chosen[:MAX_NUMBERS]
    rnd.shuffle(units)
    SIDE.mkdir(parents=True, exist_ok=True)
    (SIDE / "units.json").write_text(json.dumps({"seed": SEED, "units": units}, indent=1, ensure_ascii=False))
    print(len(units), "numbers,", len({u["question"] for u in units}), "questions,", sum(len(u["S"]) for u in units), "pages that have the number,", sum(len(u["N"]) for u in units),
          "that lack it,", sum(3 * len(u["S"]) + len(u["query_competing"]) + 3 * len(u["N"]) for u in units), "requests planned")


if __name__ == "__main__":
    main()
