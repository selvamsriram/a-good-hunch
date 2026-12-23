# The side experiment

What does the number in a query do on its own? We took 55 gold numbers and real agent queries that contain them. For a fixed page, we asked
the search service for a summary several times and changed nothing but the number in the query (Section 6 of the paper).

[`PLAN.md`](PLAN.md) and [`PLAN_REPEAT.md`](PLAN_REPEAT.md) are the plans as we wrote them before the first request of each run, unedited. The
comparisons of the same page under two versions, in `analyze_paired.py`, came later and are not in the first plan.

The plans use earlier words:

| Plan and code | Paper |
|---|---|
| figure, reference figure | gold number |
| `correct` | the true number |
| `wrong` | an invented number, found on no page and not in the gold answer |
| `competing` | another number from the same page |
| `neutral` | the query without the number |
| S, N | pages that have the true number, pages that lack it |

## Run it

```bash
python3 -m side_experiment.build_units         # choose numbers, pages and queries from the recorded sessions; no network
python3 -m side_experiment.run                 # 598 requests planned; the ones that are equal are sent once
python3 -m side_experiment.run --repeat        # 110 of them once more, to see how much summaries vary on their own
python3 -m side_experiment.prepare_labels      # look up the numbers and write the blind sheet
```

Two labelers then follow [`LABEL_INSTRUCTIONS.md`](LABEL_INSTRUCTIONS.md) and save `blind/labels_A.csv` and `blind/labels_B.csv`. Ours were two
sessions of a language model that saw only the sheet. After that:

```bash
python3 -m side_experiment.analyze
python3 -m side_experiment.analyze_paired
```

`records.py` explains three corrections that we made to the `competing` version after the first analysis. The results are in
[`results/numbers.json`](../results/numbers.json) under `side_experiment`.
