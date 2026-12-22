from figcheck import MISSING_SOURCE, UNCITED, UNSUPPORTED, WRONG_SOURCE, check

SOURCES = {
    "1": (
        "In the phase 3 trial, 412 patients were randomised. The objective response rate was 38.5% with the study drug."
    ),
    "2": "Median progression-free survival was 9.2 months (HR 0.72; 95% CI 0.61-0.89; p<0.001).",
    "3": "Grade 3 or higher adverse events occurred in 21% of patients.",
}


def kinds(report):
    return [f.kind for f in report.findings]


def test_supported_answer_passes():
    answer = (
        "The trial randomised 412 patients and the response rate was 38.5% [1]. "
        "Median PFS was 9.2 months (HR 0.72, 95% CI 0.61 to 0.89) [2]."
    )
    report = check(answer, SOURCES)
    assert report.ok, report.findings
    assert report.figures == 7


def test_invented_figure_is_reported():
    report = check("The response rate was 42% [1].", SOURCES)
    assert kinds(report) == [UNSUPPORTED]
    assert report.findings[0].figure == "42%"
    assert "42% is not in [1]" in report.findings[0].describe()


def test_figure_from_the_wrong_source():
    report = check("Median PFS was 9.2 months [1].", SOURCES)
    assert kinds(report) == [WRONG_SOURCE]
    assert report.findings[0].found_in == ["2"]


def test_rounded_figure_is_accepted_unless_exact():
    answer = "About 39% responded [1]."
    assert check(answer, SOURCES).ok
    assert kinds(check(answer, SOURCES, allow_rounding=False)) == [UNSUPPORTED]


def test_percent_claim_needs_a_percent_in_the_source():
    sources = {"1": "Of 21 centres, most enrolled quickly."}
    assert kinds(check("21% of centres enrolled quickly [1].", sources)) == [UNSUPPORTED]


def test_uncited_sentence_with_figures():
    report = check("Toxicity was seen in 21% of patients.", SOURCES)
    assert kinds(report) == [UNCITED]
    assert check("Toxicity was seen in 21% of patients.", SOURCES, require_citations=False).ok


def test_sentence_without_figures_needs_no_citation():
    assert check("The drug was generally well tolerated.", SOURCES).ok


def test_citation_to_unknown_source():
    report = check("This is well established [7].", SOURCES)
    assert kinds(report) == [MISSING_SOURCE]


def test_integer_source_ids():
    assert check("21% had grade 3 events [3].", {3: SOURCES["3"]}).ok


def test_years_can_be_skipped():
    answer = "In 2024, 412 patients were randomised [1]."
    assert kinds(check(answer, SOURCES)) == [UNSUPPORTED]
    assert check(answer, SOURCES, skip_years=True).ok


def test_report_as_dict():
    d = check("The response rate was 42% [1].", SOURCES).to_dict()
    assert d["ok"] is False
    assert d["findings"][0]["kind"] == UNSUPPORTED


def test_decimal_comma_applies_to_both_claims_and_sources():
    report = check("Growth was 9,4% and margin was 0.72 [1].", {1: "Growth 9.4%, margin 0,72."}, decimal_comma=True)
    assert report.ok
    assert report.figures == 2
