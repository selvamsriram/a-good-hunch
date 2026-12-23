"""Ask the search service for a summary of a fixed page, once for each version of the query. Running it again resumes: a stored response
is never requested a second time.

    python3 -m side_experiment.run             # 598 requests, plan in PLAN.md
    python3 -m side_experiment.run --repeat    # the 110 requests without a number, once more, plan in PLAN_REPEAT.md

This costs money (about $1.20 and $0.22 when we ran it). It stops at a fixed cost."""
import argparse
import hashlib
import json
import time

import requests

from hunch.agent import read_env
from hunch.paths import SIDE

VERSIONS, GAP, WAIT = ("neutral", "correct", "wrong", "competing"), 1.0, (429, 500, 502, 503, 504)


def jobs():
    for u in json.loads((SIDE / "units.json").read_text())["units"]:
        for kind in "SN":
            for url in u[kind]:
                queries = {**u["query"], **({"competing": u["query_competing"][url]} if kind == "S" and url in u["query_competing"] else {})}
                yield from ({"unit": u["id"], "page_kind": kind, "url": url, "version": v, "query": queries[v]} for v in VERSIONS if v in queries)


def file_name(job):
    return hashlib.sha256((job["url"] + "\n" + job["query"]).encode()).hexdigest()[:24] + ".json"


def cost(rec):
    return (rec["response"].get("costDollars") or {}).get("total", 0) or 0


def ask(body, key):
    """One request, sent again only if the service was busy. None if the run should stop."""
    delay = 5.0
    for _ in range(8):
        time.sleep(GAP)
        try:
            r = requests.post("https://api.exa.ai/contents", json=body, timeout=120, headers={"x-api-key": key, "content-type": "application/json"})
        except requests.RequestException as e:
            print("network error", type(e).__name__, flush=True)
        else:
            if r.status_code == 200:
                return r.json()
            if r.status_code not in WAIT:
                break
            delay = max(delay, float(r.headers.get("retry-after") or 0))
        time.sleep(delay)
        delay = min(delay * 2, 120)
    print("stopping: the service did not answer the request", flush=True)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", action="store_true")
    repeat = ap.parse_args().repeat
    out, cap = SIDE / ("raw_repeat" if repeat else "raw"), 0.25 if repeat else 2.90
    out.mkdir(parents=True, exist_ok=True)
    todo = {file_name(j): j for j in jobs() if not repeat or (j["page_kind"] == "S" and j["version"] == "neutral")}      # two units can share a request
    total = sum(cost(json.loads(p.read_text())) for p in out.glob("*.json"))
    left = [(n, j) for n, j in todo.items() if not (out / n).exists()]
    print(len(todo), "distinct requests,", len(todo) - len(left), f"already stored, ${total:.3f} spent", flush=True)
    key = read_env()["EXA_API_KEY"] if left else None
    for name, job in left:
        if total >= cap:
            print("stopping: cost cap reached", flush=True)
            return
        body = {"urls": [job["url"]], "text": {"maxCharacters": 15000}, "highlights": {"query": job["query"], "maxCharacters": 1200}, "summary": {"query": job["query"]}}
        response = ask(body, key)
        if response is None:
            return
        rec = {**job, "request": body, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "response": response}
        (out / name).write_text(json.dumps(rec, ensure_ascii=False))
        total += cost(rec)
    print(f"finished, ${total:.3f} spent", flush=True)


if __name__ == "__main__":
    main()
