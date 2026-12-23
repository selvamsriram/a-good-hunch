"""Counts for Figure 6, comparisons of the same page under two versions of the query, and the repeat run. We wrote this after we had seen the
main results; PLAN.md does not contain these analyses.

    python3 -m side_experiment.analyze_paired      ->  paired.json"""
import hashlib
import json

import numpy as np

from hunch.numbers_in_text import all_numbers
from hunch.paths import SIDE
from side_experiment.records import load

SEED, DRAWS, PAIR = 20261221, 10000, ["question", "unit", "url"]


def mean(d):
    """Mean of a series indexed by PAIR, with an interval over questions."""
    g = d.astype(float).groupby("question").agg(["sum", "count"])
    i = np.random.default_rng(SEED).integers(0, len(g), (DRAWS, len(g)))
    s = g["sum"].values[i].sum(1) / g["count"].values[i].sum(1)
    return {"est": float(d.astype(float).mean()), "lo": float(np.percentile(s, 2.5)), "hi": float(np.percentile(s, 97.5)), "k": float(d.astype(float).sum()), "n": int(len(d)), "questions": int(len(g))}


def two_versions(X, a, b, hit):
    """1 or 0 for each page and number, under version a and under version b."""
    x = X[X.version.isin([a, b])]
    return x.assign(h=hit(x).astype(int)).pivot_table(index=PAIR, columns="version", values="h", aggfunc="first").dropna().astype(int)


def change(p, a, b):
    x, y = p[a] == 1, p[b] == 1
    return {"pairs": int(len(p)), "both": int((x & y).sum()), "lost": int((x & ~y).sum()), "gained": int((~x & y).sum()), "neither": int((~x & ~y).sum()), "had": int(x.sum()),
            "diff": mean(p[b] - p[a]), "changed": mean(p[a] != p[b]), "kept": mean(p[x][b])}


def counts(D, units):
    """For each kind of page and version: requests planned, responses, and what the summary does with the number of the query (labeler A)."""
    dropped = D[D.version == "competing_dropped"]
    no_plan, have, sent, rows = set(zip(dropped.unit, dropped.url)), set(zip(D.unit, D.url, D.version)), set(zip(D.url, D["query"])), []
    for kind, version in (("S", "neutral"), ("S", "correct"), ("S", "wrong"), ("S", "competing"), ("N", "neutral"), ("N", "correct"), ("N", "wrong")):
        plan = [(u["id"], url, u["query_competing"].get(url) if version == "competing" else u["query"][version]) for u in units for url in u[kind]]
        plan = [p for p in plan if p[2] is not None and not (version == "competing" and p[:2] in no_plan)]
        shared = [p for p in plan if (*p[:2], version) not in have]
        assert all(p[1:] in sent for p in shared)                          # another number of the same query already covers this request
        X = D[(D.page_kind == kind) & (D.version == version)]
        does = X["true_A" if version == "neutral" else "asked_A"]
        rows.append({"kind": kind, "version": version, "planned": len(plan), "shared": len(shared), "responses": len(X), "mentions": int(does.notna().sum()),
                     **{label: int((does == label).sum()) for label in ("fact", "deny", "correct", "premise", "other")},
                     "true_fact": int((X.true_A == "fact").sum()), "true_mentions": int(X.sum_has_f.sum())})
    return rows


def repeat(D, planted):
    """The requests without a number, sent twice: how often does the summary gain or lose the true number between identical requests?"""
    again = {}
    for path in (SIDE / "raw_repeat").glob("*.json"):
        r = json.loads(path.read_text())
        x = (r["response"].get("results") or [{}])[0]
        again[path.name] = (x.get("summary") or "", hashlib.sha256((x.get("text") or "").encode()).hexdigest()[:12])
    n = D[(D.page_kind == "S") & (D.version == "neutral")].set_index(PAIR)
    if len(again) != len(n):
        print("the repeat run is not complete:", len(again), "of", len(n))
        return None
    p = n.assign(first=n.sum_has_f.astype(int), again=[int(t in all_numbers(again[f][0])) for t, f in zip(n.figure, n.file)])[["first", "again"]]
    j = p.join(planted)
    extra = (j.neutral != j.wrong).astype(int) - (j["first"] != j["again"]).astype(int)
    return {**change(p, "first", "again"), "requests": len(again), "identical_summaries": int(sum(again[f][0] == s for f, s in zip(n.file, n.summary))),
            "identical_text": int(sum(again[f][1] == s for f, s in zip(n.file, n.text_sha))), "extra_change_under_wrong": mean(extra)}


def main():
    D, _ = load()
    units = json.loads((SIDE / "units.json").read_text())["units"]
    S, N = D[D.page_kind == "S"], D[D.page_kind == "N"]
    out = {"counts": counts(D, units), "competing_dropped": int((D.version == "competing_dropped").sum()), "reply": {}}
    for who in "AB":
        for version in ("wrong", "correct"):
            out[f"neutral_to_{version}.{who}"] = change(two_versions(S, "neutral", version, lambda X: X["true_" + who] == "fact"), "neutral", version)
        # the reply to the true and to the invented number, on the same page
        for kind, X in (("S", S), ("N", N)):
            for label in ("fact", "deny", "correct", "premise", "none"):
                t = two_versions(X, "correct", "wrong", lambda Z: Z["asked_" + who].isna() if label == "none" else Z["asked_" + who] == label)
                out["reply"][f"{kind}.{label}.{who}"] = {"true": float(t.correct.mean()), "invented": float(t.wrong.mean()), "pairs": int(len(t)), "diff": mean(t.correct - t.wrong)}
    out["repeat"] = repeat(D, two_versions(S, "neutral", "wrong", lambda X: X.sum_has_f.astype(bool)))
    (SIDE / "paired.json").write_text(json.dumps(out, indent=1))
    print("wrote", SIDE / "paired.json")


if __name__ == "__main__":
    main()
