"""Record the sessions: every question with every model and every form of results. One file per session; running it again resumes.

    python3 -m collect.run_sessions                                  # all 1,500 sessions
    python3 -m collect.run_sessions --questions FP01,MH04 --models gpt-6-luna

This costs money: it calls the four models and the search service. Sessions run question by question, in an order that rotates through
the question types, with models and forms shuffled inside each question. So all sessions of a question search the web within the same
few minutes, and a run that stops early leaves whole questions. Searches are spaced by EXA_QPS (default 2 a second).
"""
import argparse
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from hunch import agent
from hunch.paths import COLLECTED, QUESTIONS, SESSIONS

MODELS = ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-astra", "gpt-6.2-sol"]
TODAY = "December 13, 2026"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="")
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--arms", default=",".join(agent.ARMS))
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    wanted = set(filter(None, args.questions.split(",")))
    questions = [json.loads(l) for l in QUESTIONS.read_text().splitlines() if l.strip()]
    questions = [q for q in questions if not wanted or q["id"] in wanted]
    out, errors = SESSIONS, COLLECTED / "session_errors"
    for folder in (out, errors):
        folder.mkdir(parents=True, exist_ok=True)

    cells = []
    for q in questions:
        for m in args.models.split(","):
            for a in args.arms.split(","):
                path = out / f"{q['id']}__{m}__{a}.json"
                if not path.exists():
                    cells.append((q, m, a, path))
    rng = random.Random(20261213)
    by_type = {}
    for q in questions:
        by_type.setdefault(q["type"], []).append(q["id"])
    for ids in by_type.values():
        rng.shuffle(ids)
    order = [ids[i] for i in range(max(map(len, by_type.values()), default=0)) for ids in by_type.values() if i < len(ids)]
    rank = {qid: i for i, qid in enumerate(order)}
    rng.shuffle(cells)
    cells.sort(key=lambda c: rank[c[0]["id"]])  # stable sort: the shuffle survives inside each question
    print(f"{len(cells)} sessions to run over {len({c[0]['id'] for c in cells})} questions", flush=True)

    def work(cell):
        q, m, a, path = cell
        if agent.exa_stats["out_of_credits"]:  # do not spend tokens on sessions that cannot search
            return None
        try:
            trace = agent.run_agent(m, a, q["question"], TODAY)
        except agent.ExaOutOfCredits:
            return f"STOPPED {path.stem}: Exa is out of credits"
        except Exception as exc:  # recorded apart, so that running again retries the session
            (errors / path.name).write_text(json.dumps({"error": str(exc)[:1500]}))
            return f"ERROR {path.stem}: {str(exc)[:200]}"
        trace.update(id=q["id"], type=q["type"])
        path.write_text(json.dumps(trace, ensure_ascii=False, indent=1))
        u = trace["usage"]
        return (f"{path.stem}: {trace['status']} | {len(trace['searches'])} searches | "
                f"{u['input_tokens']} in / {u['output_tokens']} out | {trace['seconds']}s | {len(trace['answer'])} chars")

    started, done = time.time(), 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(work, c) for c in cells]):
            done += 1
            if future.result():
                print(future.result(), flush=True)
            if done % 50 == 0:
                print(f"--- {done}/{len(cells)} sessions, {(time.time() - started) / 60:.1f} min, exa {agent.exa_stats}", flush=True)
    written = len(list(out.glob("*.json")))
    print(f"finished: {written} sessions on disk after {(time.time() - started) / 60:.1f} min; exa {agent.exa_stats}", flush=True)
    if agent.exa_stats["out_of_credits"]:
        print("EXA OUT OF CREDITS: the run stopped early. Run the same command again to resume.", flush=True)


if __name__ == "__main__":
    main()
