# Data

## Shared

**`questions.jsonl`**: the 75 questions, one per line. Claude Fable 5.2 wrote them and their notes to our specifications, and we
checked every question.

| Field | Meaning |
|---|---|
| `id` | The letters give the type: BD buried detail, CD conditional, ST out-of-date or conflicting sources, FP premise to check, MH several facts to combine, SY options to compare, EX plan to work out |
| `question` | What the agent was asked |
| `probe` | The designer's note on what a good answer contains, written with the question, before any run. It may be out of date. No agent ever saw it |
| `type`, `domain`, `time_sensitive`, `premise` | Type, subject, whether the answer changes over time, whether the user's assumption is false |

**`first_turns.jsonl`**: the first turn of each of the 1,499 sessions, one per line.

| Field | Meaning |
|---|---|
| `question`, `model`, `arm` | Which session. `arm` is the form of results, which the agent had not seen yet |
| `queries` | All queries of the first turn, in order and word for word |
| `ran` | How many of them ran. The limit is three per turn |

## Not shared

Exa's [Terms of Service](https://exa.ai/assets/Exa_Labs_Terms_of_Service.pdf) (Section 4.2) do not let customers copy or distribute information
obtained through the service without permission. We therefore left out:

| Item | Why |
|---|---|
| Search results: page text, highlights, summaries, addresses | They are what the service returned |
| Later queries and final answers | Agents wrote them after reading results, and often repeat their words |
| Gold answers | A model wrote them from pages found through the service, with quotations |
| Judge verdicts on single facts, labels of single sentences | They follow the gold answers and the summaries line by line |
| Figure 1 and Table 2 | They quote web pages. The code that makes them is here |

What remains from these files is in `results/numbers.json`: rates and counts, and the marks on the four example queries of Figure 3a.

## Layout of a new run

The scripts write to `data/collected/`, which git ignores. Set `HUNCH_DATA` to use another folder.

| Path | Written by |
|---|---|
| `searches/<key>.json` | Each distinct query with the raw response, stored once and reused |
| `gold/<question>.json` | `collect.gold_answers` |
| `sessions/<question>__<model>__<arm>.json` | `collect.run_sessions` |
| `grades_sol/`, `grades_astra/` | `collect.judge` |
| `third_judge/grades.csv` | `collect.third_judge collect` |
| `labels/summary_mentions.csv` | You: one label per summary sentence with a miss, or with a gold number that the session wrote. `analysis.analyze` writes the sentences to `to_label.csv` |
| `labels/experiment_reading.csv` | You: for each summary that states another number as fact, columns `version` (`competing`) and `page_meaning` (`yes` if the page gives the number that meaning) |
| `side_experiment/` | [`side_experiment/`](../side_experiment/README.md) |
| `quotations.json` | You, only for Figure 1 and Table 2: the passages to quote. The fields are those read in `figures/fig_teaser.py` and `analysis/make_tables.py` |
