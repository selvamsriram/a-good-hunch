"""The shared files agree with each other, and hold nothing that came back from the search service."""
import json
import subprocess
import unittest

import numpy as np

from analysis import from_shared_data, make_tables
from hunch.paths import FIRST_TURNS, NUMBERS, QUESTIONS, RESULTS, ROOT

N = json.loads(NUMBERS.read_text())
SESSIONS = [json.loads(line) for line in FIRST_TURNS.read_text().splitlines()]


def strings(v):
    return [v] if isinstance(v, str) else [s for x in (v.values() if isinstance(v, dict) else v) for s in strings(x)] if isinstance(v, (dict, list)) else []


class SharedData(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(QUESTIONS.read_text().splitlines()), 75)
        self.assertEqual((len(SESSIONS), sum(len(s["queries"]) for s in SESSIONS)), (N["meta"]["sessions"], N["meta"]["first_turn_queries"]))
        self.assertEqual(sum(len(s["queries"]) - s["ran"] for s in SESSIONS), N["setup"]["first_turn_not_run"]["queries"])
        for m, mean in N["setup"]["first_turn_queries"].items():
            self.assertAlmostEqual(np.mean([len(s["queries"]) for s in SESSIONS if s["model"] == m]), mean)

    def test_result_against_the_designers_notes(self):
        found, n = from_shared_data.rates()
        published = N["first_turns"]["against_the_designers_note"]
        self.assertEqual(n, published["questions"])
        for m, rate in found.items():
            self.assertAlmostEqual(rate, published[m]["est"])

    def test_tables_are_current(self):
        self.assertEqual((RESULTS / "tables" / "forms.tex").read_text(), make_tables.by_form())
        self.assertEqual((RESULTS / "tables" / "shown.tex").read_text(), make_tables.forms_of_results())

    def test_no_search_results(self):
        self.assertEqual({k for s in SESSIONS for k in s}, {"question", "model", "arm", "queries", "ran"})
        written = {q for s in SESSIONS for q in s["queries"]}
        long = [s for s in strings(N) if len(s) > 60]
        self.assertTrue(all(s in written for s in long), long)                              # the only long strings are queries
        self.assertFalse([s for s in strings(N) if "http" in s])
        try:
            files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a git checkout")
        self.assertFalse([f for f in files if f.startswith("data/collected") or f.endswith(("fig_teaser.pdf", "cases.tex", ".pkl")) or f == ".env"])


if __name__ == "__main__":
    unittest.main()
