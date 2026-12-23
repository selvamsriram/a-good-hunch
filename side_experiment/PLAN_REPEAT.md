# Repeat run: plan written before any request

Written 2026-12-21, after the main experiment and after its paired analysis had been seen. Author approval for the spend: about $0.22 of search credit (110 requests). No language-model API is called.

## Why
In the main experiment, 10 of 110 page-figure pairs differ between the query with the number removed and the query with a wrong number in whether the summary states the page's true figure (5 lost, 5 gained). Without a repeat we cannot say how much of this is the planted number and how much is variation between two requests for the same summary.

## Design
- The 110 requests of the main experiment with the number removed, on pages whose stored text states the figure, are sent once more. Address, query and every request setting are identical. Nothing else is sent.
- One request each. No request is repeated to get a different summary. Hard stop at a logged cost of $0.25.
- Responses go to `raw_repeat/`; the main experiment's files are not touched.

## Outcome
Mechanical, so no labels are needed: does the summary contain the page's true figure? (In the main run every summary in the number-removed condition that contains the true figure was labeled as stating it as fact.)
- Change rate, number removed against the same request repeated: the noise level.
- Change rate, number removed against wrong number, on the same mechanical outcome.
- Difference between the two change rates, paired by page-figure pair, question-level bootstrap (10,000 draws, seed 20261221).

## Reading it
- If the two change rates are similar, the paper says the changes under a wrong number are no more frequent than between two identical requests.
- If the wrong-number rate is clearly higher, the paper says the planted number disturbs some pages.
- If the repeated summaries are word-for-word the same as the first ones, the service returned stored summaries. The repeat then says nothing about noise, and the paper reports only that.
- An interval for the difference that includes zero does not show that the rates are equal.
