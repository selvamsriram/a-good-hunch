"""Typeset the tables of the paper from results/numbers.json. No number is computed here.

    python3 -m analysis.make_tables      ->  results/tables/*.tex

Table 2 quotes four web pages. Its quotations are read from data/collected/quotations.json and checked against the stored searches, so that
table is made only where the collected data is."""
import json
import re
from decimal import ROUND_HALF_UP, Decimal

from hunch.paths import COLLECTED, NUMBERS, RESULTS, SEARCHES, SESSIONS

N, OUT = json.loads(NUMBERS.read_text()), RESULTS / "tables"


def percent(v):
    return Decimal(repr(round(100 * v["est"], 8))).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def esc(s):
    for k, v in {"\\": r"\textbackslash{}", "%": r"\%", "&": r"\&", "#": r"\#", "_": r"\_", "$": r"\$", "...": r"\ldots{}"}.items():
        s = s.replace(k, v)
    return s


def shade(text, number):
    """Set the number on the pale highlight."""
    out, at = "", 0
    for m in re.finditer(r"(?<![\d.,])\$?" + ",?".join(number) + r"%?(?![\d])", text):
        out += esc(text[at:m.start()]) + r"\qf{" + esc(m.group(0)) + "}"
        at = m.end()
    return out + esc(text[at:])


def forms_of_results():
    shown = [("text", "Page text", 5, "text, first 10,000 characters"), ("broad", "Long page text", 10, "text, first 15,000 characters"),
             ("text_highlights", "Text and highlights", 5, "page text and highlights"), ("highlights", "Highlights", 5, "passages copied out of it"),
             ("summary", "Summaries", 5, "a model's summary of it")]
    return "\n".join(rf"{name} & {pages} & {what} & {N['setup']['chars_per_search'][k] / 1000:.0f}\\" for k, name, pages, what in shown) + "\n"


def by_form():
    rows = []
    for k, name in (("text", "Page text"), ("broad", "Long page text"), ("highlights", "Highlights"), ("text_highlights", "Text and highlights"), ("summary", "Summaries"), ("all", "All forms")):
        back, kept = N["comes_back"][k], N["reaches_answer"][k]
        cells = (back["gold"]["wrote"], back["miss"]["wrote"], kept["gold"], kept["miss"])
        rows.append(("\\addlinespace[2pt]\n" if k == "all" else "") + f"{name} & " + " & ".join(str(percent(c)) for c in cells) + r"\\")
    return "\n".join(rows) + "\n"


def four_misses(quotations):
    def has(text, quotation):
        return all(part.strip() in text for part in quotation.split("..."))

    rows = []
    for c in quotations:
        t = json.loads((SESSIONS / f"{c['session']}.json").read_text())
        s = next(x for x in t["searches"] if has(x["query"], c["query"]))
        pages = [(r.get("text") or "").replace("\u2019", "'").replace("\n", " ") for r in json.loads((SEARCHES / s["cache_file"]).read_text())["response"]["results"] if c["site"] in r["url"]]
        n, number = N["four_misses"][c["miss"]], c["miss"].split(":")[1]
        assert s["turn"] == 1 and any(has(p, c["page"]) for p in pages) and n["back"] == n["written"], c["miss"]
        rows.append(rf"\raggedright {esc(c['about'])} & \raggedright\texttt{{{shade(c['query'], number)}}} & \raggedright ``{shade(c['page'], number)}'' ({c['site']}) & {n['written']} & {n['in_answer']} & \raggedright {c['reading']}\tabularnewline")
    return "\n\\addlinespace[2pt]\n".join(rows) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shown.tex").write_text(forms_of_results())
    (OUT / "forms.tex").write_text(by_form())
    path = COLLECTED / "quotations.json"
    if path.exists():
        (COLLECTED / "cases.tex").write_text(four_misses(json.loads(path.read_text())["table_2"]))
    print("wrote", OUT, "" if path.exists() else "(Table 2 quotes web pages and needs the collected data)")


if __name__ == "__main__":
    main()
