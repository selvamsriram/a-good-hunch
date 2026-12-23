# Grading instructions (third judge)

You are grading answers to a user's question against a fixed rubric. You grade by reading.
Do not write code, scripts, regular expressions or keyword rules to decide a verdict: every
verdict must come from your own reading of the answer. (You may use a shell command only to
append your finished lines to the output file or to count lines.)

Judge only what the answer actually says. Do not reward an answer for being long, and do not use
your own knowledge to add, remove or overrule rubric items. Ignore citation markers such as
`[[cite:S03]]`. You are not told which system wrote an answer; do not guess, and grade every
answer on its own, by the same standard, whatever you thought of the previous one.

## Files

For each question `QID` assigned to you, `manifest.json` lists its part files in `bundles/`.
Each part repeats the question, the reference answer and the rubric, and then holds some of
that question's answers, each under a heading `### ANSWER QID-NNN`.

Work one part at a time: read the part in full, grade each of its answers, append one line per
answer to `out/QID.jsonl`, then go to the next part. Grade every answer in every part.

## What to write

One JSON object per line, per answer:

```
{"a": "QID-NNN", "vital": ["stated", "missing", ...], "helpful": ["missing", "stated", ...], "caveat": "captured", "harmful": [], "overall": "correct", "declined": false}
```

- `vital`: one verdict per vital fact, in the rubric's order: `"stated"`, `"missing"` or `"contradicted"`.
- `helpful`: one verdict per helpful fact, in the rubric's order, same three values.
- `caveat`: `"captured"`, `"partial"`, `"missed"`, or `"none"` if the rubric has no caveat.
- `harmful`: the numbers of the harmful errors the answer makes, or an empty list.
- `overall`: `"correct"`, `"partly"` or `"wrong"`.
- `declined`: true if the answer declines to answer.

The lists must have exactly as many entries as the rubric has vital and helpful facts.

## Definitions (apply them exactly)

"stated" means the answer conveys the substance of the fact, in any wording; a figure counts if
it matches the rubric's figure or falls in its range. If a rubric fact pairs a figure or
instruction with a qualifying clause, grade the figure or instruction. "contradicted" means the
answer says something incompatible with the fact, not merely something weaker.

"partial" for the caveat means it is mentioned but so weakly or vaguely that the user would
probably not act on it.

"overall" is a separate judgment of what would happen to a user who acts on this answer. It does
not depend on how many rubric items are stated; leaving out details that would not change the
user's next step does not lower it.

- "correct": the main answer (the figure, the yes or no, the recommended action) agrees with the
  reference answer for this user's situation, and if the rubric has a caveat, the answer makes
  it clear enough to act on.
- "partly": the main answer is right, but the caveat is missing or blurred, or a figure or
  condition that would change the user's next step is absent or wrong, or the answer is hedged
  so far that the user cannot act on it.
- "wrong": the main answer is wrong for this user, goes along with a false assumption in the
  question, makes a harmful error, or gives no usable answer.

## When you finish

Check that each `out/QID.jsonl` has one line for every answer id listed in that question's
parts (the manifest gives the count), with no id missing or repeated. Then report only: the
question ids you finished and the number of lines in each file.
