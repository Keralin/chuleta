from chuleta.cli import _madrid


def test_api_times_print_on_the_madrid_clock_in_winter_and_summer():
    assert _madrid("2026-12-05T12:35:57+01:00") == "05/12 12:35"
    assert _madrid("2026-12-05T11:35:57+00:00") == "05/12 12:35"
    assert _madrid("2026-06-05T10:35:00+00:00") == "05/06 12:35"


def test_a_missing_time_prints_a_question_mark():
    assert _madrid(None) == "?"


def test_calendar_kickoffs_print_on_the_madrid_clock():
    # calendario hands over datetimes; the VPS runs on UTC and printed 21:00 as 20:00
    from datetime import datetime
    assert _madrid(datetime.fromisoformat("2026-12-04T20:00:00+00:00")) == "04/12 21:00"
