"""Shares, differences and their intervals. The unit of uncertainty is the question: every interval is a 95% percentile interval
over 10,000 draws of whole questions, with a fixed seed."""
import numpy as np
import pandas as pd

SEED, DRAWS = 20261220, 10000
_ids, _draws = [], {}


def set_questions(ids):
    """The questions that are resampled. Questions without a row count as zero in both sums of a ratio."""
    _ids[:] = sorted(ids)


def draws(n):
    """The same resampling plan for every statistic on n questions."""
    if n not in _draws:
        _draws[n] = np.random.default_rng(SEED).integers(0, n, size=(DRAWS, n))
    return _draws[n]


def interval(est, samples, **more):
    return {"est": float(est), "lo": float(np.nanpercentile(samples, 2.5)), "hi": float(np.nanpercentile(samples, 97.5)), **more}


def by_question(df, col, ids=None):
    """Mean of a column for each question, as a vector over all questions (NaN where a question has no row)."""
    return df.groupby("id")[col].mean().reindex(_ids if ids is None else ids).to_numpy(float)


def mean(x):
    """Mean of one value per question. Missing questions are dropped."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return interval(x.mean(), x[draws(len(x))].mean(axis=1), n=int(len(x)))


def ratio(df, num, den="one", ids=None):
    """sum(num) / sum(den)."""
    g = df.groupby("id")[[num, den]].sum().reindex(_ids if ids is None else ids).fillna(0.0)
    a, b = g[num].to_numpy(float), g[den].to_numpy(float)
    i = draws(len(g))
    with np.errstate(invalid="ignore", divide="ignore"):
        s = a[i].sum(axis=1) / b[i].sum(axis=1)
    return interval(a.sum() / b.sum() if b.sum() else np.nan, s, num=float(a.sum()), den=float(b.sum()), n=int((b > 0).sum()))


def ratio_difference(df_a, df_b, num, den="one"):
    """Difference of two ratios, both resampled with the same questions."""
    a, b = (d.groupby("id")[[num, den]].sum().reindex(_ids).fillna(0.0).to_numpy(float) for d in (df_a, df_b))
    i = draws(len(_ids))
    with np.errstate(invalid="ignore", divide="ignore"):
        s = a[i, 0].sum(1) / a[i, 1].sum(1) - b[i, 0].sum(1) / b[i, 1].sum(1)
    return interval(a[:, 0].sum() / a[:, 1].sum() - b[:, 0].sum() / b[:, 1].sum(), s)


def wins(df, col, group):
    """Chance that a random row with group == 1 has a higher `col` than a random row with group == 0; ties count half."""
    pos = [df[(df.id == q) & (df[group] == 1)][col].to_numpy(float) for q in _ids]
    neg = [df[(df.id == q) & (df[group] == 0)][col].to_numpy(float) for q in _ids]
    won = np.array([[((a[:, None] > b).sum() + 0.5 * (a[:, None] == b).sum()) if len(a) and len(b) else 0.0 for b in neg] for a in pos])
    n_pos, n_neg = np.array([len(a) for a in pos], float), np.array([len(b) for b in neg], float)
    i = draws(len(_ids))
    w = np.zeros((len(i), len(_ids)))
    np.add.at(w, (np.arange(len(i))[:, None], i), 1.0)
    s = ((w @ won) * w).sum(1) / ((w @ n_pos) * (w @ n_neg))
    return interval(won.sum() / (n_pos.sum() * n_neg.sum()), s, n_gold=int(n_pos.sum()), n_miss=int(n_neg.sum()))


def within(df, y, xs, group, adjust=None):
    """Least squares of y on xs with fixed effects for `group`, so that rows are compared only inside a group. `adjust` adds one
    indicator for each combination of those columns (here model x form). The fixed effects are removed by demeaning; each draw of
    questions estimates the indicators again."""
    xs = [xs] if isinstance(xs, str) else list(xs)
    d = df[list(dict.fromkeys([y] + xs + [group, "id"] + (adjust or [])))].dropna().copy()
    X = d[xs].astype(float)
    if adjust:
        X = pd.concat([X, pd.get_dummies(d[adjust].astype(str).agg("|".join, axis=1), dtype=float)], axis=1)
    key = d[group].astype(str)
    Xm = (X - X.groupby(key).transform("mean")).to_numpy()
    ym = (d[y].astype(float) - d[y].astype(float).groupby(key).transform("mean")).to_numpy()
    q = d.id.to_numpy()
    ids = pd.unique(q)
    k = Xm.shape[1]
    XX, Xy = np.zeros((len(ids), k, k)), np.zeros((len(ids), k))
    for i, v in enumerate(ids):
        m = q == v
        XX[i], Xy[i] = Xm[m].T @ Xm[m], Xm[m].T @ ym[m]

    def solve(a, c):
        return np.linalg.lstsq(a, c, rcond=None)[0][:len(xs)]

    est = solve(XX.sum(0), Xy.sum(0))
    s = np.array([solve(XX[i].sum(0), Xy[i].sum(0)) for i in draws(len(ids))])
    return {x: interval(est[j], s[:, j], rows=int(len(d)), groups_with_variation=int((d.groupby(key)[x].nunique() > 1).sum()), questions=int(len(ids)))
            for j, x in enumerate(xs)}
