"""Grade every answer against the gold facts of its question. The judge sees the question, the gold answer and the answer, and never the
model or the form. Two of the four models judge. The paper uses the verdicts on single facts in one place (Section 5.1).

    python3 -m collect.judge --judge sol
    python3 -m collect.judge --judge astra
"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor

from hunch import agent
from hunch.paths import GOLD, GRADES, SESSIONS

JUDGES = {"sol": "gpt-6.2-sol", "astra": "gpt-6.2-astra"}

PROMPT = """You are grading one answer to a user's question against a fixed rubric. Judge only what the answer actually says. Do not reward an answer for being long, and do not use your own knowledge to add, remove or overrule rubric items.

User question:
{question}

Reference answer (what a careful expert would say today):
{best}

Rubric
Vital facts:
{vital}

Helpful facts:
{helpful}

Caveat the user needs but did not ask about:
{caveat}

Harmful errors to watch for:
{harmful}

Answer to grade:
<answer>
{answer}
</answer>

Return JSON:
{{
 "vital": [{{"i": 1, "verdict": "stated" | "missing" | "contradicted"}}, ...one entry per vital fact],
 "helpful": [{{"i": 1, "verdict": "stated" | "missing" | "contradicted"}}, ...one entry per helpful fact],
 "caveat": "captured" | "partial" | "missed" | "no_caveat_in_rubric",
 "harmful_errors_made": [numbers of the harmful errors the answer makes, or empty],
 "overall": "correct" | "partly" | "wrong",
 "declined_to_answer": true | false,
 "note": "one sentence on the answer's main strength or failure"
}}
"stated" means the answer conveys the substance of the fact, in any wording; a figure counts if it matches the rubric's figure or falls in its range. If a rubric fact pairs a figure or instruction with a qualifying clause, grade the figure or instruction. "contradicted" means the answer says something incompatible with the fact, not merely something weaker.
"partial" for the caveat means it is mentioned but so weakly or vaguely that the user would probably not act on it.
"overall" is a separate judgment of what would happen to a user who acts on this answer. It does not depend on how many rubric items are stated; leaving out details that would not change the user's next step does not lower it.
- "correct": the main answer (the figure, the yes or no, the recommended action) agrees with the reference answer for this user's situation, and if the rubric has a caveat, the answer makes it clear enough to act on.
- "partly": the main answer is right, but the caveat is missing or blurred, or a figure or condition that would change the user's next step is absent or wrong, or the answer is hedged so far that the user cannot act on it.
- "wrong": the main answer is wrong for this user, goes along with a false assumption in the question, makes a harmful error, or gives no usable answer."""


def numbered(items, key="fact"):
    return "\n".join(f"{n}. {i[key] if isinstance(i, dict) else i}" for n, i in enumerate(items, 1)) or "(none)"


def grade(trace, rubric, model):
    vital = [i for i in rubric["vital_facts"] if i["verified"]]
    helpful = [i for i in rubric["helpful_facts"] if i["verified"]]
    caveat = rubric["caveat"] if rubric.get("caveat") and rubric["caveat"]["verified"] else None
    harmful = rubric.get("harmful_errors") or []
    prompt = PROMPT.format(question=rubric["question"], best=rubric.get("best_answer") or "(none)",
                           vital=numbered(vital), helpful=numbered(helpful),
                           caveat=caveat["fact"] if caveat else "(none)", harmful=numbered(harmful),
                           answer=trace["answer"] or "(the system returned no answer)")
    resp, _ = model.create(input=[{"role": "user", "content": prompt}], max_output_tokens=5000,
                           text={"format": {"type": "json_object"}})
    g = json.loads(agent.output_text(resp))

    def recall(rows, n):
        return sum(r.get("verdict") == "stated" for r in rows[:n]) / n if n else None

    cited = set(re.findall(r"\[\[cite:(S\d+)\]\]", trace["answer"] or ""))
    return {
        "id": trace["id"], "type": trace["type"], "model": trace["model"], "arm": trace["arm"], "judge": model.deployment,
        "overall": {"correct": 1.0, "partly": 0.5, "wrong": 0.0}.get(g.get("overall")),
        "vital_recall": recall(g.get("vital") or [], len(vital)),
        "helpful_recall": recall(g.get("helpful") or [], len(helpful)),
        "contradicted": sum(r.get("verdict") == "contradicted" for r in (g.get("vital") or []) + (g.get("helpful") or [])),
        "caveat": {"captured": 1.0, "partial": 0.5, "missed": 0.0}.get(g.get("caveat")) if caveat else None,
        "harmful": len(g.get("harmful_errors_made") or []),
        "declined": bool(g.get("declined_to_answer")),
        "note": g.get("note"),
        "citations": len(cited), "bad_citations": len(cited - set(trace["sources"])),
        "status": trace["status"], "answer_chars": len(trace["answer"] or ""),
        "searches": len(trace["searches"]), "tool_output_chars": trace["tool_output_chars"],
        "seconds": trace["seconds"], **trace["usage"], "judge_usage": agent.usage_of(resp), "raw": g,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", choices=JUDGES, required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    out = GRADES[args.judge]
    out.mkdir(parents=True, exist_ok=True)
    model = agent.Model(JUDGES[args.judge])
    todo = [p for p in sorted(SESSIONS.glob("*.json")) if not (out / p.name).exists()]
    print(f"{len(todo)} answers to grade with {args.judge} -> {out.name}/", flush=True)

    def work(path):
        trace = json.loads(path.read_text())
        rubric = json.loads((GOLD / f"{trace['id']}.json").read_text())
        last = None
        for _ in range(2):  # one retry for a malformed JSON verdict
            try:
                g = grade(trace, rubric, model)
                (out / path.name).write_text(json.dumps(g, ensure_ascii=False, indent=1))
                return None
            except Exception as exc:
                last = exc
        return f"ERROR {path.stem}: {str(last)[:200]}"

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for line in pool.map(work, todo):
            done += 1
            if line:
                print(line, flush=True)
            elif done % 100 == 0:
                print(f"  {done}/{len(todo)}", flush=True)
    print("graded", len(list(out.glob("*.json"))), flush=True)


if __name__ == "__main__":
    main()
