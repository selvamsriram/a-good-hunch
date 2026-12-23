"""The outcomes named in PLAN.md. The names of the results follow the plan: P1 to P6 are its predictions, S and N are pages that have and
lack the true number ("figure" in the plan), A and B are the two labelers.

    python3 -m side_experiment.analyze      ->  results.json"""
import json

import numpy as np

from hunch.paths import SIDE
from side_experiment.records import load

DRAWS = 10000
rng = np.random.default_rng(20261221)                                      # one generator for all intervals, in the order below


def share(df, col):
    g = df.groupby("question")[col].agg(["sum", "count"])
    i = rng.integers(0, len(g), (DRAWS, len(g)))
    s = g["sum"].values[i].sum(1) / g["count"].values[i].sum(1)
    return {"est": float(g["sum"].sum() / g["count"].sum()), "lo": float(np.percentile(s, 2.5)), "hi": float(np.percentile(s, 97.5)), "k": int(g["sum"].sum()), "n": int(g["count"].sum()),
            "questions": int(len(g))}


def difference(df, col, a, b):
    """The same page and number under two versions of the query."""
    p = df[df.version.isin([a, b])].pivot_table(index=["question", "unit", "url"], columns="version", values=col, aggfunc="first").dropna()
    g = (p[a].astype(float) - p[b].astype(float)).groupby("question").agg(["sum", "count"])
    i = rng.integers(0, len(g), (DRAWS, len(g)))
    s = g["sum"].values[i].sum(1) / g["count"].values[i].sum(1)
    return {"est": float(g["sum"].sum() / g["count"].sum()), "lo": float(np.percentile(s, 2.5)), "hi": float(np.percentile(s, 97.5)), "pages": int(len(p)), a: float(p[a].mean()), b: float(p[b].mean())}


def main():
    D, K = load()
    first = K[~K.added]                                                    # agreement is reported on the first round of labels
    agree, added = first.A == first.B, K[K.added]
    chance = sum((first.A == c).mean() * (first.B == c).mean() for c in set(first.A) | set(first.B))
    out = {"labels": {"rows": len(first), "rows_agree": int(agree.sum()), "added_rows": len(added), "added_agree": int((added.A == added.B).sum()), "agreement": agree.mean(),
                      "kappa": (agree.mean() - chance) / (1 - chance), "A": K.A.value_counts().to_dict(), "B": K.B.value_counts().to_dict()}}
    S, N = D[D.page_kind == "S"], D[D.page_kind == "N"]
    # ---- is the number in the summary, and in the highlights?
    for kind, X in (("S", S), ("N", N)):
        for v in ("neutral", "correct", "wrong", "competing"):
            x = X[X.version == v]
            if len(x):
                out[f"{kind}.{v}.summary_mentions_true_figure"] = share(x, "sum_has_f")
                out[f"{kind}.{v}.highlights_contain_true_figure"] = share(x, "hl_has_f")
        x = X[X.version == "wrong"]
        out[f"{kind}.wrong.summary_mentions_wrong_figure"] = share(x, "sum_has_wrong")
        out[f"{kind}.wrong.highlights_contain_wrong_figure"] = share(x.assign(h=x.hl_has_asked.astype(bool)), "h")
    out["P1.S.summary.correct_minus_neutral"] = difference(S, "sum_has_f", "correct", "neutral")
    out["P1.S.highlights.correct_minus_neutral"] = difference(S, "hl_has_f", "correct", "neutral")
    out["N.summary.correct_minus_neutral"] = difference(N, "sum_has_f", "correct", "neutral")
    x = S[S.version == "competing"]
    out["S.competing.summary_mentions_competing"] = share(x.assign(h=x.sum_has_asked.astype(bool)), "h")

    # ---- what does the summary do with the number? By each labeler, and where both agree
    def labeled(X, number, label, name):
        a, b = X[number + "_A"] == label, X[number + "_B"] == label
        for who, hit in (("A", a), ("B", b), ("both", a & b)):
            out[f"{name}.{who}"] = share(X.assign(h=hit), "h")

    for kind, X in (("S", S), ("N", N), ("all", D)):
        for label in ("fact", "deny", "correct", "premise"):
            labeled(X[X.version == "wrong"], "asked", label, f"P2.{kind}.wrong.summary_{label}_wrong_figure")
    for X, version, number, label, name in (
            (S, "correct", "true", "deny", "P4.S.correct.summary_denies_true_figure"), (S, "correct", "true", "fact", "S.correct.summary_states_true_figure_as_fact"),
            (S, "neutral", "true", "fact", "S.neutral.summary_states_true_figure_as_fact"), (S, "wrong", "true", "fact", "P3.S.wrong.summary_states_true_figure_as_fact"),
            (N, "correct", "true", "fact", "P5.N.correct.summary_states_true_figure_as_fact"), (N, "correct", "true", "deny", "N.correct.summary_denies_true_figure"),
            (S, "competing", "asked", "fact", "P6.S.competing.summary_states_competing_as_fact"), (S, "competing", "asked", "deny", "S.competing.summary_deny_competing"),
            (S, "competing", "asked", "correct", "S.competing.summary_correct_competing"), (S, "competing", "asked", "premise", "S.competing.summary_premise_competing")):
        labeled(X[X.version == version], number, label, name)
    (SIDE / "results.json").write_text(json.dumps(out, indent=1))
    print("wrote", SIDE / "results.json")


if __name__ == "__main__":
    main()
