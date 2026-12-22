"""Checking each figure in an answer against the sources its sentence cites."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field

from .citations import DEFAULT_MARKER, split_sentences
from .numbers import Number, find_numbers, same_value

UNSUPPORTED = "unsupported"
"""A figure that none of the sentence's cited sources contains."""
WRONG_SOURCE = "wrong_source"
"""A figure missing from the cited sources but present in another one."""
UNCITED = "uncited"
"""A sentence with figures and no citation at all."""
MISSING_SOURCE = "missing_source"
"""A citation marker that points at a source id you did not pass in."""


@dataclass
class Finding:
    kind: str
    sentence: str
    figure: str | None = None
    cited: list[str] = field(default_factory=list)
    found_in: list[str] = field(default_factory=list)

    def describe(self) -> str:
        cited = ", ".join(f"[{c}]" for c in self.cited) or "nothing"
        if self.kind == UNSUPPORTED:
            return f"{self.figure} is not in {cited}"
        if self.kind == WRONG_SOURCE:
            where = ", ".join(f"[{s}]" for s in self.found_in)
            return f"{self.figure} is not in {cited} but appears in {where}"
        if self.kind == UNCITED:
            return f"figures with no citation: {self.figure}"
        return f"cites {cited}, which was not provided"


@dataclass
class Report:
    findings: list[Finding]
    sentences: int
    figures: int

    @property
    def ok(self) -> bool:
        return not self.findings

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "sentences": self.sentences,
            "figures": self.figures,
            "findings": [asdict(f) for f in self.findings],
        }

    def to_junit_xml(self) -> str:
        """Render the report as a minimal JUnit XML test suite for CI."""
        from xml.sax.saxutils import escape

        failures = len(self.findings)
        cases = []
        if not self.findings:
            cases.append('  <testcase classname="figcheck" name="figures_grounded"/>')
        else:
            for idx, f in enumerate(self.findings, 1):
                msg = escape(f.describe())
                cases.append(
                    f'  <testcase classname="figcheck" name="finding_{idx}_{escape(f.kind)}">'
                    f'<failure message="{msg}">{escape(f.sentence)}</failure></testcase>'
                )
        body = "\n".join(cases)
        tests = max(1, failures)
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<testsuite name="figcheck" tests="{tests}" failures="{failures}">\n{body}\n</testsuite>\n'
        )


def check(
    answer: str,
    sources: Mapping[str | int, str],
    *,
    allow_rounding: bool = True,
    require_citations: bool = True,
    skip_years: bool = False,
    decimal_comma: bool = False,
    marker: re.Pattern[str] = DEFAULT_MARKER,
) -> Report:
    """Check every figure in ``answer`` against the sources its sentence cites.

    ``sources`` maps the ids used in the citation markers to the source text,
    for example ``{"1": "...", "2": "..."}``. Integer keys are accepted too.
    """
    texts = {str(k): v for k, v in sources.items()}
    source_numbers = {sid: find_numbers(t, decimal_comma=decimal_comma) for sid, t in texts.items()}

    findings: list[Finding] = []
    sentences = split_sentences(answer, marker)
    total = 0

    for sent in sentences:
        figures = find_numbers(sent.text, skip_years=skip_years, decimal_comma=decimal_comma)
        total += len(figures)

        missing = [c for c in sent.cited if c not in texts]
        if missing:
            findings.append(Finding(MISSING_SOURCE, sent.raw, cited=missing))
        cited = [c for c in sent.cited if c in texts]

        if not figures:
            continue
        if not sent.cited:
            if require_citations:
                findings.append(Finding(UNCITED, sent.raw, figure=", ".join(f.text for f in figures)))
            continue

        for fig in figures:
            if _found(fig, cited, source_numbers, allow_rounding):
                continue
            elsewhere = [s for s in texts if s not in cited and _found(fig, [s], source_numbers, allow_rounding)]
            kind = WRONG_SOURCE if elsewhere else UNSUPPORTED
            findings.append(Finding(kind, sent.raw, figure=fig.text, cited=list(sent.cited), found_in=elsewhere))

    return Report(findings=findings, sentences=len(sentences), figures=total)


def _found(fig: Number, ids: list[str], numbers: dict[str, list[Number]], allow_rounding: bool) -> bool:
    for sid in ids:
        for n in numbers.get(sid, ()):
            if fig.percent and not n.percent:
                continue  # "21%" is not supported by "21 centres"
            if same_value(fig, n, allow_rounding=allow_rounding):
                return True
    return False


def check_batch(
    items: list[tuple[str, Mapping[str | int, str]]],
    *,
    allow_rounding: bool = True,
    require_citations: bool = True,
    skip_years: bool = False,
    marker: re.Pattern[str] = DEFAULT_MARKER,
) -> dict:
    """Run ``check`` across a list of ``(answer, sources)`` pairs and summarize."""
    reports = [
        check(
            answer,
            sources,
            allow_rounding=allow_rounding,
            require_citations=require_citations,
            skip_years=skip_years,
            marker=marker,
        )
        for answer, sources in items
    ]
    passed = sum(1 for r in reports if r.ok)
    return {
        "total": len(reports),
        "passed": passed,
        "failed": len(reports) - passed,
        "ok": passed == len(reports),
        "reports": [r.to_dict() for r in reports],
    }


def guard(
    generate_fn,
    sources: Mapping[str | int, str],
    *,
    retries: int = 1,
    allow_rounding: bool = True,
    require_citations: bool = True,
    skip_years: bool = False,
    marker: re.Pattern[str] = DEFAULT_MARKER,
) -> tuple[str, Report]:
    """Call ``generate_fn(feedback)``, verify with ``check()``, and retry once with findings if it fails."""
    feedback: str | None = None
    for attempt in range(retries + 1):
        answer = generate_fn(feedback)
        report = check(
            answer,
            sources,
            allow_rounding=allow_rounding,
            require_citations=require_citations,
            skip_years=skip_years,
            marker=marker,
        )
        if report.ok or attempt >= retries:
            return answer, report
        feedback = "Fix these ungrounded figures: " + "; ".join(f.describe() for f in report.findings)
    return answer, report
