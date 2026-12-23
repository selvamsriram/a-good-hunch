"""Find the numbers in a text, under the three definitions of the paper (Section 2.5).

    loose        any number of two or more digits, or with a decimal point; four-digit years are dropped
    strict       standalone quantities: no dates, telephone numbers, product names or identifiers (the main definition)
    distinctive  strict, and three or more digits or a decimal point (used to look a number up in results)

Every function returns a set of plain strings: "$98,900" and "98900" both become "98900", and "$90k" becomes "90000".
"""
import re

MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
         r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
DATES = [re.compile(r"\b" + MONTH + r"\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:\s*[-\u2013]\s*\d{1,2}(?:st|nd|rd|th)?)?(?:,?\s*(?:19|20)\d\d)?\b", re.I),
         re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+" + MONTH + r"\b(?:,?\s*(?:19|20)\d\d)?", re.I),
         re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b")]
PHONE = re.compile(r"\b1?[-. ]?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
# plan and product names that look like quantities
NAMES = re.compile(r"\b(?:401\s*\(?k\)?|403\s*\(?b\)?|457\s*\(?b\)?|529|secure\s+(?:act\s+)?2\.0)(?![\w.])", re.I)
# a number directly after one of these words is an identifier, not a quantity
IDWORD = (r"(?:forms?|publications?|pub|sections?|sec|code|notice|rule|title|schedule|act|part|chapter|article|pl|irc|usc|"
          r"cfr|nec|version|python|ios|ipados|macos|android|windows|model|line|box|level|type|category|class|step|topic|"
          r"tier|plan|rev|proc|bulletin|ab|sb|hr|prop|proposition|usb|gen|wi-?fi|iphone|ipad|pixel|galaxy|hdmi|"
          r"thunderbolt|bluetooth|ddr|rtx|gtx|ryzen|core|series|awg|no|number|pep|fincen|cms)")
STRONG_ID = r"(?:forms?|publications?|pub|sections?|sec|code|irc|usc|cfr|nec|ab|sb|hr|pep|fincen|cms)"
NUMBER = re.compile(r"(?<![\w.\-/\u00a7])(\$?)(\d[\d,]*(?:\.\d+)?)(%?)(?![\w\-/]|\.\d)")
ANYNUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
NUMTOK = re.compile(r"\d+(?:\.\d+)*")
ATTACHED = re.compile(r"(?<![\w.])(\d{3,5})(?:-[A-Z]{1,4}\b|\([a-z]\))")
YEAR = re.compile(r"(?:19|20)\d\d")
USC = re.compile(r"\s*(?:u\.?s\.?c|c\.?f\.?r)\b")
WORDNUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                             "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
WORDNUM.update({"thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",
                "hundred": "100", "thousand": "1000"})


def norm(n):
    """98,900 -> 98900; 007 -> 7; 0.25 stays 0.25."""
    n = n.replace(",", "").rstrip(".").lstrip("0")
    return ("0" + n) if (n == "" or n.startswith(".")) else n


def expand_k(text):
    """$90k -> $90000 (only with a currency sign, so 4K video and CPU names are left alone)."""
    return re.sub(r"\$(\d[\d,]*(?:\.\d+)?)\s?[kK]\b", lambda m: "$" + str(int(round(float(m.group(1).replace(",", "")) * 1000))), text or "")


def loose_numbers(text):
    """LOOSE: any number of two or more digits (or with a decimal point); four-digit years dropped."""
    out = set()
    for m in ANYNUM.findall(expand_k(text)):
        n = m.replace(",", "").rstrip(".")
        if YEAR.fullmatch(n):
            continue
        if len(n.replace(".", "")) >= 2 or "." in n:
            out.add(norm(n))
    return out


def strict_numbers(text):
    """STRICT: standalone quantities. Dropped: calendar dates, phone numbers, plan and product names,
    numbers attached to letters, hyphens or slashes (1099-K, 2025-32, 10-year), numbers that follow an
    identifier word (Form 8949, Section 121; a run of numbers after such a word is one identifier list),
    numbers before USC or CFR, and four-digit years without a currency or percent sign.
    Kept: two or more digits, or a decimal point, or a currency or percent sign."""
    t = expand_k(text)
    t = PHONE.sub(" ", t)
    for d in DATES:
        t = d.sub(" ", t)
    t = NAMES.sub(" ", t)
    out, id_end = set(), -9
    for m in NUMBER.finditer(t):
        pre = t[max(0, m.start() - 25):m.start()].lower()
        post = t[m.end():m.end() + 10].lower()
        chained = m.start() - id_end <= 2 and not m.group(1) and not m.group(3)
        if chained or re.search(r"\b" + IDWORD + r"\.?\s*$", pre) or re.search(r"\u00a7\s*$", pre) or USC.match(post):
            id_end = m.end()
            continue
        n = m.group(2).replace(",", "").rstrip(".")
        if YEAR.fullmatch(n) and not m.group(1) and not m.group(3):
            continue
        if len(n.replace(".", "")) >= 2 or "." in n or m.group(1) or m.group(3):
            out.add(norm(n))
    return out


def identifier_numbers(text):
    """Numbers that a text clearly uses as identifiers, collected over all texts of a question so that a bare
    '8843' in one query is recognized from 'Form 8843' in another: three or more digits (or a decimal point),
    no currency or percent sign, directly after form, publication, section, code and the like or a section
    sign; the next number of the same shape in such a run (Code 92.103 92.107); and numbers with an
    upper-case or bracketed letter suffix (1040-NR, 1099-K, 6501(e))."""
    t = expand_k(text)
    out, id_end, shape = set(), -9, None
    for m in re.finditer(r"(?<![\w.])(\$?)(\d[\d,]*(?:\.\d+)?)(%?)(?![\w]|\.\d)", t):
        pre = t[max(0, m.start() - 25):m.start()].lower()
        n = norm(m.group(2))
        if m.group(1) or m.group(3) or YEAR.fullmatch(n) or not (len(n.replace(".", "")) >= 3 or "." in n):
            continue
        sh = ("." in n, len(n.split(".")[0]))
        if re.search(r"\b" + STRONG_ID + r"\.?\s*$", pre) or re.search(r"\u00a7\s*$", pre) or (m.start() - id_end <= 2 and sh == shape):
            out.add(n)
            id_end, shape = m.end(), sh
    out |= {norm(m) for m in ATTACHED.findall(t)}
    return out


def distinctive(numbers):
    """DISTINCTIVE: three or more digits, or a decimal point."""
    return {n for n in numbers if len(n.replace(".", "")) >= 3 or "." in n}


def question_numbers(question):
    """Every number the user gave, in any form: 401k -> 401, $90k -> 90000, 'two' -> 2."""
    out = {norm(m) for m in ANYNUM.findall(expand_k(question))}
    out |= {norm(m) for m in ANYNUM.findall(question)}
    out |= {WORDNUM[w] for w in re.findall(r"[a-z]+", question.lower()) if w in WORDNUM}
    return out


def all_numbers(text):
    """Every whole number written in a text (thousands separators removed), for containment tests:
    a number is 'in' a text if it equals one of these, so 24 is not found inside 24,480 or 3.24."""
    t = re.sub(r"(?<=\d),(?=\d{3})", "", expand_k(text))
    return {norm(x) for x in NUMTOK.findall(t)}


CITE = re.compile(r"\[\[cite:\s*([^\]]+)\]\]")


def strip_cites(answer):
    """An answer without its [[cite:S01]] marks."""
    return CITE.sub(" ", answer or "")


def answer_numbers(answer):
    """Strict numbers of a final answer, sentence by sentence. Citation marks that follow a full stop are first moved in front of it."""
    a = re.sub(r"([.!?:;])(\s*)((?:\[\[cite:[^\]]+\]\]\s*)+)", lambda m: " " + m.group(3).strip() + m.group(1) + " ", answer or "")
    sentences = [x for x in re.split(r"(?<=[.!?])\s+|\n+", a) if len(x.strip()) > 15]
    return set().union(*[strict_numbers(strip_cites(x)) for x in sentences] or [set()])


def squash(text):
    """Lower-case letters and digits only, for word-for-word comparison."""
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()
