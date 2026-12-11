from figcheck import guard


def test_guard_retries_with_feedback_and_passes():
    calls = []

    def fake_llm(feedback):
        calls.append(feedback)
        if feedback is None:
            return "Median PFS was 9.4 months [1]."
        return "Median PFS was 9.2 months [1]."

    answer, report = guard(fake_llm, {"1": "Median PFS was 9.2 months."}, retries=1)
    assert report.ok
    assert answer == "Median PFS was 9.2 months [1]."
    assert len(calls) == 2
    assert "9.4 is not in [1]" in calls[1]


def test_report_to_junit_xml():
    from figcheck import check

    bad = check("Rate was 40% [1].", {"1": "Rate was 38%."}).to_junit_xml()
    assert 'failures="1"' in bad
    assert "<failure" in bad

    good = check("Rate was 38% [1].", {"1": "Rate was 38%."}).to_junit_xml()
    assert 'failures="0"' in good
