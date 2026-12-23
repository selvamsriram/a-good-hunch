"""Load the questions, the gold answers and the recorded sessions, and rebuild what each agent saw.

Page text is reduced on the way to the numbers that it contains, so nothing large stays in memory."""
import hashlib
import json
import re

from hunch.agent import LIMITS, render_results
from hunch.numbers_in_text import all_numbers, distinctive, identifier_numbers, loose_numbers, question_numbers, squash, strict_numbers
from hunch.paths import GOLD, QUESTIONS, SEARCHES, SESSIONS

MODEL_NAME = {"gpt-6-luna": "Luna", "gpt-6.1-terra": "Terra", "gpt-6.2-sol": "Sol", "gpt-6.2-astra": "Astra"}
MODELS = ["Luna", "Terra", "Sol", "Astra"]                                 # in order of assumed price
FORMS = ["summary", "highlights", "text", "text_highlights", "broad"]
COPIED = [f for f in FORMS if f != "summary"]                              # forms that show only words of the page
EXCLUDED = "EX01__gpt-6-luna__text"                                        # asked for 315 queries in its first turn


def load_questions():
    return {q["id"]: q for q in map(json.loads, QUESTIONS.read_text().splitlines())}


def load_gold(questions):
    return {q: json.loads((GOLD / f"{q}.json").read_text()) for q in questions}


def gold_facts(gold):
    """[(kind, index from 1, fact)] for the facts whose quotation was found on its page."""
    out = [(kind, i, f) for kind in ("vital", "helpful") for i, f in enumerate([f for f in gold[kind + "_facts"] if f["verified"]], 1)]
    if gold.get("caveat") and gold["caveat"]["verified"]:
        out.append(("caveat", 1, gold["caveat"]))
    return out


# ----------------------------------------------------------------------------- what the searches returned
_records = {}


def record(name):
    """One stored search: the ten results with their text, and every number in their titles, text and highlights."""
    if name not in _records:
        raw = json.loads((SEARCHES / name).read_text())
        results = [{k: x.get(k) for k in ("url", "title", "publishedDate", "text", "highlights", "summary")} for x in raw["response"].get("results") or []]
        numbers = set()
        for x in results:
            numbers |= all_numbers(" ".join([x.get("title") or "", x.get("text") or "", " ".join(x.get("highlights") or [])]))
        _records[name] = {"query": raw["query"], "response": {"results": results}, "results": results, "numbers": numbers, "fetched": (raw.get("fetched_at") or "")[:10]}
    return _records[name]


def record_name(search, arm):
    """The file behind one search. The first sessions did not store the name; it follows from the query."""
    if search.get("cache_file"):
        return search["cache_file"]
    key = hashlib.sha256(re.sub(r"\s+", " ", search["query"]).strip().lower().encode()).hexdigest()[:24]
    names = [f"{key}.s.json", f"{key}.json"] if arm == "summary" else [f"{key}.json", f"{key}.s.json"]
    return next(n for n in names if (SEARCHES / n).exists())


# ----------------------------------------------------------------------------- sessions
def load_sessions(gold):
    """One dict per session: every query of every turn, whether it ran, the numbers on each page that it showed, and the gold facts whose
    quotation was on screen."""
    quotations = {q: [((kind, i), squash(f["quote"])) for kind, i, f in gold_facts(g)] for q, g in gold.items()}
    sessions, n_searches, mismatches = [], 0, 0
    for path in sorted(SESSIONS.glob("*.json")):
        t = json.loads(path.read_text())
        qid, model, arm = path.stem.split("__")
        ran, n_ran, source_ids, turns, on_screen = iter(t["searches"]), 0, {}, [], set()
        for step in t["steps"]:
            queries = []
            for n, q in enumerate(step["queries"]):
                q = (q or "").strip()
                row = {"query": q, "ran": n < LIMITS["max_search_calls_per_turn"] and n_ran < LIMITS["max_total_search_calls"] and bool(q)}
                if row["ran"]:
                    s = next(ran)
                    assert s["query"] == q and s["turn"] == step["turn"], path.stem
                    n_ran += 1
                    n_searches += 1
                    name = record_name(s, arm)
                    out = render_results(arm, record(name), source_ids)              # exactly what the agent was sent
                    mismatches += len(out) != s["tool_output_chars"]
                    shown = []
                    for it in json.loads(out)["results"]:
                        hl = it.get("highlights")
                        text = " ".join([it.get("title") or "", it.get("text") or "", " ".join(hl) if isinstance(hl, list) else (hl or ""), it.get("summary") or ""])
                        shown.append({"sid": it["source_id"], "url": it["url"], "repeat": "note" in it, "numbers": all_numbers(text)})
                        if "note" not in it:
                            flat = squash(text)
                            on_screen |= {key for key, quotation in quotations[qid] if key not in on_screen and quotation in flat}
                    row.update(shown=shown, record=name)
                queries.append(row)
            turns.append({"turn": step["turn"], "queries": queries})
        assert next(ran, None) is None
        sessions.append({"stem": path.stem, "id": qid, "model": MODEL_NAME[model], "arm": arm, "turns": turns, "answer": t["answer"] or "", "quotations_shown": on_screen})
    return sessions, {"searches": n_searches, "searches_that_do_not_rebuild": mismatches}


def first_turn(s):
    return s["turns"][0]["queries"]


def searches(s, turn=None):
    """The queries that ran, in one turn or in the whole session."""
    return [q for t in s["turns"] if turn is None or t["turn"] == turn for q in t["queries"] if q["ran"]]


def shown_numbers(queries):
    return set().union(*[i["numbers"] for q in queries for i in q["shown"]] or [set()])


# ----------------------------------------------------------------------------- the numbers of each gold answer
def gold_numbers(questions, gold, sessions):
    """For each question, the numbers of its gold answer under each definition, and the numbers that do not count for it: those that
    the user gave (`user`) and those that any text about the question clearly uses as an identifier (`ids`)."""
    asked = {}
    for s in sessions:
        asked.setdefault(s["id"], []).extend(q["query"] for t in s["turns"] for q in t["queries"])
    out = {}
    for q, question in questions.items():
        g = gold[q]
        facts = gold_facts(g)
        full = g["best_answer"] + " " + " ".join(f["fact"] for _, _, f in facts)
        note, user = question.get("probe") or "", question_numbers(question["question"])
        ids = set()
        for text in [question["question"], full, note, " ".join(g.get("harmful_errors") or [])] + asked.get(q, []) + list(g.get("reference_queries") or []):
            ids |= identifier_numbers(text)
        drop = user | ids
        out[q] = {"user": user, "ids": ids, "drop": drop, "all": all_numbers(full),
                  "loose_any": loose_numbers(full), "strict_any": strict_numbers(full) - ids,            # with the user's own numbers: for chance
                  "loose": loose_numbers(full) - user, "strict": strict_numbers(full) - drop, "distinctive": distinctive(strict_numbers(full) - drop),
                  "note": strict_numbers(note) - drop, "by_fact": {(k, i): strict_numbers(f["fact"]) - drop for k, i, f in facts}}
    return out
