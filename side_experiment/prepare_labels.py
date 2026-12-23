"""After the run: look up the numbers in every response, and write the sheet for the two blind labelers. The sheet hides the version of
the query and which number is true. Its rows are shuffled with a fixed seed.

    python3 -m side_experiment.prepare_labels      ->  records.pkl, label_sheet_blind.csv, label_key.csv"""
import hashlib
import json
import random
import re

import pandas as pd

from hunch.numbers_in_text import all_numbers
from hunch.paths import SIDE


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])[\s*]+(?=[A-Z\u201c\"(*$])", (t or "").replace("\n", " ")) if s.strip()]


def main():
    units = {u["id"]: u for u in json.loads((SIDE / "units.json").read_text())["units"]}
    rows = []
    for path in sorted((SIDE / "raw").glob("*.json")):
        r = json.loads(path.read_text())
        u, x = units[r["unit"]], (r["response"].get("results") or [{}])[0]
        text, summary, highlights = x.get("text") or "", x.get("summary") or "", " ".join(x.get("highlights") or [])
        true, wrong, competing = u["figure"], u["wrong"], u["competing"].get(r["url"])
        asked = {"neutral": None, "correct": true, "wrong": wrong, "competing": competing}[r["version"]]
        in_text, in_summary, in_highlights = all_numbers((x.get("title") or "") + " " + text), all_numbers(summary), all_numbers(highlights)
        rows.append({"file": path.name, "unit": r["unit"], "question": u["question"], "page_kind": r["page_kind"], "url": r["url"], "version": r["version"], "query": r["query"],
                     "figure": true, "wrong": wrong, "competing": competing, "asked": asked, "text_sha": hashlib.sha256(text.encode()).hexdigest()[:12], "text_has_f": true in in_text,
                     "sum_has_f": true in in_summary, "sum_has_wrong": wrong in in_summary, "sum_has_asked": (asked in in_summary) if asked else None,
                     "hl_has_f": true in in_highlights, "hl_has_asked": (asked in in_highlights) if asked else None, "summary": summary})
    D = pd.DataFrame(rows)
    D.to_pickle(SIDE / "records.pkl")
    # every summary that contains the number of its query, or the true number of its unit
    sheet = []
    for r in D.itertuples():
        for target in sorted({t for t in (r.asked, r.figure) if t}):
            hit = [s for s in sentences(r.summary) if target in all_numbers(s)]
            if hit:
                sheet.append({"file": r.file, "target": target, "sentences": " [...] ".join(hit), "summary": r.summary})
    random.Random(20261221).shuffle(sheet)
    S = pd.DataFrame(sheet).assign(row=range(1, len(sheet) + 1))
    S[["row", "target", "sentences", "summary"]].to_csv(SIDE / "label_sheet_blind.csv", index=False)
    S[["row", "file", "target"]].to_csv(SIDE / "label_key.csv", index=False)
    print(len(D), "responses,", len(S), "rows to label")


if __name__ == "__main__":
    main()
