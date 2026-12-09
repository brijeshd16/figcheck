from figcheck.citations import expand_marker, split_sentences


def test_expand_marker():
    assert expand_marker("1") == ["1"]
    assert expand_marker("1, 3") == ["1", "3"]
    assert expand_marker("2-4") == ["2", "3", "4"]
    assert expand_marker("1,3-4") == ["1", "3", "4"]


def test_marker_before_full_stop():
    s = split_sentences("Response was 38% [1]. Median PFS was 9.2 months [2, 3].")
    assert [x.cited for x in s] == [["1"], ["2", "3"]]
    assert s[0].text == "Response was 38% ."


def test_marker_after_full_stop_belongs_to_previous_sentence():
    s = split_sentences("Response was 38%.[1] Median PFS was 9.2 months.[2]")
    assert [x.cited for x in s] == [["1"], ["2"]]


def test_decimals_and_abbreviations_do_not_split():
    s = split_sentences("Smith et al. reported a HR of 0.72 vs. 0.81 in Fig. 2 [1]. Next one [2].")
    assert len(s) == 2
    assert s[0].cited == ["1"]


def test_initials_do_not_split():
    s = split_sentences("As J. Smith showed, 40% responded [4].")
    assert len(s) == 1


def test_en_dash_ranges_in_markers():
    s = split_sentences("Three trials agree [1\u20133].")
    assert s[0].cited == ["1", "2", "3"]


def test_blank_line_ends_a_sentence():
    s = split_sentences("Heading with 3 items\n\nBody text [1].")
    assert len(s) == 2
    assert s[0].cited == []
