# A Good Hunch

**Search Agents Write Part of the Answer Before They See a Result**

Sriram Selvam and Anneswa Ghosh, Independent Researchers

A search agent is expected to look up what it does not know. We recorded 1,499 sessions of four language models on 75 everyday questions
and read the queries that each agent wrote before it had seen a single result. We then compared them with a gold answer to each question,
written separately from web sources. In 34% to 61% of sessions, depending on the model, the first queries already contain a number from the
gold answer. By chance it would be 5% to 10%.

![Four first-turn queries with the numbers of the gold answer marked; the share of sessions whose first turn contains a gold number, by model; and the share of numbers in the gold answer by how many re-runs write them](docs/figure_3.png)

The search then hands nearly every number back, whether or not the gold answer has it. Nine in ten of those that it has reach the agent's
final answer. For these numbers the search is a check, not a lookup, and an evaluation that credits the search with them credits it with
what the agent brought.

## Check it yourself

You need Python 3.12 or newer. Nothing here calls a model or a search service.

```bash
python3 -m pip install -r requirements.txt
python3 -m analysis.from_shared_data
```

This recomputes one result from the raw text: how often the first queries contain a number from the designer's note, which
was written with each question. The rates are 56% for Luna and 73% to 76% for the other three models. It uses only the questions, their notes and the agents' own words.

To rebuild the tables and figures from the published results, and to run the tests:

```bash
sh reproduce.sh
```

The figures are typeset by LaTeX and need the packages `libertine`, `newtx`, `inconsolata` and `xcolor`.

## What is here

| Path | Contents |
|---|---|
| [`data/questions.jsonl`](data/questions.jsonl) | The 75 questions, each with the designer's note on what a good answer contains |
| [`data/first_turns.jsonl`](data/first_turns.jsonl) | All 3,125 queries that the agents wrote before their first result |
| [`results/numbers.json`](results/numbers.json) | Every number in the paper, with its interval and its counts |
| [`results/`](results) | The generated tables and figures |
| [`hunch/`](hunch) | The search agent, the rules for what counts as a number, the statistics |
| [`collect/`](collect) | Gold answers, sessions and judges, with every prompt |
| [`analysis/`](analysis) | From the recorded sessions to `numbers.json`, and a check of the paper's text against it |
| [`side_experiment/`](side_experiment) | The experiment that changes only the number in a query (Section 6), with the plans we wrote first |

**Not here: the search results.** The sessions used [Exa](https://exa.ai), whose
[terms](https://exa.ai/assets/Exa_Labs_Terms_of_Service.pdf) do not let us redistribute what the service returns. We left out the results, the
later queries and answers that agents wrote from them, and the gold answers, which a model wrote from web pages.
[`data/README.md`](data/README.md) lists each item.

## Run the study again

You need your own keys for Exa and for the four models on Azure OpenAI. Copy `.env.example` to `.env` and fill it in. These steps cost
money. Each one saves as it goes and resumes if you run it again.

```bash
python3 -m collect.gold_answers               # 75 gold answers, written from web pages
python3 -m collect.run_sessions               # 1,500 sessions: 75 questions, 4 models, 5 forms of results
python3 -m collect.judge --judge sol          # does each answer state each gold fact?
python3 -m collect.judge --judge astra
python3 -m collect.third_judge prepare        # bundles for a judge from another vendor
python3 -m collect.third_judge collect
```

To try the agent first, run one session:

```bash
python3 -m collect.run_sessions --questions MH04 --models gpt-6-luna --arms text
```

Then follow [`side_experiment/README.md`](side_experiment/README.md), and run everything with `sh reproduce.sh all`. The web changes, so a new
run measures the same things on different pages.

If you have the LaTeX source of the paper, this checks 69 of its sentences against the results:

```bash
python3 -m analysis.check_paper main.tex
```

## Words used in the code

| Code | Paper |
|---|---|
| Luna, Terra, Sol, Astra | The models `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.2-sol` and `gpt-6.2-astra` |
| gold, miss | A number that is in the gold answer, or not |
| `strict`, `loose`, `distinctive` | The three definitions of a number (Section 2.5) |
| arm: `text`, `broad`, `highlights`, `text_highlights`, `summary` | Form of results: page text, long page text, highlights, text and highlights, summaries |
| `wrote`, `did_not_write` | Sessions on the same question that did or did not have the number in their first queries |
| `est`, `lo`, `hi` | An estimate and its 95% interval, from 10,000 bootstrap draws over questions |

## License

[MIT](LICENSE). To cite the paper, see [`CITATION.cff`](CITATION.cff).
