"""What the summaries of the recorded sessions do with the agents' numbers (Section 4.1 and the end of Section 6).

A language model read every summary sentence that contains a miss, or a gold number that the session wrote, and gave it one label: `confirm` (states it as fact), `correct` (gives
another value), `disclaim` (says that the page does not state it), `premise` (treats it as the reader's own) or `other`. If sentences have
no label yet, this module writes them to labels/to_label.csv and stops."""
import re

import pandas as pd

from analysis.sessions import record, searches
from hunch.numbers_in_text import all_numbers
from hunch.paths import LABELS
from hunch.stats import ratio

ABBREVIATION = re.compile(r"\b(U\.S|U\.K|e\.g|i\.e|vs|No|Inc|Corp|Dr|Mr|Mrs|Ms|St|Jr|Sr|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|approx|est|a\.m|p\.m|Pub|Sec|Rev|Proc|Reg|Stat|Art|cf|al)\.(?=\s)", re.I)


def sentences(text):
    """Bold marks are removed; line breaks and list bullets end a sentence."""
    t = (text or "").replace("**", "").replace("\u00a0", " ")
    t = re.sub(r"\s*\n+\s*[-*\u2022]?\s*", " \u2028 ", t)
    t = ABBREVIATION.sub(lambda m: m.group(1) + "\u2024", t)
    parts = re.split(r"(?<=[.!?])[\"\u201d)]?\s+(?=[A-Z0-9\u201c\"($\u00a3\u20ac\u00a5])|\u2028", t)
    return [x.replace("\u2024", ".").strip() for x in parts if x and x.strip()]


def stated_as_fact(sessions, H):
    """In sessions with summaries: does some summary of the first turn state the number as fact? For gold numbers and misses that the session
    wrote, and for misses that it did not write."""
    path = LABELS / "summary_mentions.csv"
    label = {(r.cache_file, r.url, r.figure, r.sentence): r.label for r in pd.read_csv(path, dtype=str, keep_default_na=False).itertuples()} if path.exists() else {}
    by, rows, missing = {s["stem"]: s for s in sessions}, [], []
    for r in H[(H.arm == "summary") & ((H.gold == 0) | (H.wrote == 1))].itertuples():
        said = set()
        for q in searches(by[r.stem], 1):
            results = {x["url"]: x for x in record(q["record"])["results"][:5]}
            for sentence, url in ((x, i["url"]) for i in q["shown"] if not i["repeat"] for x in sentences(results[i["url"]]["summary"])):
                if r.number in all_numbers(sentence):
                    key = (q["record"], url, r.number, sentence)
                    said.add(label.get(key))
                    missing += [] if key in label else [key]
        rows.append({"id": r.id, "gold": r.gold, "wrote": r.wrote, "fact": float("confirm" in said), "one": 1.0})
    if missing:
        LABELS.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(sorted(set(missing)), columns=["cache_file", "url", "figure", "sentence"]).assign(label="").to_csv(LABELS / "to_label.csv", index=False)
        raise SystemExit(f"{len(set(missing))} sentences have no label. They are in {LABELS / 'to_label.csv'}; add them, labeled, to summary_mentions.csv.")
    T = pd.DataFrame(rows)
    M = T[T.gold == 0]
    return {"misses_as_fact": {"wrote": ratio(M[M.wrote == 1], "fact"), "did_not_write": ratio(M[M.wrote == 0], "fact")}, "gold_numbers_as_fact": {"wrote": ratio(T[T.gold == 1], "fact")}}


def copied_sentences(sessions):
    """Is a summary an extract? Its sentences of six words or more that occur word for word in the page text."""
    flat = lambda x: re.sub(r"[^a-z0-9.]+", " ", x.lower().replace("\u2019", "'").replace("**", "")).strip(" .")
    copied = total = 0
    for name in {q["record"] for s in sessions if s["arm"] == "summary" for q in searches(s)}:
        for x in record(name)["results"]:
            if x.get("summary") and x.get("text"):
                page = flat(x["text"])
                long = [y for y in map(flat, re.split(r"(?<=[.!?])\s+|\n+", x["summary"])) if len(y.split()) >= 6]
                total += len(long)
                copied += sum(y in page for y in long)
    return {"copied": copied, "sentences": total, "share": copied / total}
