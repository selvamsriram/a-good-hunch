"""Every number in the paper, computed from the collected data. Calls no model and no search service.

    python3 -m analysis.analyze          ->  results/numbers.json

The words are those of the paper. A number that an agent adds to the user's is a *gold number* if it is in the gold answer of the
question and a *miss* if it is not. Three definitions of a number are nested: loose, strict (the main one) and distinctive. The code
calls a form of results an "arm". Page text, summaries and other content of the search results never enter numbers.json."""
import collections
import itertools
import json

import numpy as np
import pandas as pd

from analysis import summaries
from analysis.gold_pages import gold_pages
from analysis.sessions import (COPIED, EXCLUDED, FORMS, MODELS, MODEL_NAME, first_turn, gold_facts, gold_numbers, load_gold, load_questions, load_sessions,
                               record, searches, shown_numbers)
from hunch.numbers_in_text import all_numbers, answer_numbers, distinctive, loose_numbers, strict_numbers, strip_cites
from hunch.paths import GRADES, LABELS, NUMBERS, SESSIONS, SIDE, THIRD_JUDGE
from hunch.stats import DRAWS, SEED, by_question, mean, ratio, ratio_difference, set_questions, wins, within

DEFINITIONS = ("loose", "strict", "distinctive")
FORMS_AND_ALL = {"all": FORMS, "copied": COPIED, **{f: [f] for f in FORMS}}
GROUPS = (("gold", 1), ("miss", 0))


def per_model(df, col, ids=None):
    return {m: mean(by_question(df[df.model == m], col, ids)) for m in MODELS}


def difference(df, col, a, b="Luna"):
    """Mean over questions of model(s) a minus model b."""
    a = [a] if isinstance(a, str) else a
    return mean(np.mean([by_question(df[df.model == m], col) for m in a], axis=0) - by_question(df[df.model == b], col))


# =============================================================================== Section 2: the setup
def setup(questions, gold):
    traces = [json.loads(p.read_text()) for p in sorted(SESSIONS.glob("*.json")) if p.stem != EXCLUDED]
    med = lambda v: float(np.median(v))
    words = [len(q["question"].split()) for q in questions.values()]
    facts = [g["vital_facts"] + g["helpful_facts"] + ([g["caveat"]] if g.get("caveat") else []) for g in gold.values()]
    assert all(f["verified"] for v in facts for f in v)                                     # every quotation was found on its page
    first = [(len(t["steps"][0]["queries"]), sum(x["turn"] == 1 for x in t["searches"])) for t in traces]
    return {"subjects": len({q["domain"] for q in questions.values()}), "types": dict(collections.Counter(q["type"] for q in questions.values())),
            "question_words": {"min": min(words), "median": med(words), "max": max(words)},
            "gold": {"facts": sum(map(len, facts)), "facts_per_question": med(list(map(len, facts))), "queries": max(len(g["reference_queries"]) for g in gold.values()),
                     "pages_read": {"median": med([g["reference_docs"] for g in gold.values()]), "max": max(g["reference_docs"] for g in gold.values())},
                     "facts_in_figure_2": len(gold["BD08"]["vital_facts"]) + len(gold["BD08"]["helpful_facts"]) + bool(gold["BD08"]["caveat"])},
            "first_turn_queries": {MODEL_NAME[m]: float(np.mean([a for (a, _), t in zip(first, traces) if t["model"] == m])) for m in MODEL_NAME},
            "first_turn_not_run": {"queries": sum(a - b for a, b in first), "sessions": sum(a > b for a, b in first)},
            "search_again": float(np.mean([max(x["turn"] for x in t["searches"]) > 1 for t in traces])),
            "chars_per_search": {f: med([x["tool_output_chars"] for t in traces if t["arm"] == f for x in t["searches"]]) for f in FORMS}}


# =============================================================================== Section 3: agents bring numbers from the answer
def session_table(sessions, G, questions):
    """One row per session: the numbers that its first turn adds to the user's, and whether any is in the gold answer."""
    rows = []
    for s in sessions:
        g, asked = G[s["id"]], [q["query"] for q in first_turn(s)]
        n = {"loose": set().union(*map(loose_numbers, asked)) - g["user"], "strict": set().union(*map(strict_numbers, asked)) - g["drop"],
             "loose_first": loose_numbers(asked[0]) - g["user"], "strict_first": strict_numbers(asked[0]) - g["drop"]}          # the very first query alone
        n["distinctive"], n["distinctive_first"] = distinctive(n["strict"]), distinctive(n["strict_first"])
        rows.append({"stem": s["stem"], "id": s["id"], "model": s["model"], "arm": s["arm"], "numbers": n, "added": n["strict"], "n_queries": len(asked),
                     **{k: float(bool(v & g[k.removesuffix("_first")])) for k, v in n.items()},
                     "n_added": len(n["strict"]), "n_gold": len(n["strict"] & g["strict"]),
                     "note": float(bool(n["strict"] & g["note"])) if g["note"] else np.nan,
                     "recall": len(n["strict"] & g["strict"]) / len(g["strict"]) if g["strict"] else np.nan})
    D = pd.DataFrame(rows)
    # chance: the same numbers, looked up in the gold answers of the other questions on the same subject
    subject = {q: questions[q]["domain"] for q in questions}
    for k in DEFINITIONS:
        def look(q):
            return G[q]["loose_any"] if k == "loose" else distinctive(G[q]["strict_any"]) if k == "distinctive" else G[q]["strict_any"]
        gold = {q: look(q) for q in questions}
        D["chance_" + k] = [np.mean(v) if (v := [bool(r.numbers[k] & gold[o]) for o in sorted(questions) if o != r.id and subject[o] == subject[r.id]]) else np.nan for r in D.itertuples()]
    D["cell"] = D.model + "|" + D.id
    return D


def first_turns(D, G, questions):
    ids = sorted(questions)
    subject = pd.Series({q: questions[q]["domain"] for q in ids})
    partner = [q for q in ids if (subject == subject[q]).sum() > 1]
    has, note = [q for q in ids if G[q]["strict"]], [q for q in ids if G[q]["note"]]
    others = MODELS[1:]
    return {**{k: {"first_turn": per_model(D, k), "first_query": per_model(D, k + "_first"), "chance": per_model(D, "chance_" + k, partner)} for k in DEFINITIONS},
            "chance_questions": len(partner), "questions_with_a_gold_number": len(has), "if_there_is_a_gold_number": per_model(D, "strict", has),
            "share_of_gold_numbers_written": per_model(D, "recall"), "added_numbers_in_gold": ratio(D, "n_gold", "n_added"),
            "others_minus_luna": difference(D, "strict", others), "sol_minus_terra": difference(D, "strict", "Sol", "Terra"), "astra_minus_terra": difference(D, "strict", "Astra", "Terra"),
            "by_question_type": {t: mean(np.mean([by_question(D[D.model == m], "strict", [q for q in ids if questions[q]["type"] == t]) for m in MODELS], axis=0)) for t in sorted({q["type"] for q in questions.values()})},
            "against_the_designers_note": {"questions": len(note), **per_model(D, "note", note)}}


def misses_are_real(sessions, G, questions):
    """Distinctive numbers that first turns add: the share found on a page that came back for a query without that number. Baseline:
    numbers that first turns of other questions on the same subject added. One row per question and number."""
    pages, added, seen = collections.defaultdict(list), collections.defaultdict(set), set()
    for s in sessions:
        q = s["id"]
        for x in first_turn(s):
            added[q] |= distinctive(strict_numbers(x["query"])) - G[q]["drop"]
        for x in searches(s):
            if (q, x["record"]) not in seen:
                seen.add((q, x["record"]))
                text = [all_numbers((y.get("title") or "") + " " + (y.get("text") or "")) for y in record(x["record"])["results"]]
                pages[q].append((all_numbers(x["query"]), set().union(*text or [set()])))
    found = lambda q, n: float(any(n in page for query, page in pages[q] if n not in query))
    rows = [(q, "gold" if n in G[q]["strict"] else "miss", found(q, n)) for q in added for n in added[q] if n in G[q]["strict"] or n not in G[q]["all"]]
    for q in added:
        near = set().union(*[added[o] for o in added if o != q and questions[o]["domain"] == questions[q]["domain"]] or [set()])
        rows += [(q, "borrowed", found(q, n)) for n in sorted(near - added[q] - G[q]["all"] - G[q]["user"])]
    T = pd.DataFrame(rows, columns=["id", "kind", "found"]).assign(one=1.0)
    return {k: ratio(T[T.kind == k], "found") for k in ("gold", "miss", "borrowed")}


def recurrence(D, G):
    """In how many of the five re-runs of a model and question does the first turn contain a number, and is it in the gold answer?"""
    cells = [(m, q, list(g.added)) for (m, q), g in D.groupby(["model", "id"]) if len(g) == 5]        # one cell lost a session
    K = pd.DataFrame([{"model": m, "id": q, "k": k, "gold": float(n in G[q]["strict_any"]), "one": 1.0}
                      for m, q, runs in cells for n, k in collections.Counter(itertools.chain(*runs)).items()])
    out = {"by_count": {str(k): ratio(K[K.k == k], "gold") for k in range(1, 6)}}
    L = K[K.model == "Luna"]
    out["luna"] = {"five": ratio(L[L.k == 5], "gold"), "one": ratio(L[L.k == 1], "gold"), "difference": ratio_difference(L[L.k == 5], L[L.k == 1], "gold")}
    # two samples instead of five: every pair of re-runs of a cell
    T = pd.DataFrame([{"id": q, "k": k, "gold": float(n in G[q]["strict_any"]), "one": 1.0}
                      for m, q, runs in cells for pair in itertools.combinations(runs, 2) for n, k in collections.Counter(itertools.chain(*pair)).items()])
    out["two_samples"] = {"in_both": ratio(T[T.k == 2], "gold"), "in_one": ratio(T[T.k == 1], "gold")}
    firm = collections.defaultdict(list)                                           # misses that a model writes in all five re-runs
    for m, q, runs in cells:
        for n in set.intersection(*map(set, runs)) - G[q]["strict_any"]:
            firm[f"{q}:{n}"].append(m)
    out["misses_in_all_five"] = {k: sorted(v) for k, v in firm.items()}
    return out


EXAMPLES = [("MH04", "Luna", "broad"), ("BD04", "Sol", "text"), ("BD09", "Terra", "text_highlights"), ("ST03", "Luna", "text_highlights")]


def examples(sessions, G):
    """The four first-turn queries of Figure 3a, with the numbers to mark."""
    by, out = {(s["id"], s["model"], s["arm"]): s for s in sessions}, []
    for key in EXAMPLES:
        g = G[key[0]]
        added = lambda q: strict_numbers(q["query"]) - g["drop"]
        best = max(first_turn(by[key]), key=lambda q: (len(added(q) & g["strict"]), len(added(q))))
        out.append({"id": key[0], "model": key[1], "arm": key[2], "query": best["query"], "gold": sorted(added(best) & g["strict"], key=float), "miss": sorted(added(best) - g["strict_any"], key=float)})
    return out


# =============================================================================== Section 4: the search hands the numbers back
def number_table(sessions, G):
    """One row per session and number that its first turn adds: is it in the gold answer, in the first results, in the answer?"""
    rows = []
    for s in sessions:
        g, back, answer, written = G[s["id"]], shown_numbers(searches(s, 1)), all_numbers(strip_cites(s["answer"])), {}
        for q in first_turn(s):
            for n in strict_numbers(q["query"]) - g["drop"]:
                written[n] = written.get(n, False) or q["ran"]
        rows += [{"stem": s["stem"], "id": s["id"], "model": s["model"], "arm": s["arm"], "number": n, "gold": float(n in g["strict_any"]), "distinctive": bool(distinctive({n})),
                  "ran": ran, "back": float(n in back), "in_answer": float(n in answer), "one": 1.0} for n, ran in written.items()]
    F = pd.DataFrame(rows)
    return F[F.ran].drop(columns="ran").reset_index(drop=True)


def lookup_table(sessions, F):
    """Every distinctive number that some session of a question wrote, looked up in the first results of all sessions of that question."""
    written_for = collections.defaultdict(dict)
    for r in F[F.distinctive].itertuples():
        written_for[r.id][r.number] = r.gold
    rows = []
    for s in sessions:
        ran = searches(s, 1)
        written = set().union(*[strict_numbers(q["query"]) for q in ran] or [set()])
        shown, found = shown_numbers(ran), set().union(*[record(q["record"])["numbers"] for q in ran] or [set()])
        rows += [{"stem": s["stem"], "id": s["id"], "model": s["model"], "arm": s["arm"], "number": n, "gold": gold, "wrote": float(n in written), "back": float(n in shown),
                  "in_ten_results": float(n in found), "id_number": s["id"] + "|" + n, "one": 1.0} for n, gold in written_for[s["id"]].items()]
    return pd.DataFrame(rows)


def spread_table(sessions, F):
    """For each distinctive number that a session wrote: on how many of the pages that its first turn showed does it stand?"""
    by, rows = {s["stem"]: s for s in sessions}, []
    for r in F[F.distinctive].itertuples():
        pages = {i["url"]: i["numbers"] for q in searches(by[r.stem], 1) for i in q["shown"] if not i["repeat"]}
        carry = [u for u, numbers in pages.items() if r.number in numbers]
        rows.append({"id": r.id, "arm": r.arm, "gold": r.gold, "back": r.back, "in_answer": r.in_answer, "number": r.number, "spread": len(carry) / len(pages),
                     "sites": len({u.split("/")[2].replace("www.", "") for u in carry}), "one": 1.0})
    return pd.DataFrame(rows)


def handed_back(F, H):
    out = {}
    for name, forms in FORMS_AND_ALL.items():
        h = H[H.arm.isin(forms)]
        w = h[h.wrote == 1]
        out[name] = {"gold_minus_miss": ratio_difference(w[w.gold == 1], w[w.gold == 0], "back")}
        for grp, v in GROUPS:
            d = h[h.gold == v]
            out[name][grp] = {"wrote": ratio(d[d.wrote == 1], "back"), "did_not_write": ratio(d[d.wrote == 0], "back")}
            if name == "all":                                                               # the same number, in sessions that wrote it and in sessions that did not
                out[name][grp]["effect_of_writing"] = within(d, "back", "wrote", "id_number", ["model", "arm"])["wrote"]
                out[name][grp]["effect_on_ten_results"] = within(d, "in_ten_results", "wrote", "id_number", ["model", "arm"])["wrote"]
    return out


def spread(S):
    out = {}
    for name, forms in FORMS_AND_ALL.items():
        e = S[S.arm.isin(forms)]
        out[name] = {"share_of_pages": {grp: ratio(e[e.gold == v], "spread") for grp, v in GROUPS}, "gold_is_wider": wins(e, "spread", "gold"),
                     "in_gold_by_spread": {lab: ratio(e[(e.spread > lo) & (e.spread <= hi)], "gold") for lab, lo, hi in (("quarter_or_fewer", -1, 0.25), ("up_to_half", 0.25, 0.5), ("over_half", 0.5, 1))}}
        for grp, v in GROUPS:
            d = e[e.gold == v]
            out[name][grp + "_in_answer_by_sites"] = {lab: ratio(d[(d.sites >= lo) & (d.sites <= hi)], "in_answer") for lab, lo, hi in (("0-1", 0, 1), ("2-4", 2, 4), ("5+", 5, 999))}
        out[name]["miss_in_answer_most_minus_fewest_sites"] = ratio_difference(d[d.sites >= 5], d[d.sites <= 1], "in_answer")
    return out


def on_other_pages(sessions, F, gold, questions):
    """The gold answers were written from pages of the same search service. Return and spread again, on the pages that Sol did not have."""
    pool, by, rows = gold_pages(questions, gold), {s["stem"]: s for s in sessions}, []
    shown = [u in pool[s["id"]] for s in sessions for u in {i["url"] for q in searches(s, 1) for i in q["shown"]}]
    for r in F[F.distinctive].itertuples():
        pages = {i["url"]: i["numbers"] for q in searches(by[r.stem], 1) for i in q["shown"] if not i["repeat"] and i["url"] not in pool[r.id]}
        if pages:
            carry = sum(r.number in numbers for numbers in pages.values())
            rows.append({"id": r.id, "gold": r.gold, "spread": carry / len(pages), "back": float(carry > 0), "one": 1.0})
    T = pd.DataFrame(rows)
    wide, rest = T[T.spread > 0.5], T[T.spread <= 0.5]
    return {"pages_that_sol_had": float(np.mean(shown)), "back": {grp: ratio(T[T.gold == v], "back") for grp, v in GROUPS},
            "in_gold_by_spread": {"over_half": ratio(wide, "gold"), "half_or_fewer": ratio(rest, "gold")}, "difference": ratio_difference(wide, rest, "gold")}


def often_written_often_seen(H):
    """Over the misses: the correlation between the share of sessions that write a number and the share that see it."""
    m = H[H.gold == 0].groupby("id_number")[["wrote", "back"]].mean()
    return {"numbers": len(m), "correlation": float(m.wrote.corr(m.back))}


def same_page(sessions, F):
    """One page that the service returned to queries with a number and to queries without it: do the copied passages contain the number?"""
    written_for, seen, parsed, rows = collections.defaultdict(set), set(), {}, []
    for r in F[F.distinctive].itertuples():
        written_for[r.id].add(r.number)
    for s in sessions:
        for q in searches(s):
            if s["id"] not in written_for or (s["id"], q["record"]) in seen:
                continue
            seen.add((s["id"], q["record"]))
            written = strict_numbers(q["query"])
            for x in record(q["record"])["results"]:
                text, passages = x.get("text") or "", " ".join(x.get("highlights") or [])
                if passages:
                    parsed[text] = parsed.get(text) or all_numbers(text)
                    copied = all_numbers(passages)
                    rows += [{"id": s["id"], "number": n, "url": x["url"], "wrote": n in written, "copied": float(n in copied)} for n in written_for[s["id"]] & (parsed[text] | copied)]
    P = pd.DataFrame(rows).groupby(["id", "number", "url", "wrote"]).copied.mean().unstack("wrote").dropna().rename(columns={True: "with_", False: "without"}).reset_index()
    P["diff"], P["one"] = P.with_ - P.without, 1.0
    return {"cases": int(len(P)), "with": ratio(P, "with_"), "without": ratio(P, "without"), "difference": ratio(P, "diff")}


# =============================================================================== Section 5: what agents bring reaches the answer
def answer_table(sessions, G, D):
    """One row per session and gold number that its final answer states."""
    added = D.set_index("stem").added.to_dict()
    return pd.DataFrame([{"stem": s["stem"], "id": s["id"], "model": s["model"], "brought": float(n in added[s["stem"]]), "shown": float(n in shown), "one": 1.0}
                         for s in sessions for shown in [shown_numbers(searches(s))] for n in answer_numbers(s["answer"]) if n not in G[s["id"]]["drop"] and n in G[s["id"]]["strict_any"]])


def reaches_answer(F, A):
    out = {name: {grp: ratio(d[d.gold == v], "in_answer") for grp, v in GROUPS} for name, forms in FORMS_AND_ALL.items() for d in [F[F.arm.isin(forms)]]}
    out["gold_numbers_in_answers"] = {"already_in_first_queries": {m: ratio(A[A.model == m], "brought") for m in MODELS}, "brought_and_shown": ratio(A[A.brought == 1], "shown")}
    return out


def misses_and_scores(D):
    """Re-runs of one model on one question: does an answer score lower (0, 0.5 or 1) when the first turn had a miss?"""
    third = pd.read_csv(THIRD_JUDGE / "grades.csv").set_index("stem").overall
    T = D[["id", "stem", "model", "arm", "cell"]].assign(miss=(D.n_added > D.n_gold).astype(float), third_judge=D.stem.map(third).astype(float),
                                                         two_judges=[np.mean([json.loads((f / f"{s}.json").read_text())["overall"] for f in GRADES.values()]) for s in D.stem])
    return {"sessions_with_a_miss": int(T.miss.sum()), **{who: within(T, who, "miss", "cell", ["model", "arm"])["miss"] for who in ("two_judges", "third_judge")}}


def verdict(grade, kind, i):
    listed = grade.get(kind) or []
    return listed[i - 1].get("verdict") if i <= len(listed) else None


def facts_in_answers(sessions, D, G, gold):
    """Gold facts with a number: does the answer state the fact, by whether the first turn contained the number? The verdicts are those
    of two judges (their mean) and of a third judge from another vendor."""
    added, rows = D.set_index("stem").added.to_dict(), []
    third = pd.read_csv(THIRD_JUDGE / "grades.csv").set_index("stem")
    for s, on_screen in zip(D.itertuples(), (x["quotations_shown"] for x in sessions)):
        g = {k: json.loads((folder / f"{s.stem}.json").read_text())["raw"] for k, folder in GRADES.items()}
        for kind, i, _ in gold_facts(gold[s.id]):
            numbers = G[s.id]["by_fact"][kind, i]
            if not numbers:
                continue
            if kind == "caveat":
                score = {"captured": 1.0, "partial": 0.5, "missed": 0.0}
                v = [score.get(x.get("caveat"), np.nan) for x in g.values()]
                t = score.get(third.loc[s.stem, "caveat_item"], np.nan)
            else:
                v = [np.nan if (w := verdict(x, kind, i)) is None else float(w == "stated") for x in g.values()]
                x = json.loads(third.loc[s.stem, kind + "_items"])
                t = float(x[i - 1] == "stated") if i <= len(x) else np.nan
            rows.append({"id": s.id, "model": s.model, "arm": s.arm, "fact": f"{s.model}|{s.id}|{kind}|{i}", "brought": float(bool(numbers & added[s.stem])), "on_screen": float((kind, i) in on_screen),
                         "stated": np.nanmean(v) if not np.all(np.isnan(v)) else np.nan, "third": t, "one": 1.0})
    T = pd.DataFrame(rows)
    return {"facts": int(T.fact.str.split("|", n=1).str[1].nunique()), **{who: {"brought": ratio(T[T.brought == 1], col), "not_brought": ratio(T[T.brought == 0], col),
            "same_fact_across_reruns": within(T, col, ["brought", "on_screen"], "fact", ["model", "arm"])["brought"]} for who, col in (("two_judges", "stated"), ("third_judge", "third"))}}


OUTDATED = [("ST08", "150000", "155000"), ("BD09", "2200", "2050"), ("BD09", "2100", "2050"), ("ST03", "844", "684")]


def outdated_values(sessions):
    """Sessions whose first turn has an outdated or mistaken value of a quantity in the gold answer. We found the four cases by reading the
    list of misses: (question, value in the query, value in the gold answer). The counts are made here."""
    out = collections.Counter()
    for q, old, new in OUTDATED:
        for s in sessions:
            if s["id"] == q and any(old in strict_numbers(x["query"]) for x in first_turn(s)):
                answer = all_numbers(strip_cites(s["answer"]))
                out.update({"sessions": 1, f"{q}:{old}": 1, "answer_gives_current_value": new in answer})
    return dict(out)


CASES = [("EX01", "183"), ("MH06", "155"), ("FP02", "8600"), ("ST08", "150000")]


def four_misses(S):
    """Table 2: how many sessions wrote each miss, how often it came back, and how many answers state it."""
    return {f"{q}:{n}": {"written": int(len(x)), "back": int(x.back.sum()), "in_answer": int(x.in_answer.sum())} for q, n in CASES for x in [S[(S.id == q) & (S.number == n)]]}


# =============================================================================== Section 6: the side experiment (analyzed in side_experiment/)
def side_experiment():
    """The results of the side experiment as its own scripts wrote them, with counts of its design. Nothing is estimated again here."""
    rec, units = pd.read_pickle(SIDE / "records.pkl"), json.loads((SIDE / "units.json").read_text())["units"]
    read = pd.read_csv(LABELS / "experiment_reading.csv", dtype=str, keep_default_na=False)
    return {"results": json.loads((SIDE / "results.json").read_text()), "paired": json.loads((SIDE / "paired.json").read_text()),
            "design": {"numbers": len(units), "questions": int(rec.question.nunique()), "responses": int(len(rec))},
            "another_number_stated_as_fact": {"read": int((read.version == "competing").sum()), "has_its_meaning_on_the_page": int(((read.version == "competing") & (read.page_meaning == "yes")).sum())}}


# =============================================================================== main
def rounded(v):
    """Ten decimals, so that the file does not depend on the order in which values were added up."""
    if isinstance(v, dict):
        return {k: rounded(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [rounded(x) for x in v]
    return v if isinstance(v, (str, int, bool)) or v is None else round(float(v), 10)


def main():
    questions = load_questions()
    set_questions(questions)
    gold = load_gold(questions)
    everything, meta = load_sessions(gold)
    sessions = [s for s in everything if s["stem"] != EXCLUDED]
    G = gold_numbers(questions, gold, sessions)
    D = session_table(sessions, G, questions)
    F = number_table(sessions, G)
    H, S, A = lookup_table(sessions, F), spread_table(sessions, F), answer_table(sessions, G, D)
    days = collections.Counter(record(q["record"])["fetched"] for s in sessions for q in searches(s))
    N = {"meta": {**meta, "questions": len(questions), "sessions_recorded": len(everything), "sessions": len(sessions), "excluded": EXCLUDED,
                  "sessions_with_page_words_only": sum(s["arm"] != "summary" for s in sessions), "first_turn_queries": int(D.n_queries.sum()),
                  "excluded_first_turn_queries": len(first_turn(next(s for s in everything if s["stem"] == EXCLUDED))),
                  "search_dates": dict(sorted(days.items())), "models": {v: k for k, v in MODEL_NAME.items()}, "seed": SEED, "draws": DRAWS},
         "setup": setup(questions, gold),
         "first_turns": first_turns(D, G, questions), "misses_are_real": misses_are_real(sessions, G, questions), "recurrence": recurrence(D, G), "examples": examples(sessions, G),
         "numbers_written": {"distinctive": {grp: int((S.gold == v).sum()) for grp, v in GROUPS}, "strict": {grp: int((F.gold == v).sum()) for grp, v in GROUPS}},
         "comes_back": handed_back(F, H), "same_page": same_page(sessions, F), "spread": spread(S), "on_pages_that_sol_did_not_have": on_other_pages(sessions, F, gold, questions),
         "misses_often_written_often_seen": often_written_often_seen(H), "misses_and_scores": misses_and_scores(D), "four_misses": four_misses(S),
         "reaches_answer": reaches_answer(F, A), "facts_in_answers": facts_in_answers(sessions, D, G, gold), "outdated_values": outdated_values(sessions),
         "summaries": {**summaries.stated_as_fact(sessions, H), "sentences_copied_from_the_page": summaries.copied_sentences(sessions)}, "side_experiment": side_experiment()}
    NUMBERS.write_text(json.dumps(rounded(N), indent=1, sort_keys=True) + "\n")
    print("wrote", NUMBERS)


if __name__ == "__main__":
    main()
