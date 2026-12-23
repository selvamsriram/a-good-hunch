"""Write data/first_turns.jsonl: the queries of every first turn. Models wrote them before any search ran, so they contain nothing from
the search service. Later queries are left out, because their writers had seen results.

    python3 -m collect.share_first_turns"""
import json

from analysis.sessions import EXCLUDED, MODEL_NAME
from hunch.paths import FIRST_TURNS, SESSIONS


def main():
    rows = []
    for path in sorted(SESSIONS.glob("*.json")):
        if path.stem == EXCLUDED:
            continue
        t, (question, model, arm) = json.loads(path.read_text()), path.stem.split("__")
        assert t["steps"][0]["turn"] == 1 and "output" not in t["steps"][0]
        rows.append({"question": question, "model": MODEL_NAME[model], "arm": arm, "queries": [(q or "").strip() for q in t["steps"][0]["queries"]], "ran": sum(s["turn"] == 1 for s in t["searches"])})
    FIRST_TURNS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(len(rows), "sessions,", sum(len(r["queries"]) for r in rows), "queries")


if __name__ == "__main__":
    main()
