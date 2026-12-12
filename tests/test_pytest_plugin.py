import pytest


def test_figcheck_assert_fixture(figcheck_assert):
    rep = figcheck_assert("Rate was 38.5% [1].", {"1": "Rate was 38.5%."})
    assert rep.ok
    with pytest.raises(AssertionError, match="41.0% is not in"):
        figcheck_assert("Rate was 41.0% [1].", {"1": "Rate was 38.5%."})
