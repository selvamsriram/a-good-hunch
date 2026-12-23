"""The agent loop, with a scripted model and a scripted search service. No network."""
import json
import unittest
from unittest import mock

from hunch import agent


def page(n):
    return {"url": f"https://example.org/{n}", "title": f"Page {n}", "publishedDate": "2026-01-02T00:00:00Z", "text": "t" * 20000, "highlights": [f"passage {n}"], "summary": f"summary {n}"}


class Scripted:
    """A model that asks the given lists of queries, one list per turn, and then answers."""
    def __init__(self, turns):
        self.turns, self.requests = list(turns), []

    def __call__(self, deployment):
        return self

    def create(self, **body):
        self.requests.append(body)
        n = len(self.requests)
        if self.turns and body["tool_choice"] != "none":
            out = [{"type": "function_call", "call_id": f"c{n}-{i}", "arguments": json.dumps({"query": q})} for i, q in enumerate(self.turns.pop(0))]
        else:
            out = [{"type": "message", "content": [{"type": "output_text", "text": "Done [[cite:S01]]."}]}]
        return {"id": f"r{n}", "output": out, "status": "completed"}, 0.0


def session(turns, arm="text"):
    model, asked = Scripted(turns), []

    def search(query, summary=False):
        asked.append((query, summary))
        return {"query": query, "response": {"results": [page(n) for n in range(10)]}, "cache_file": "x.json"}

    with mock.patch.object(agent, "Model", model):
        return agent.run_agent("m", arm, "question?", "December 13, 2026", search=search), model, asked


class Agent(unittest.TestCase):
    def test_three_searches_a_turn(self):
        t, model, asked = session([["a", "b", "c", "d", "e"]])
        self.assertEqual([q for q, _ in asked], ["a", "b", "c"])
        self.assertEqual(t["steps"][0]["queries"], ["a", "b", "c", "d", "e"])                 # every query is recorded, run or not
        self.assertIn("at most 3", model.requests[1]["input"][3]["output"])

    def test_six_searches_a_session_then_an_answer(self):
        t, model, asked = session([["a", "b", "c"], ["d", "e", "f"], ["g"]])
        self.assertEqual(len(asked), 6)
        self.assertEqual([r["tool_choice"] for r in model.requests], ["required", "auto", "none"])
        self.assertEqual((t["status"], t["answer"]), ("ok", "Done [[cite:S01]]."))

    def test_forms(self):
        record = {"query": "q", "response": {"results": [page(n) for n in range(10)]}}
        for arm, pages, length in (("text", 5, 10000), ("broad", 10, 15000), ("text_highlights", 5, 10000)):
            shown = json.loads(agent.render_results(arm, record, {}))["results"]
            self.assertEqual((len(shown), len(shown[0]["text"])), (pages, length))
        self.assertEqual(set(json.loads(agent.render_results("summary", record, {}))["results"][0]), {"source_id", "title", "url", "published_date", "summary"})

    def test_a_page_is_shown_once(self):
        ids, record = {}, {"query": "q", "response": {"results": [page(1)]}}
        first, again = (json.loads(agent.render_results("text", record, ids))["results"][0] for _ in range(2))
        self.assertIn("text", first)
        self.assertEqual((again["source_id"], "text" in again, "note" in again), ("S01", False, True))

    def test_only_the_summary_form_asks_for_summaries(self):
        self.assertEqual({a: session([["q"]], a)[2][0][1] for a in agent.ARMS}, {a: a == "summary" for a in agent.ARMS})


if __name__ == "__main__":
    unittest.main()
