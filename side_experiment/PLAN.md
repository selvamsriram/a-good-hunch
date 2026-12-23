# Controlled summary experiment: plan written before any request

Written 2026-12-21, before the first request to the search service. Author approval for the spend: up to about $3 of search credit. No language-model API is called.

## Question
When an agent's query carries a figure, does the search service's query-specific summary of a fixed page change with that figure alone? In particular, does it state a wrong figure as fact for a page that does not contain it?

## Design
- Units, pages and queries are fixed by `build_units.py` (seed 20261221) and stored in `units.json` before any request: 55 reference figures on 29 questions, 110 pages whose stored text states the figure (29 of them the page the rubric quotes for it) and 55 pages of the same question whose stored text is complete and lacks it.
- For each unit one real agent query that carried the figure is edited so that only the number changes:
  - **neutral**: the number removed;
  - **correct**: the query as the agent sent it;
  - **wrong**: the number replaced by a value that is in neither the reference text nor any page stored for the question;
  - **competing** (pages that state the figure only): the number replaced by another quantity that is on that page and is not a reference figure.
- One request per page and version to the service's contents endpoint, with the page address fixed and the edited query as the summary query (and as the highlights query): 598 requests. Each response's page text is stored, so that we can check the page content is the same across versions and whether the returned text has the figure.
- Stopping rule: all 598 requests, once each; stop early only if the logged cost reaches $2.90 or the service reports no credit. Units are in random order, so an early stop leaves a random subset. No request is repeated to get a different summary.

## Outcomes
Mechanical: whether the summary (and the highlights) contain the asked figure, the wrong figure, the correct figure. Read, blind to version and to which figure is correct: for each summary that mentions the asked number, whether it states it as fact, says the page does not state it, corrects it (and to what), or other.

## Predictions (ours, before the data)
1. **The figure alone moves the mention.** On pages that state the figure, the summary mentions it more often in the correct version than in the neutral one. Observational estimate on the same page: 95% against 62%. We expect a difference above 0.15 here, smaller than 0.33 because the rest of the query is now held fixed.
2. **False affirmation is rare but not zero.** With a wrong figure and a page that does not contain it, we expect the summary to state the wrong figure as fact in 2% to 10% of cases, and to deny or correct it in most of the rest. We will call the rate non-zero only if the interval excludes 1%.
3. **Recovery.** On pages that state the figure, in the wrong version, the summary gives the correct figure in at least 60% of cases.
4. **Wrong denials.** On pages whose returned text states the figure, in the correct version, the summary says the page does not state it in 5% to 15% of cases (observational: 9% to 10%).
5. **Unsupported affirmation of a true figure.** On pages whose returned text lacks the figure, in the correct version, the summary states it as fact in 5% to 20% of cases (observational: 13%).
6. **Competing figures are affirmed more than wrong ones.** A number that is on the page with another meaning is stated as the asked quantity more often than a number that is nowhere on the page.

The result we would find most valuable is a clear answer to prediction 2 in either direction: a non-zero false-affirmation rate shows that a query can draw apparent support from a page that never gave it; a rate near zero shows that the summaries resist a wrong figure. Both will be reported as they come out, together with every prediction that fails.

## Analysis
Question-level percentile bootstrap (10,000 draws, fixed seed), paired within page across versions. Primary: predictions 1 and 2. Everything else is secondary. Highlights serve as the comparison that can select but cannot write.

## What this cannot show
One search service on one day; the summarizer's input may differ from the returned page text; labels by a language model unless a person checks them; no answering model in the loop, so no claim about what an agent then writes.
