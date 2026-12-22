from decimal import Decimal

from figcheck.numbers import find_numbers, same_value


def values(text, **kw):
    return [n.value for n in find_numbers(text, **kw)]


def test_plain_and_decimal():
    assert values("HR 0.72 in 412 patients") == [Decimal("0.72"), Decimal("412")]


def test_thousands_separator():
    assert values("1,234 patients") == [Decimal("1234")]
    assert values("12\u2009345 events") == [Decimal("12345")]


def test_list_of_numbers_is_not_a_thousands_group():
    assert values("in 2019, 300 patients") == [Decimal("2019"), Decimal("300")]


def test_range_is_two_positive_numbers():
    assert values("95% CI 0.61-0.89") == [Decimal("95"), Decimal("0.61"), Decimal("0.89")]
    assert values("95% CI 0.61\u20130.89") == [Decimal("95"), Decimal("0.61"), Decimal("0.89")]


def test_negative_numbers_keep_their_sign():
    assert values("a change of -1.5 points") == [Decimal("-1.5")]
    assert values("a change of \u22121.5 points") == [Decimal("-1.5")]


def test_percent_and_p_values():
    nums = find_numbers("ORR 38.5 % (p<0.001)")
    assert [n.value for n in nums] == [Decimal("38.5"), Decimal("0.001")]
    assert nums[0].percent and not nums[1].percent


def test_scientific_notation():
    assert values("p = 1.2e-5") == [Decimal("1.2e-5")]


def test_numbers_inside_words_are_ignored():
    assert values("IL-13, PD-1, COVID-19, COVID19 and v2") == []


def test_skip_years():
    assert values("Approved in 2021 for 300 patients", skip_years=True) == [Decimal("300")]


def test_rounding_goes_one_way():
    claim, source = find_numbers("12%")[0], find_numbers("12.3%")[0]
    assert same_value(claim, source)
    assert not same_value(source, claim)
    assert not same_value(claim, source, allow_rounding=False)


def test_rounding_has_limits():
    claim, source = find_numbers("12%")[0], find_numbers("12.6%")[0]
    assert not same_value(claim, source)


def test_decimal_comma_is_optional_and_keeps_source_spans():
    text = "Change 0,72 and 9,4% over 1,200 orders"
    assert values("0,72") == [Decimal("0"), Decimal("72")]
    nums = find_numbers(text, decimal_comma=True)
    assert [n.value for n in nums] == [Decimal("0.72"), Decimal("9.4"), Decimal("1200")]
    assert [n.decimals for n in nums] == [2, 1, 0]
    assert nums[1].percent
    assert [text[n.start : n.end] for n in nums] == [n.text for n in nums] == ["0,72", "9,4%", "1,200"]


def test_decimal_comma_with_exponents_and_grouped_numbers():
    assert values("-1,2345e2 and 1,200.50", decimal_comma=True) == [Decimal("-123.45"), Decimal("1200.50")]
