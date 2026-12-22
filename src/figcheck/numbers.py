"""Finding numbers in text and deciding when two of them mean the same value."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

# Characters that show up in place of a plain hyphen-minus in copied text.
_MINUS = "\u2212\u2012\u2013\u2014\ufe63\uff0d"
_SPACES = "\u00a0"

_NUMBER = re.compile(
    r"""
    (?<![\w.])                          # not glued to a word or another number
    (?<![A-Za-z]-)                      # nor part of a name such as IL-13 or PD-1
    (?P<sign>[-+])?
    (?P<int>\d{1,3}(?:[,\u2009\u202f]\d{3})+|\d+)
    (?P<frac>\.\d+)?
    (?:[eE](?P<exp>[-+]?\d+))?
    (?P<pct>\s?%)?
    (?![\w])
    """,
    re.VERBOSE,
)


@dataclass(frozen=True)
class Number:
    """A number as written in the text, plus the value it stands for."""

    text: str
    value: Decimal
    decimals: int
    percent: bool
    start: int
    end: int


def normalise(text: str) -> str:
    """Make the characters that vary between PDFs, HTML and LLM output uniform."""
    for ch in _MINUS:
        text = text.replace(ch, "-")
    for ch in _SPACES:
        text = text.replace(ch, " ")
    return text


def find_numbers(text: str, *, skip_years: bool = False, decimal_comma: bool = False) -> list[Number]:
    """Return every number in ``text`` in reading order.

    Thousands separators (``1,234`` or a thin space) are folded into the value.
    With decimal_comma enabled, 0,72 is decimal but 1,200 remains grouped.
    A hyphen between two numbers is read as a range, not as a minus sign,
    so ``0.61-0.89`` gives two positive numbers.
    """
    text = normalise(text)
    found: list[Number] = []
    # Normalize only the scan buffer so Number.text and offsets refer to the input.
    # Three digits after a comma keep the existing thousands convention.
    scan = re.sub(r"(?<=\d),(?=\d)(?!\d{3}(?!\d))", ".", text) if decimal_comma else text
    for m in _NUMBER.finditer(scan):
        sign = m.group("sign") or ""
        if sign == "-" and m.start() > 0 and (text[m.start() - 1].isdigit() or text[m.start() - 1] == "%"):
            sign = ""  # "10-20" is a range
        digits = re.sub(r"[,\u2009\u202f]", "", m.group("int"))
        frac = m.group("frac") or ""
        exp = m.group("exp")
        raw = f"{sign}{digits}{frac}" + (f"e{exp}" if exp else "")
        try:
            value = Decimal(raw)
        except InvalidOperation:
            continue
        if skip_years and _looks_like_year(digits, frac, exp, m.group("pct")):
            continue
        start = m.start() if sign else m.start("int")
        found.append(
            Number(
                text=text[start : m.end()].strip(),
                value=value,
                decimals=len(frac) - 1 if frac else 0,
                percent=bool(m.group("pct")),
                start=start,
                end=m.end(),
            )
        )
    return found


def _looks_like_year(digits: str, frac: str, exp: str | None, pct: str | None) -> bool:
    return len(digits) == 4 and not frac and not exp and not pct and 1800 <= int(digits) <= 2100


def same_value(claimed: Number, source: Number, *, allow_rounding: bool = True) -> bool:
    """True when ``source`` supports ``claimed``.

    An exact match always counts. With ``allow_rounding`` a claim written with
    fewer decimals also matches a source value that rounds to it, so "12%" is
    supported by "12.3%" but "12.3%" is not supported by "12%".
    """
    if claimed.value == source.value:
        return True
    if not allow_rounding or claimed.decimals >= source.decimals:
        return False
    step = Decimal(1).scaleb(-claimed.decimals)
    return abs(source.value - claimed.value) <= step / 2
