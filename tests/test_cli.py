from chuleta.cli import _madrid


def test_api_times_print_on_the_madrid_clock_in_winter_and_summer():
    assert _madrid("2026-12-05T12:35:57+01:00") == "05/12 12:35"
    assert _madrid("2026-12-05T11:35:57+00:00") == "05/12 12:35"
    assert _madrid("2026-06-05T10:35:00+00:00") == "05/06 12:35"


def test_a_missing_time_prints_a_question_mark():
    assert _madrid(None) == "?"
