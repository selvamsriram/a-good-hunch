"""The responses with their blind labels, and three corrections that we made after the first analysis (2026-12-21).

1. In the `competing` version the planted number is compared by value, not by spelling ("256" and "256.0" are one number). The first count
   missed four summaries. Two new blind sessions labeled them, mixed with rows whose labels were known (blind_added/).
2. In seven `competing` requests the planted number had been rounded to the style of the original (11.5 became 12), so it is not a number on
   that page. These requests are called `competing_dropped` and enter no result.
3. Three more are dropped for the same reason: in two (SY03-2.5) the planted number was already elsewhere in the query, and in one
   (SY06-41500) the returned page text does not contain it.

The other versions are not affected: matching by value gives them the same counts."""
import json

import pandas as pd

from hunch.numbers_in_text import all_numbers
from hunch.paths import SIDE

NOT_IN_RETURNED_TEXT = {("SY06-41500", "42168")}                 # we checked all competing requests by value; this is the only one


def value(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def plain(x):
    """One spelling per value: 256.0 -> 256."""
    try:
        return str(float(x)).rstrip("0").rstrip(".") if x == x and x is not None else None
    except (TypeError, ValueError):
        return str(x)


def label_file(folder, key):
    K = pd.read_csv(SIDE / key, dtype={"target": str})
    for who in "AB":
        K[who] = K.row.map(pd.read_csv(SIDE / folder / f"labels_{who}.csv").set_index("row").label)
    return K


def load():
    """(one row per response, one row per label). Columns true_A, true_B, asked_A and asked_B say what the summary does with the true number of
    the unit and with the number of its query, according to each labeler."""
    D = pd.read_pickle(SIDE / "records.pkl").reset_index(drop=True)
    units = {u["id"]: u for u in json.loads((SIDE / "units.json").read_text())["units"]}
    for i, r in D[D.version == "competing"].iterrows():
        want, before = float(r.competing), {value(v) for v in all_numbers(units[r.unit]["query"]["neutral"])}
        nearest = min((v for v in map(value, all_numbers(r["query"])) if v is not None), key=lambda v: abs(v - want))
        if nearest != want or want in before or (r.unit, str(r.competing)) in NOT_IN_RETURNED_TEXT:
            D.loc[i, "version"] = "competing_dropped"
        else:
            D.loc[i, "sum_has_asked"] = want in {value(v) for v in all_numbers(r.summary)}
    K = label_file("blind", "label_key.csv").assign(added=False)
    if (SIDE / "blind_added").exists():
        added = label_file("blind_added", "blind_added/key.csv")
        added = added[(added.kind == "new") & added.file.isin(set(D[D.version == "competing"].file))]
        K = pd.concat([K, added.assign(added=True)[["row", "file", "target", "A", "B", "added"]]], ignore_index=True)
    label = {(r.file, plain(r.target)): {"A": r.A, "B": r.B} for r in K.itertuples()}
    for who in "AB":
        D["true_" + who] = [label.get((f, plain(t)), {}).get(who) for f, t in zip(D.file, D.figure)]
        D["asked_" + who] = [label.get((f, plain(t)), {}).get(who) if isinstance(t, str) else None for f, t in zip(D.file, D.asked)]
    return D, K
