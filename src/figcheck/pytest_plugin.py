"""Pytest plugin providing a ``figcheck_assert`` fixture for RAG tests."""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from figcheck import Report, check


@pytest.fixture
def figcheck_assert():
    """Return a callable that asserts all figures in ``answer`` are in cited ``sources``."""

    def _assert(answer: str, sources: Mapping[str | int, str], **kwargs) -> Report:
        report = check(answer, sources, **kwargs)
        if not report.ok:
            details = "\n".join(f" - {f.describe()}" for f in report.findings)
            raise AssertionError(f"figcheck found {len(report.findings)} ungrounded figure(s):\n{details}")
        return report

    return _assert
