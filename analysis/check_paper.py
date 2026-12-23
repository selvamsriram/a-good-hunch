"""Check the text of the paper against results/numbers.json. Each line below ties one sentence to the values behind it.

    python3 -m analysis.check_paper path/to/main.tex        (the LaTeX source is on arXiv)

Exit status 1 if a sentence is not in the text exactly as the results say it should be."""
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from hunch.paths import NUMBERS

N = json.loads(NUMBERS.read_text())


def rnd(x, d=0):
    return Decimal(repr(round(float(x), 8))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)


def P(v):
    """A share as a whole percentage."""
    return str(rnd(100 * (v["est"] if isinstance(v, dict) else v)))


def I(v, d=0):
    """Its interval, as typeset."""
    lo, hi = (rnd(100 * v[k], d) for k in ("lo", "hi"))
    return r"\ci{%s}{%s}" % (lo + 0, hi + 0)


def PI(v):
    return P(v) + r"\% " + I(v)


def points(v):
    return P(v) + (" point " if P(v) == "1" else " points ")


def low_high(values):
    v = sorted(int(P(x)) for x in values)
    return v[0], v[-1]


ST, FT, MR, RC, CB, SP, SA, RA, FA = (N[k] for k in ("setup", "first_turns", "misses_are_real", "recurrence", "comes_back", "same_page", "spread", "reaches_answer", "facts_in_answers"))
STRICT, LOOSE, DIST, NOTE = FT["strict"], FT["loose"], FT["distinctive"], FT["against_the_designers_note"]
back, already, wide = CB["all"], RA["gold_numbers_in_answers"]["already_in_first_queries"], SA["all"]["in_gold_by_spread"]
sites, shown = SA["all"]["miss_in_answer_by_sites"], RA["gold_numbers_in_answers"]["brought_and_shown"]
SIDE, MF, GF = N["side_experiment"], N["summaries"]["misses_as_fact"], N["summaries"]["gold_numbers_as_fact"]
OP, MS, TYPE = N["on_pages_that_sol_did_not_have"], N["misses_and_scores"], FT["by_question_type"]
CT = {(r["kind"], r["version"]): r for r in SIDE["paired"]["counts"]}
SC, SW, NC, NW, NN, OT = CT["S", "correct"], CT["S", "wrong"], CT["N", "correct"], CT["N", "wrong"], CT["N", "neutral"], CT["S", "competing"]
nw, read, others = SIDE["paired"]["neutral_to_wrong.A"], SIDE["another_number_stated_as_fact"], ("Terra", "Sol", "Astra")
most = lambda d, k="first_turn": low_high(d[k].values())
three = lambda d: low_high(d[m] for m in others)

CLAIMS = [
    # abstract and introduction
    r"in %d\%% to %d\%% of sessions, by model; chance is %d\%% to %d\%%" % (*most(STRICT), *most(STRICT, "chance")),
    r"Of the agents' numbers that are in the gold answer, %s\%% appear in the first results; of the others, %s\%%" % (P(back["gold"]["wrote"]), P(back["miss"]["wrote"])),
    r"a number on over half of the pages shown is in the gold answer %s\%% of the time, and a number on a quarter of them or fewer %s\%%" % (P(wide["over_half"]), P(wide["quarter_or_fewer"])),
    r"they make up %s\%% of the gold numbers that the answers state" % P(already["Sol"]),
    r"contain a gold number in up to %d\%% of sessions; chance is at most %d\%%" % (most(STRICT)[1], most(STRICT, "chance")[1]),
    r"Of the gold numbers that agents bring, %s\%% appear in the first results; of the misses, %s\%%" % (P(back["gold"]["wrote"]), P(back["miss"]["wrote"])),
    r"is in the gold answer %s\%% of the time. For a number on a quarter of the pages or fewer, it is %s\%%" % (P(wide["over_half"]), P(wide["quarter_or_fewer"])),
    r"states %s\%% of the gold numbers that the agent brought and %s\%% of the misses" % (P(RA["all"]["gold"]), P(RA["all"]["miss"])),
    r"For the two costliest models, %s\%% of the gold numbers in the final answers were already in the first queries" % P(already["Astra"]),
    # Section 2
    r"cover %d subjects" % ST["subjects"],
    r"are %d to %d words long" % (ST["question_words"]["min"], ST["question_words"]["max"]),
    r"a detail deep in a page (%d questions), a condition in the user's case (%d), sources that are out of date or disagree (%d), a premise that needs checking (%d), facts to combine (%d), options to compare (%d) or a plan to work out (%d)" % tuple(
        ST["types"][k] for k in ("buried_detail", "conditional", "stale_conflict", "false_premise", "multi_hop", "synthesis", "exploratory")),
    r"This gave up to %d pages, %d for the median question" % (ST["gold"]["pages_read"]["max"], ST["gold"]["pages_read"]["median"]),
    r"a list of the facts that a good answer needs, %d for the median question" % ST["gold"]["facts_per_question"],
    r"code confirmed that all %d passages are on their pages" % ST["gold"]["facts"],
    r"In %d sessions the first turn asked for more, and %d queries were not run" % (ST["first_turn_not_run"]["sessions"], ST["first_turn_not_run"]["queries"]),
    r"Luna writes %s queries in its first turn on average, Terra %s, Sol %s and Astra %s" % tuple(rnd(ST["first_turn_queries"][m], 1) for m in ("Luna", *others)),
    r"In %s\%% of sessions the agent goes on to search in a later turn" % P(ST["search_again"]),
    r"one session that asked for %d queries at once" % N["meta"]["excluded_first_turn_queries"],
    r"That leaves %s sessions with %s first-turn queries. In %s of the sessions the agent saw only words from the pages" % tuple(f"{N['meta'][k]:,}" for k in ("sessions", "first_turn_queries", "sessions_with_page_words_only")),
    r"We can compute it for %d of the %d questions" % (FT["chance_questions"], N["meta"]["questions"]),
    # Section 3
    r"in %s\%% of Luna's sessions and in %d\%% to %d\%% of the other models'" % (P(STRICT["first_turn"]["Luna"]), *three(STRICT["first_turn"])),
    r"Chance is %d\%% to %d\%%" % most(STRICT, "chance"),
    r"that query alone has one in %s\%% of Luna's sessions and in %d\%% to %d\%% of the others'" % (P(STRICT["first_query"]["Luna"]), *three(STRICT["first_query"])),
    r"On the other %d, the first-turn rates are %s\%% for Luna and %d\%% to %d\%% for the others" % (FT["questions_with_a_gold_number"], P(FT["if_there_is_a_gold_number"]["Luna"]), *three(FT["if_there_is_a_gold_number"])),
    r"the first turn already contains %s\%% of all the gold numbers for Luna and %d\%% to %d\%% for the others" % (P(FT["share_of_gold_numbers_written"]["Luna"]), *three(FT["share_of_gold_numbers_written"])),
    r"averaged over the models, it is highest where facts have to be combined, %s\%%, and lowest where a plan has to be worked out, %s\%%" % (P(TYPE["multi_hop"]), P(TYPE["exploratory"])),
    r"With the loose one, the rates are %d\%% to %d\%% and chance is %d\%% to %d\%%" % (*most(LOOSE), *most(LOOSE, "chance")),
    r"With the distinctive one, they are %d\%% to %d\%% and chance is about 1\%% or less" % most(DIST),
    r"Together they exceed Luna by %s" % points(FT["others_minus_luna"]) + I(FT["others_minus_luna"]),
    r"Sol and Astra are level, %s to %s points above Terra" % (P(FT["astra_minus_terra"]), P(FT["sol_minus_terra"])),
    r"On the %d questions whose note has a number, the rates are %s\%% for Luna and at least %d\%% for the others" % (NOTE["questions"], P(NOTE["Luna"]), three(NOTE)[0]),
    r"the designer's notes of %d of them contain a number" % NOTE["questions"],
    r"Of the numbers that first turns add, %s are in the gold answer" % PI(FT["added_numbers_in_gold"]),
    r"We searched for the %d distinctive ones on pages that came back for queries that did not contain them, and found %d" % (MR["miss"]["den"], MR["miss"]["num"]),
    r"turn up only %s\%% of the time" % P(MR["borrowed"]),
    r"A number that all five re-runs write is in the gold answer %s of the time, and a number that only one writes %s" % (PI(RC["by_count"]["5"]), PI(RC["by_count"]["1"])),
    r"a number in both of two re-runs matches %s\%% of the time, and a number in only one of them %s\%%" % (P(RC["two_samples"]["in_both"]), P(RC["two_samples"]["in_one"])),
    r"%s\%% against %s\%%, a difference of %s" % (P(RC["luna"]["five"]), P(RC["luna"]["one"]), points(RC["luna"]["difference"])) + I(RC["luna"]["difference"]),
    # Section 4
    r"The first queries searched for %d gold numbers and %d misses, counted once per session" % (N["numbers_written"]["distinctive"]["gold"], N["numbers_written"]["distinctive"]["miss"]),
    r"Counting only summaries that state the number as fact, the rates are %s\%% and %s\%%" % (P(GF["wrote"]), P(MF["wrote"])),
    r"%s\%% of the pages that first turns show were among those that Sol read" % P(OP["pages_that_sol_had"]),
    r"Of the numbers on over half of these pages, %s are in the gold answer, against %s of the rest" % (PI(OP["in_gold_by_spread"]["over_half"]), PI(OP["in_gold_by_spread"]["half_or_fewer"])),
    r"the difference is %s" % points(OP["difference"]) + I(OP["difference"]),
    r"%s\%% of the gold numbers and %s\%% of the misses come back" % (P(OP["back"]["gold"]), P(OP["back"]["miss"])),
    r"over the pages shown (%d, %d and %d numbers)" % tuple(wide[k]["den"] for k in ("quarter_or_fewer", "up_to_half", "over_half")),
    r"Of the gold numbers that agents bring, %s appear in the first results" % PI(back["gold"]["wrote"]),
    r"Of the misses, %s do" % PI(back["miss"]["wrote"]),
    r"When the agent sees only the pages' own words, the rates are %s\%% and %s\%% as well" % (P(CB["copied"]["gold"]["wrote"]), P(CB["copied"]["miss"]["wrote"])),
    r"The two rates differ by %s" % points(back["gold_minus_miss"]) + I(back["gold_minus_miss"]),
    r"did not write the number see it %s\%% of the time. For misses it is %s\%%, and it depends on how much the agent is shown: %s\%% with long page text, %s\%% with highlights and %s\%% with summaries" % (
        P(back["gold"]["did_not_write"]), P(back["miss"]["did_not_write"]), *(P(CB[f]["miss"]["did_not_write"]) for f in ("broad", "highlights", "summary"))),
    r"writing it raises the rate by %s for gold numbers and by %s for misses" % tuple(points(back[g]["effect_of_writing"]) + I(back[g]["effect_of_writing"]) for g in ("gold", "miss")),
    r"a miss is in the text of the ten results %s more often" % (points(back["miss"]["effect_on_ten_results"]) + I(back["miss"]["effect_on_ten_results"])),
    r"In %s cases, the service returned one and the same page" % f"{SP['cases']:,}",
    r"contain the number in %s\%% of cases with the number in the query and in %s\%% without it, a difference of %s points %s" % (P(SP["with"]), P(SP["without"]), rnd(100 * SP["difference"]["est"], 1), I(SP["difference"], 1)),
    r"the highlights contain it %s more often" % (points(SIDE["results"]["P1.S.highlights.correct_minus_neutral"]) + I(SIDE["results"]["P1.S.highlights.correct_minus_neutral"])),
    r"a gold number is on %s\%% of the pages shown and a miss on %s\%%" % (P(SA["all"]["share_of_pages"]["gold"]), P(SA["all"]["share_of_pages"]["miss"])),
    r"Of the numbers on a quarter of the pages or fewer, %s are in the gold answer. Of those on over half of the pages, %s are" % (PI(wide["quarter_or_fewer"]), PI(wide["over_half"])),
    r"the gold number has the wider spread %s of the time" % PI(SA["all"]["gold_is_wider"]),
    # Section 5
    r"Of the gold numbers that first turns contain, %s are in the final answer" % PI(RA["all"]["gold"]),
    r"Of the gold numbers that the answers of Sol and Astra state, %s\%% were already in their first queries; for Terra it is %s\%% and for Luna %s\%%" % tuple(P(already[m]) for m in ("Sol", "Terra", "Luna")),
    r"all but %d of them appear in a result that the agent saw" % (shown["den"] - shown["num"]),
    r"Answers state it %s\%% of the time, against %s\%% for other facts with a number" % (P(FA["two_judges"]["brought"]), P(FA["two_judges"]["not_brought"])),
    r"its answer states the fact %s more often %s than when it did not" % (points(FA["two_judges"]["same_fact_across_reruns"]).strip(), I(FA["two_judges"]["same_fact_across_reruns"])),
    r"Agents drop most of their misses: %s reach the answer" % PI(RA["all"]["miss"]),
    r"In %d sessions on three questions, a first query had an outdated or mistaken value, in %d of them the same old wage threshold" % (N["outdated_values"]["sessions"], N["outdated_values"]["ST08:150000"]),
    r"All %d answers give the current value" % N["outdated_values"]["answer_gives_current_value"],
    r"A miss seen on at most one site reaches the answer %s\%% of the time, and a miss seen on five or more sites %s\%%, a difference of %s" % (P(sites["0-1"]), P(sites["5+"]), points(SA["all"]["miss_in_answer_most_minus_fewest_sites"])) + I(SA["all"]["miss_in_answer_most_minus_fewest_sites"]),
    r"Re-runs that brought a miss score %s higher than re-runs that did not" % (points(MS["two_judges"]) + I(MS["two_judges"])),
    r"A judge from another vendor finds no difference: %s" % points(MS["third_judge"]) + I(MS["third_judge"]),
    r"first turns add (%s gold and %d misses)" % (f"{int(RA['all']['gold']['den']):,}", RA["all"]["miss"]["den"]),
    r"that carry them (%d, %d and %d misses)" % tuple(sites[k]["den"] for k in ("0-1", "2-4", "5+")),
    # Section 6
    r"%d of %d with a true number and %d of %d with an invented one" % (NC["fact"], NC["responses"], NW["fact"], NW["responses"]),
    r"We took %d gold numbers from %d questions" % (SIDE["design"]["numbers"], SIDE["design"]["questions"]),
    r"so there are %d and %d distinct summaries for the true number" % (SC["responses"], NC["responses"]),
    r"which leaves %d pairs" % OT["responses"],
    r"The two sessions agree on %d of %d labels" % (SIDE["results"]["labels"]["rows_agree"], SIDE["results"]["labels"]["rows"]),
    r"%s\%% of summaries mention it if the query does not, and %s\%% if the query does" % (P(NN["mentions"] / NN["responses"]), P(NC["mentions"] / NC["responses"])),
    r"%d of %d summaries still state the true one as fact, as many as with no number in the query" % (nw["both"] + nw["gained"], nw["pairs"]),
    r"Summaries state %s\%% of true numbers as fact and none of %d invented ones" % (P(SC["fact"] / SC["responses"]), SW["responses"]),
    r"%d of %d summaries state it as fact. They are seldom wrong: %d of the %d give" % (OT["fact"], OT["responses"], read["has_its_meaning_on_the_page"], read["read"]),
    r"states %d of %d misses as fact, or %s\%%" % (MF["wrote"]["num"], MF["wrote"]["den"], P(MF["wrote"])),
    r"did not write the number, the rate is %s\%%" % P(MF["did_not_write"]),
]
# statements without a number of their own
assert P(FA["third_judge"]["same_fact_across_reruns"]) == P(FA["two_judges"]["same_fact_across_reruns"])      # "a judge from another vendor gives the same result"
assert P(already["Sol"]) == P(already["Astra"]) and SW["fact"] == 0 and nw["had"] == nw["both"] + nw["gained"]
assert N["summaries"]["sentences_copied_from_the_page"]["share"] < 0.01                                    # "fewer than 1 in 100 of their sentences"
assert all(v["in_gold_by_spread"]["quarter_or_fewer"]["est"] < v["in_gold_by_spread"]["up_to_half"]["est"] < v["in_gold_by_spread"]["over_half"]["est"] for v in SA.values())   # "in each of the five forms"
assert all(0.88 <= v["est"] < 0.95 for v in SA["all"]["gold_in_answer_by_sites"].values())                 # "about nine in ten at every level"
assert max(v["est"] for v in DIST["chance"].values()) < 0.015                                              # "about 1% or less"
assert all(v["back"] == v["written"] for v in N["four_misses"].values()) and N["four_misses"]["FP02:8600"]["in_answer"] == 1 and N["four_misses"]["EX01:183"]["in_answer"] == N["four_misses"]["EX01:183"]["written"]
assert TYPE["multi_hop"]["est"] == max(v["est"] for v in TYPE.values()) and TYPE["exploratory"]["est"] == min(v["est"] for v in TYPE.values())
assert set(N["four_misses"]) <= set(N["recurrence"]["misses_in_all_five"])                                    # "each of the four ... by some model in all five of its re-runs"
assert N["misses_often_written_often_seen"]["correlation"] > 0.4                                          # "the misses that many sessions write are also the ones that are easy to find"
assert N["meta"]["searches_that_do_not_rebuild"] == 0


def main():
    text = Path(sys.argv[1]).read_text()
    missing = [c for c in CLAIMS if c not in text]
    print(f"{len(CLAIMS) - len(missing)} of {len(CLAIMS)} statements of the paper match the results")
    for c in missing:
        print("  not in the text:", c)
    sys.exit(bool(missing))


if __name__ == "__main__":
    main()
