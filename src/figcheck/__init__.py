"""Check that the figures in a RAG answer appear in the sources it cites."""

from .check import MISSING_SOURCE, UNCITED, UNSUPPORTED, WRONG_SOURCE, Finding, Report, check, check_batch, guard
from .citations import Sentence, split_sentences
from .numbers import Number, find_numbers

__all__ = [
    "check",
    "check_batch",
    "guard",
    "Report",
    "Finding",
    "find_numbers",
    "Number",
    "split_sentences",
    "Sentence",
    "UNSUPPORTED",
    "WRONG_SOURCE",
    "UNCITED",
    "MISSING_SOURCE",
]
__version__ = "0.1.0"
