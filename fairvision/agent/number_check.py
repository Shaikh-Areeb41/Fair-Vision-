"""Reject text that states a number no tool returned."""
from __future__ import annotations

import re

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")
WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|"
    r"seventy|eighty|ninety|hundreds?|thousands?|millions?|dozens?|half|halves|thirds?\s+of|a\s+third|quarters?|"
    r"twice|thrice|double[sd]?|triple[sd]?)\b", re.IGNORECASE)
NUMBER = re.compile(r"(\d+(?:,\d{3})*(?:\.\d+)?)(\s*(?:%|٪|percent(?:age points?)?|points?\b|x\b|×|times\b))?",
                    re.IGNORECASE)
PLAIN_NAME = re.compile(r"^[\w.\-]{1,40}$")


class Allowed:
    def __init__(self) -> None:
        self.counts: set[int] = set()
        self.percents: set[float] = set()
        self.decimals: set[float] = set()

    def add_count(self, *values: int) -> None:
        self.counts.update(int(v) for v in values)

    def add_rate(self, *values: float) -> None:
        self.percents.update(abs(float(v)) * 100 for v in values)
        self.add_decimal(*values)

    def add_decimal(self, *values: float) -> None:
        self.decimals.update(abs(float(v)) for v in values)


def unsupported(text: str, allowed: Allowed, names=()) -> list[str]:
    """The numbers in `text` that are not backed by `allowed`."""
    text = text.translate(DIGITS)
    for name in sorted(names, key=len, reverse=True):
        # Only identifier-like column names are excused, so a sentence cannot hide as a name.
        if PLAIN_NAME.match(name):
            text = text.replace(name, " ")
    bad = [m.group(0) for m in WORDS.finditer(text)]
    for found in NUMBER.finditer(text):
        token, unit = found.group(1).replace(",", ""), (found.group(2) or "").strip().lower()
        places = len(token.partition(".")[2])
        value = float(token)

        def backed(values) -> bool:
            return any(round(v, places) == value for v in values)

        if unit in ("x", "×", "times"):
            ok = False
        elif unit:
            ok = backed(allowed.percents)
        elif places:
            ok = backed(allowed.decimals)
        else:
            ok = int(value) in allowed.counts
        if not ok:
            bad.append(found.group(0).strip())
    return bad
