"""Splitting an answer into sentences and reading the citation markers on each."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .numbers import normalise

# [1]  [1, 2]  [1-3]  [2,4-6]
DEFAULT_MARKER = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]")

# Words that end in a full stop without ending the sentence.
_ABBREVIATIONS = {
    "al",
    "approx",
    "ca",
    "cf",
    "e.g",
    "eg",
    "etc",
    "fig",
    "figs",
    "i.e",
    "ie",
    "no",
    "nos",
    "p",
    "pp",
    "ref",
    "refs",
    "suppl",
    "tab",
    "vol",
    "vs",
}


@dataclass
class Sentence:
    text: str
    """The sentence with its citation markers removed."""
    cited: list[str] = field(default_factory=list)
    """Source ids from the markers, in the order they first appear."""
    raw: str = ""
    """The sentence as it was written, markers included."""


def expand_marker(body: str) -> list[str]:
    """Turn the inside of a marker such as ``1, 3-5`` into ``["1", "3", "4", "5"]``."""
    ids: list[str] = []
    for part in body.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            if lo <= hi and hi - lo < 100:
                ids.extend(str(i) for i in range(lo, hi + 1))
                continue
        ids.append(part)
    return ids


def split_sentences(answer: str, marker: re.Pattern[str] = DEFAULT_MARKER) -> list[Sentence]:
    """Split ``answer`` into sentences and attach each citation marker to its sentence.

    A marker written straight after the full stop (``...in 2021.[3]``) belongs
    to the sentence before it, which is how many writers and models place them.
    """
    text = normalise(answer)
    chunks = _split(text, marker)
    sentences: list[Sentence] = []
    for chunk in chunks:
        cited: list[str] = []
        for m in marker.finditer(chunk):
            for sid in expand_marker(m.group(1)):
                if sid not in cited:
                    cited.append(sid)
        clean = re.sub(r"\s{2,}", " ", marker.sub(" ", chunk)).strip()
        if clean or cited:
            sentences.append(Sentence(text=clean, cited=cited, raw=chunk.strip()))
    return sentences


def _split(text: str, marker: re.Pattern[str]) -> list[str]:
    out: list[str] = []
    start = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\n" and i + 1 < n and text[i + 1] == "\n":
            out.append(text[start:i])
            start = i + 2
            i += 2
            continue
        if ch in ".!?" and _ends_sentence(text, i):
            j = i + 1
            # keep markers that sit right after the full stop
            while True:
                m = marker.match(text, j)
                if not m:
                    break
                j = m.end()
            out.append(text[start:j])
            start = j
            i = j
            continue
        i += 1
    out.append(text[start:])
    return [c for c in out if c.strip()]


def _ends_sentence(text: str, i: int) -> bool:
    nxt = text[i + 1] if i + 1 < len(text) else ""
    if nxt.isdigit():
        return False  # decimal point
    if text[i] == ".":
        word = re.search(r"([A-Za-z.]+)$", text[:i])
        if word and word.group(1).lower().rstrip(".") in _ABBREVIATIONS:
            return False
        if word and len(word.group(1)) == 1 and word.group(1).isupper():
            return False  # an initial, as in "J. Smith"
    rest = text[i + 1 :]
    return rest == "" or rest[0] in " \n\t[\"')"
