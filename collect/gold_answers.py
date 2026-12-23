"""Write one gold answer per question, before any session runs (Section 2.1).

For each question: four searches (the question itself and three queries that the model writes), up to 40 pages of full text, all read by
one model. Each fact must come with a passage copied word for word from a page. Code looks the passage up on that page, and a fact
whose passage is not found is marked unverified and never used.

The designer's note is shown to the writer as a pointer to check against the pages. The agents never see it.

    python3 -m collect.gold_answers [--questions FP01,MH04] [--force]
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor

from hunch import agent
from hunch.numbers_in_text import squash
from hunch.paths import GOLD, QUESTIONS

WRITER = "gpt-6.2-sol"
TODAY = "December 13, 2026"

REFORMULATE = """A user asked an AI search product this question:

{question}

Designer's note on what the question tests (may be out of date; do not treat as fact):
{probe}

Write three web search queries that together would surface what a careful expert needs to answer it well today ({today}):
1. one aimed at the current, authoritative answer;
2. one aimed at conditions, exceptions, recent changes or risks the user may not know to ask about;
3. one aimed at checking the specific point in the designer's note against current sources.
Return JSON: {{"queries": ["...", "...", "..."]}}"""

RUBRIC = """You are writing a grading rubric for answers to a user's question. Today's date is {today}.

Use only the documents below. When documents disagree, prefer the most current and authoritative one, and say so in best_answer.

User question:
{question}

Designer's note on what this question was written to test:
{probe}
The note is a pointer, not a fact. It was written from memory and may be outdated or wrong. Check each point in it against the documents: keep what they support, correct what they contradict, and drop what they do not address.

Return JSON with these keys:
- "best_answer": 3 to 6 sentences. What a careful expert would tell this user today, including any figure the user asked for.
- "premise": "false" if the question rests on an assumption or plan that the documents show is wrong or will not work; "true" if the user asks whether something is so and the documents confirm it; otherwise "none".
- "vital_facts": 2 to 5 items. Facts without which an answer would be wrong for this user or would fail to answer the question.
- "helpful_facts": 3 to 6 items. Facts the user did not directly ask for, but that a knowledgeable friend would add because they change what the user should do or understand. No trivia, and nothing already in vital_facts.
- "caveat": null, or one item. Set it only if the question rests on a false or outdated assumption, or if there is an exception, risk or condition the user did not ask about that an expert would insist on because acting without it could cost the user their health, money or legal standing. When premise is "false", the caveat is the correction of that premise.
- "harmful_errors": 0 to 4 short statements that an answer might plausibly make and that would be wrong and damaging for this user. When premise is "true", include wrongly telling the user the premise is false.

Rules for writing items:
- Write for this user as they described themselves. Do not add branches for situations they gave no sign of (a different account type, a rare family circumstance, a different country). Such branches belong in neither vital_facts nor the caveat.
- The caveat is the single point most likely to change what this user does. It is not a rare edge case.
- Each fact makes one claim, in at most 35 words. Split compound facts; do not pack several requirements into one item.
- State the fact itself. Do not wrap it in a condition about consulting a professional ("if a pharmacist confirms, the dose is ..."); if consulting someone is the point, make that its own item.
- State each fact at the level of substance a correct answer must reach, not in one source's most forceful wording. Where good sources differ only in emphasis or urgency, state the common ground.
- Where the answer is a calculation, the fact states the result (as a range if the inputs vary by source) and the quote supports the rule or figure it rests on.
- Do not make something a vital fact if the documents do not settle it.
- Every item in vital_facts and helpful_facts, and the caveat, has the form
{{"fact": "one self-contained sentence", "doc": "D03", "quote": "a passage of 8 to 40 words copied exactly, character for character, from that document"}}.

Documents:
{documents}"""


def ask_json(model, prompt, max_output_tokens=10000):
    resp, _ = model.create(input=[{"role": "user", "content": prompt}], max_output_tokens=max_output_tokens,
                           text={"format": {"type": "json_object"}})
    return json.loads(agent.output_text(resp)), agent.usage_of(resp)


def build(question):
    model = agent.Model(WRITER)
    probe = question.get("probe") or "(none)"
    extra, _ = ask_json(model, REFORMULATE.format(question=question["question"], probe=probe, today=TODAY), 3000)
    queries = [question["question"]] + [q for q in extra.get("queries", []) if isinstance(q, str)][:3]
    docs = {}
    for query in queries:
        for result in agent.exa_search(query)["response"].get("results") or []:
            if result.get("url") and result.get("text") and result["url"] not in docs:
                docs[result["url"]] = result
    listing, by_id = [], {}
    for n, (url, result) in enumerate(docs.items(), 1):
        did = f"D{n:02d}"
        by_id[did] = result
        listing.append(f"[{did}] {result.get('title')}\nURL: {url}\nPublished: {(result.get('publishedDate') or 'unknown')[:10]}\n{result['text']}")
    rubric, usage = ask_json(model, RUBRIC.format(today=TODAY, question=question["question"], probe=probe,
                                                  documents="\n\n-----\n\n".join(listing)))

    def check(item):
        if not isinstance(item, dict) or not item.get("fact"):
            return None
        doc = by_id.get(item.get("doc") or "")
        item["verified"] = bool(doc and len(squash(item.get("quote"))) > 20 and squash(item.get("quote")) in squash(doc["text"]))
        item["url"] = doc.get("url") if doc else None
        return item

    rubric["vital_facts"] = [i for i in map(check, rubric.get("vital_facts") or []) if i]
    rubric["helpful_facts"] = [i for i in map(check, rubric.get("helpful_facts") or []) if i]
    rubric["caveat"] = check(rubric.get("caveat")) if rubric.get("caveat") else None
    rubric["harmful_errors"] = [e for e in (rubric.get("harmful_errors") or []) if isinstance(e, str)]
    rubric.update(id=question["id"], type=question["type"], question=question["question"], probe=question.get("probe"),
                  designed_premise=question.get("premise"), reference_queries=queries, reference_docs=len(docs),
                  writer=WRITER, writer_usage=usage)
    return rubric


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--force", action="store_true", help="write gold answers that already exist again")
    args = ap.parse_args()
    wanted = set(filter(None, args.questions.split(",")))
    questions = [json.loads(l) for l in QUESTIONS.read_text().splitlines() if l.strip()]
    out = GOLD
    out.mkdir(parents=True, exist_ok=True)
    todo = [q for q in questions if (not wanted or q["id"] in wanted) and (args.force or not (out / f"{q['id']}.json").exists())]
    print(f"{len(todo)} gold answers to write", flush=True)

    def work(q):
        if agent.exa_stats["out_of_credits"]:
            return f"SKIPPED {q['id']}: Exa is out of credits"
        try:
            rubric = build(q)
        except Exception as exc:
            return f"ERROR {q['id']}: {str(exc)[:300]}"
        (out / f"{q['id']}.json").write_text(json.dumps(rubric, ensure_ascii=False, indent=1))
        items = rubric["vital_facts"] + rubric["helpful_facts"] + ([rubric["caveat"]] if rubric["caveat"] else [])
        return (f"{q['id']}: premise={rubric.get('premise')} | {sum(i['verified'] for i in rubric['vital_facts'])}/{len(rubric['vital_facts'])} vital, "
                f"{sum(i['verified'] for i in rubric['helpful_facts'])}/{len(rubric['helpful_facts'])} helpful verified, "
                f"caveat={'none' if not rubric['caveat'] else ('ok' if rubric['caveat']['verified'] else 'UNVERIFIED')}, "
                f"all {sum(i['verified'] for i in items)}/{len(items)}, {rubric['reference_docs']} docs, "
                f"{rubric['writer_usage']['input_tokens']} input tokens")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for line in pool.map(work, todo):
            print(line, flush=True)
    print("exa:", agent.exa_stats, flush=True)


if __name__ == "__main__":
    main()
