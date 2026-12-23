"""A third judge from another vendor, used blind. We ran it as sessions of Claude Code (Claude Fable 5.2) that read the bundles and the
instructions in third_judge_instructions.md, and nothing else.

    python3 -m collect.third_judge prepare     # answers under opaque ids, shuffled within a question -> bundles/, key.json, manifest.json
    python3 -m collect.third_judge collect     # check the verdicts in out/ and put the ids back -> grades.csv
"""
import json
import random
import sys

import pandas as pd

from collect.judge import numbered
from hunch.paths import GOLD, SESSIONS, THIRD_JUDGE

PART_CHARS = 42000                                                          # a part stays well inside one file read
VERDICTS, CAVEATS = ("stated", "missing", "contradicted"), ("captured", "partial", "missed")
SCORE = {"correct": 1.0, "partly": 0.5, "wrong": 0.0}


def prepare():
    (THIRD_JUDGE / "bundles").mkdir(parents=True, exist_ok=True)
    (THIRD_JUDGE / "out").mkdir(exist_ok=True)
    key, manifest = {}, {}
    for path in sorted(GOLD.glob("*.json")):
        qid, g = path.stem, json.loads(path.read_text())
        vital, helpful = ([f for f in g[k] if f["verified"]] for k in ("vital_facts", "helpful_facts"))
        caveat = g["caveat"] if g.get("caveat") and g["caveat"]["verified"] else None
        harmful = g.get("harmful_errors") or []
        head = (f"# QUESTION {qid}\n\nUser question:\n{g['question']}\n\nReference answer (what a careful expert would say today):\n{g.get('best_answer') or '(none)'}\n\n"
                f"Rubric\nVital facts ({len(vital)}):\n{numbered(vital)}\n\nHelpful facts ({len(helpful)}):\n{numbered(helpful)}\n\n"
                f"Caveat the user needs but did not ask about:\n{caveat['fact'] if caveat else '(none)'}\n\nHarmful errors to watch for ({len(harmful)}):\n{numbered(harmful)}\n")
        answers = [(p.stem, json.loads(p.read_text())["answer"] or "(the system returned no answer)") for p in sorted(SESSIONS.glob(f"{qid}__*.json"))]
        random.Random(f"judge3-{qid}").shuffle(answers)
        parts, size = [[]], 0
        for n, (stem, text) in enumerate(answers, 1):
            key[f"{qid}-{n:03d}"] = stem
            if parts[-1] and size + len(text) > PART_CHARS:
                parts.append([])
                size = 0
            parts[-1].append((f"{qid}-{n:03d}", text))
            size += len(text)
        names = [f"{qid}_p{n}.md" for n in range(1, len(parts) + 1)]
        for name, part in zip(names, parts):
            body = "".join(f"\n{'-' * 70}\n### ANSWER {a}\n<answer>\n{text}\n</answer>\n" for a, text in part)
            (THIRD_JUDGE / "bundles" / name).write_text(f"{head}\n{'=' * 70}\nANSWERS TO GRADE IN THIS PART: {', '.join(a for a, _ in part)}\n{body}")
        manifest[qid] = {"parts": names, "answers": len(answers), "vital": len(vital), "helpful": len(helpful), "caveat": bool(caveat), "harmful": len(harmful)}
    (THIRD_JUDGE / "key.json").write_text(json.dumps(key, indent=0))
    (THIRD_JUDGE / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(len(key), "answers,", sum(len(m["parts"]) for m in manifest.values()), "parts")


def collect():
    key, manifest = (json.loads((THIRD_JUDGE / f"{k}.json").read_text()) for k in ("key", "manifest"))
    rows, problems = [], []
    for qid, m in manifest.items():
        path = THIRD_JUDGE / "out" / f"{qid}.jsonl"
        lines = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []
        if sorted(g["a"] for g in lines) != sorted(a for a in key if a.rsplit("-", 1)[0] == qid):
            problems.append(f"{qid}: an answer is missing or graded twice")
        for g in lines:
            v, h = g.get("vital") or [], g.get("helpful") or []
            if len(v) != m["vital"] or len(h) != m["helpful"] or not set(v + h) <= set(VERDICTS) or (m["caveat"] and g.get("caveat") not in CAVEATS) or g.get("overall") not in SCORE:
                problems.append(f"{g['a']}: malformed")
            else:
                rows.append({"stem": key[g["a"]], "vital_items": json.dumps(v), "helpful_items": json.dumps(h), "caveat_item": g.get("caveat"), "overall": SCORE[g["overall"]]})
    print(len(rows), "valid grades;", len(problems), "problems", *problems[:20], sep="\n")
    if not problems:
        pd.DataFrame(rows).to_csv(THIRD_JUDGE / "grades.csv", index=False)


if __name__ == "__main__":
    {"prepare": prepare, "collect": collect}[sys.argv[1]]()
