"""One result of the paper from the shared files alone, without gold answers or search results.

Each question came with a designer's note on what a good answer contains. None of the four models wrote the notes. They are in data/questions.jsonl, and the queries that
the agents wrote before any search are in data/first_turns.jsonl. This script counts the sessions whose first turn contains a number from
the note that the user did not give (Section 3.1).

    python3 -m analysis.from_shared_data"""
import collections
import json

import numpy as np

from hunch.numbers_in_text import identifier_numbers, question_numbers, strict_numbers
from hunch.paths import FIRST_TURNS, NUMBERS, QUESTIONS

MODELS = ["Luna", "Terra", "Sol", "Astra"]


def rates():
    """({model: share of sessions, averaged over questions}, number of questions whose note has a number)"""
    questions = {q["id"]: q for q in map(json.loads, QUESTIONS.read_text().splitlines())}
    sessions = [json.loads(line) for line in FIRST_TURNS.read_text().splitlines()]
    drop = {q: question_numbers(x["question"]) | identifier_numbers(x["question"]) | identifier_numbers(x["probe"]) for q, x in questions.items()}
    for s in sessions:
        drop[s["question"]] = drop[s["question"]].union(*map(identifier_numbers, s["queries"]))
    note = {q: strict_numbers(x["probe"]) - drop[q] for q, x in questions.items()}
    hits = collections.defaultdict(list)
    for s in sessions:
        q = s["question"]
        if note[q]:
            hits[s["model"], q].append(bool(set().union(*map(strict_numbers, s["queries"])) & note[q]))
    return {m: float(np.mean([np.mean(v) for (model, _), v in hits.items() if model == m])) for m in MODELS}, sum(map(bool, note.values()))


def main():
    published = json.loads(NUMBERS.read_text())["first_turns"]["against_the_designers_note"]
    found, n = rates()
    print(f"Sessions whose first turn contains a number from the designer's note ({n} questions)")
    for m in MODELS:
        print(f"  {m:6} {100 * found[m]:.1f}%   results/numbers.json: {100 * published[m]['est']:.1f}%")


if __name__ == "__main__":
    main()
