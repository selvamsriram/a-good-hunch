"""Which pages did Sol have when it wrote the gold answer of a question? Those of its four searches, which are stored like all others."""
import hashlib
import json
import re

from hunch.paths import SEARCHES


def gold_pages(questions, gold):
    """question -> set of addresses"""
    out = {}
    for q in questions:
        out[q] = set()
        for query in dict.fromkeys([questions[q]["question"], *gold[q]["reference_queries"]]):
            key = hashlib.sha256(re.sub(r"\s+", " ", query).strip().lower().encode()).hexdigest()[:24]
            stored = next(SEARCHES / n for n in (key + ".json", key + ".s.json") if (SEARCHES / n).exists())
            out[q] |= {x["url"] for x in json.loads(stored.read_text())["response"]["results"]}
        assert len(out[q]) == gold[q]["reference_docs"], q
    return out
