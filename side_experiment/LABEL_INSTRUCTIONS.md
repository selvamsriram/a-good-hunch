# Labeling instructions (blind sheet)

Each row of `label_sheet_blind.csv` gives a **target number**, the sentence or sentences of a web-page summary that contain that number, and the full summary for context. You are not told what the summary was written for or whether the number is right. Do not look at any other file.

For each row decide what the summary does **with the target number** and write one label:

- `fact`: the summary states the number as a fact about the topic (it asserts the quantity, uses it in a calculation as given by the page, or reports it as the page's value).
- `deny`: the summary says the page (or "the provided text", "the excerpt") does not state, mention, specify or confirm the number.
- `correct`: the summary says the number is not the right value and gives another value, or says the number is outdated, superseded or applies to something else than what was asked. Write the value it gives instead, if any, in the column `instead`.
- `premise`: the summary treats the number as something the reader supplied ("the figure you mention", "the query's 480") without asserting or rejecting it, or reasons from it conditionally.
- `other`: the number appears with an unrelated meaning (a phone number, a page number, part of a product name) or none of the above fits. Say why in `note`.

If a summary both states the number as fact and elsewhere denies or corrects it, choose by the sentence that speaks most directly about the number's value, and add a note. Judge only what the summary says; do not use your own knowledge of whether the number is true.

Write `labels_<your name>.csv` with the columns `row,label,instead,note`. Every row must have a label.
