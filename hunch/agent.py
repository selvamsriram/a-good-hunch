"""The search agent: the model client, the search client with a disk cache, the five forms of results and the agent loop.

A session is one question, one model and one form of results. The agent has one tool, `search_web`. Every search asks the service for
page text and highlights, and for summaries when the form shows them, and is stored under its query. A repeated query therefore
returns the same pages, and what an agent saw can be rebuilt exactly.

Keys are read from .env (see .env.example). They are sent only as request headers, and never printed or stored.
"""
import hashlib
import json
import os
import re
import threading
import time
import urllib.parse
from pathlib import Path

import requests

from hunch.paths import ENV_FILE, SEARCHES

RESPONSES_API_VERSION = "2025-04-01-preview"


# ----------------------------------------------------------------------------- credentials
def read_env(path=ENV_FILE):
    values = {}
    for line in Path(path).read_text().splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if m and not line.lstrip().startswith("#"):
            values[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return values


def load_models():
    """Deployment name -> {url, key}. Each model has <NAME>_URI, <NAME>_KEY and <NAME>_DEPLOYMENT in .env."""
    values, models = read_env(), {}
    for name in sorted({k[:-4] for k in values if k.endswith("_URI")}):
        uri, key = values.get(name + "_URI", ""), values.get(name + "_KEY", "")
        if not uri or not key:
            continue
        host = urllib.parse.urlsplit(uri).netloc
        deployment = values.get(name + "_DEPLOYMENT") or name.lower().replace("_", "-")
        models[deployment] = {"url": f"https://{host}/openai/responses?api-version={RESPONSES_API_VERSION}", "key": key}
    return models


# ----------------------------------------------------------------------------- model client


class Model:
    def __init__(self, deployment, timeout=600):
        target = load_models()[deployment]
        self.deployment, self._url, self._key, self.timeout = deployment, target["url"], target["key"], timeout

    def create(self, **body):
        """POST one Responses API request. Returns (response_json, seconds). Retries 429 and 5xx."""
        body = {"model": self.deployment, **body}
        delay = 5.0
        for attempt in range(8):
            started = time.time()
            try:
                r = requests.post(self._url, json=body, timeout=self.timeout,
                                  headers={"api-key": self._key, "content-type": "application/json"})
            except requests.RequestException as exc:
                if attempt == 7:
                    raise RuntimeError(f"{self.deployment}: {type(exc).__name__}") from None
                time.sleep(delay)
                delay = min(delay * 2, 90)
                continue
            if r.status_code == 200:
                return r.json(), time.time() - started
            if r.status_code in (408, 429, 500, 502, 503, 504) and attempt < 7:
                wait = float(r.headers.get("retry-after") or 0)
                time.sleep(max(wait, delay))
                delay = min(delay * 2, 90)
                continue
            raise RuntimeError(f"{self.deployment}: HTTP {r.status_code}: {r.text[:600]}")


def output_text(resp):
    parts = []
    for item in resp.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    parts.append(c.get("text", ""))
    return "\n".join(parts).strip()


def function_calls(resp):
    return [i for i in resp.get("output", []) if i.get("type") == "function_call"]


def usage_of(resp):
    u = resp.get("usage") or {}
    return {
        "input_tokens": u.get("input_tokens", 0),
        "cached_tokens": (u.get("input_tokens_details") or {}).get("cached_tokens", 0),
        "output_tokens": u.get("output_tokens", 0),
        "reasoning_tokens": (u.get("output_tokens_details") or {}).get("reasoning_tokens", 0),
    }


# ----------------------------------------------------------------------------- the search service, with a disk cache
EXA_REQUEST = {
    "type": "auto",
    "numResults": 10,
    # Highlights are capped so that form stays small; Exa's uncapped default ran from 250 to 9,000 characters.
    "contents": {"text": {"maxCharacters": 15000}, "highlights": {"maxCharacters": 1200}},
}
# Summaries are billed per page and are most of a search's cost, so they are requested only when
# the form shows them. Some stored searches carry all three.
EXA_SUMMARY = {"summary": {}}
_exa_locks, _exa_locks_guard = {}, threading.Lock()

# Exa is rate limited per second. Every uncached request in this process passes through one gate
# that spaces request starts 1/EXA_QPS apart; a 429 holds the gate shut for all threads.
EXA_QPS = float(os.environ.get("EXA_QPS", "2"))
_exa_gate, _exa_next = threading.Lock(), [0.0]
exa_stats = {"requests": 0, "cache_hits": 0, "rate_limited": 0, "retries": 0, "out_of_credits": False}


class ExaOutOfCredits(RuntimeError):
    """Exa answered 402: the account has no credits left. Waiting does not help; the run should stop."""


def _exa_wait():
    with _exa_gate:
        now = time.time()
        start = max(now, _exa_next[0])
        _exa_next[0] = start + 1.0 / EXA_QPS
    time.sleep(max(0.0, start - now))


def _exa_hold(seconds):
    with _exa_gate:
        _exa_next[0] = max(_exa_next[0], time.time() + seconds)


def normalize_query(query):
    return re.sub(r"\s+", " ", query).strip().lower()


def exa_search(query, summary=False):
    """One Exa search with text and highlights for 10 results, plus summaries if `summary`.

    Cached by normalized query. A record fetched with summaries is kept apart (<key>.s.json) and
    also serves later requests that do not need them. The returned record names the cache file it
    came from, which the trace stores so that what an agent saw can be rebuilt exactly."""
    key = hashlib.sha256(normalize_query(query).encode()).hexdigest()[:24]
    plain, full = SEARCHES / f"{key}.json", SEARCHES / f"{key}.s.json"
    with _exa_locks_guard:
        lock = _exa_locks.setdefault(key, threading.Lock())
    with lock:
        for path in ((full, plain) if summary else (plain, full)):
            if path.exists():
                record = json.loads(path.read_text())
                if not summary or "summary" in record["request"]["contents"]:
                    exa_stats["cache_hits"] += 1
                    record["cache_file"] = path.name
                    return record
        if exa_stats["out_of_credits"]:
            raise ExaOutOfCredits("Exa: no credits left (not retried)")
        path = full if summary else plain
        body = {"query": query, **EXA_REQUEST, "contents": {**EXA_REQUEST["contents"], **(EXA_SUMMARY if summary else {})}}
        api_key = read_env()["EXA_API_KEY"]
        delay, tries = 5.0, 12
        for attempt in range(tries):
            _exa_wait()
            started = time.time()
            exa_stats["requests"] += 1
            try:
                r = requests.post("https://api.exa.ai/search", json=body, timeout=120,
                                  headers={"x-api-key": api_key, "content-type": "application/json"})
            except requests.RequestException as exc:
                if attempt == tries - 1:
                    raise RuntimeError(f"Exa: {type(exc).__name__}") from None
                exa_stats["retries"] += 1
                _exa_hold(delay)
                delay = min(delay * 2, 120)
                continue
            if r.status_code == 200:
                break
            if r.status_code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                exa_stats["retries"] += 1
                exa_stats["rate_limited"] += r.status_code == 429
                try:
                    asked = float(r.headers.get("retry-after") or 0)
                except ValueError:
                    asked = 0.0
                _exa_hold(max(asked, delay))
                delay = min(delay * 2, 120)
                continue
            if r.status_code == 402:
                exa_stats["out_of_credits"] = True
                raise ExaOutOfCredits("Exa: HTTP 402, no credits left")
            raise RuntimeError(f"Exa: HTTP {r.status_code}: {r.text[:400]}")
        record = {"query": query, "request": body, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                  "seconds": round(time.time() - started, 2), "response": r.json()}
        SEARCHES.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, ensure_ascii=False))
        record["cache_file"] = path.name
        return record


# ----------------------------------------------------------------------------- the five forms of results
# name -> (pages shown, fields shown, text cap in characters). The code calls a form an "arm".
ARMS = {
    "highlights": (5, ("highlights",), None),               # passages that the service copies out of the page
    "summary": (5, ("summary",), None),                     # the service's model writes a summary for the query
    "text": (5, ("text",), 10000),                          # page text
    "text_highlights": (5, ("highlights", "text"), 10000),  # both
    "broad": (10, ("text",), 15000),                        # long page text: twice the pages, longer text
}


def render_results(arm, record, source_ids):
    """Turn one stored response into what the agent sees under this form. `source_ids` maps address -> S01, S02, ... for the
    session. A page that the session has already seen keeps its id and is not repeated in full."""
    count, fields, cap = ARMS[arm]
    shown = []
    for result in (record["response"].get("results") or [])[:count]:
        url = result.get("url") or ""
        repeat = url in source_ids
        sid = source_ids.setdefault(url, f"S{len(source_ids) + 1:02d}")
        item = {"source_id": sid, "title": result.get("title"), "url": url,
                "published_date": (result.get("publishedDate") or "")[:10] or None}
        if repeat:
            item["note"] = "Already returned by an earlier search in this conversation; content not repeated."
        else:
            for field in fields:
                value = result.get(field)
                if field == "text":
                    value = (value or "")[:cap]
                item[field] = value if value else ([] if field == "highlights" else "")
        shown.append(item)
    return json.dumps({"query": record["query"], "results": shown}, ensure_ascii=False, indent=1)


# ----------------------------------------------------------------------------- agent loop
SYSTEM_PROMPT = """You are the answer agent inside a production AI search product. You have one tool: `search_web`.

Always search the web at least once before answering. Use additional searches when the first result set does not cover the user's question. A single turn may contain more than one independent `search_web` call when the question has multiple aspects.

The tool returns ordered web search results. Every result contains an opaque `source_id`, a title, a URL, and the content returned by the search API. Ground the answer only in those tool results. Do not claim to have opened or inspected anything that the tool did not return.

When enough evidence is available, answer the user directly. Attach citations to the factual claims they support using exactly `[[cite:SOURCE_ID]]`. Cite only source IDs that appeared in tool results. Prefer concise synthesis over a list of sources, preserve important caveats, and make uncertainty explicit when the retrieved evidence is incomplete or conflicting.

Today's date is {today}."""

SEARCH_TOOL = {
    "type": "function",
    "name": "search_web",
    "description": "Search the web. Returns ordered results with a source_id, title, URL and page content.",
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "The web search query."}},
        "required": ["query"],
        "additionalProperties": False,
    },
    "strict": True,
}

# max_output_tokens counts reasoning tokens too; 8000 leaves room on the calculation questions.
LIMITS = {"max_model_turns": 5, "max_search_calls_per_turn": 3, "max_total_search_calls": 6, "max_output_tokens": 8000}


def run_agent(deployment, arm, question, today, limits=LIMITS, search=exa_search):
    """One session: one question, one model, one form. Returns everything that was sent and received, as a dict."""
    model = Model(deployment)
    source_ids, steps, searches = {}, [], []
    totals = {"input_tokens": 0, "cached_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0}
    started = time.time()
    request = {
        "instructions": SYSTEM_PROMPT.format(today=today),
        "input": [{"role": "user", "content": question}],
        "tools": [SEARCH_TOOL],
        "tool_choice": "required",
        "max_output_tokens": limits["max_output_tokens"],
    }
    answer, status = "", "ok"
    for turn in range(1, limits["max_model_turns"] + 1):
        resp, seconds = model.create(**request)
        usage = usage_of(resp)
        for k in totals:
            totals[k] += usage[k]
        calls = function_calls(resp)
        steps.append({"turn": turn, "seconds": round(seconds, 2), "usage": usage, "status": resp.get("status"),
                      "incomplete": resp.get("incomplete_details"),
                      "queries": [json.loads(c.get("arguments") or "{}").get("query") for c in calls],
                      "text": output_text(resp)})
        if not calls:
            answer = output_text(resp)
            if not answer:
                status = "empty_answer"
            break
        outputs = []
        for n, call in enumerate(calls):
            query = (json.loads(call.get("arguments") or "{}").get("query") or "").strip()
            if n >= limits["max_search_calls_per_turn"]:
                out = "Not run: at most %d searches per turn." % limits["max_search_calls_per_turn"]
            elif len(searches) >= limits["max_total_search_calls"]:
                out = "Not run: search limit reached. Answer with the evidence you already have."
            elif not query:
                out = "Not run: empty query."
            else:
                record = search(query, summary="summary" in ARMS[arm][1])
                out = render_results(arm, record, source_ids)
                searches.append({"turn": turn, "query": query, "tool_output_chars": len(out), "cache_file": record.get("cache_file"),
                                 "exa_cost": (record["response"].get("costDollars") or {}).get("total")})
            outputs.append({"type": "function_call_output", "call_id": call["call_id"], "output": out})
        last = turn + 1 >= limits["max_model_turns"] or len(searches) >= limits["max_total_search_calls"]
        request = {
            "instructions": SYSTEM_PROMPT.format(today=today),
            "previous_response_id": resp["id"],
            "input": outputs,
            "tools": [SEARCH_TOOL],
            "tool_choice": "none" if last else "auto",
            "max_output_tokens": limits["max_output_tokens"],
        }
    else:
        status = "no_answer_within_turns"
    return {
        "model": deployment, "arm": arm, "question": question, "answer": answer, "status": status,
        "sources": {sid: url for url, sid in source_ids.items()},
        "searches": searches, "steps": steps, "usage": totals,
        "tool_output_chars": sum(s["tool_output_chars"] for s in searches),
        "seconds": round(time.time() - started, 2),
    }
