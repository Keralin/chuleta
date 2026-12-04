import pytest

from chuleta.strategy import values


def test_a_single_roll_is_worth_the_full_value_on_average():
    """The machine takes no commission: 90%-110% averages out at 100%."""
    assert (values.EXIT_ROLL_MIN + values.EXIT_ROLL_MAX) / 2 == pytest.approx(1.0)


def test_waiting_for_a_good_roll_beats_selling_against_a_deadline():
    assert values.exit_rate(patient=True) > 1.0 > values.exit_rate(patient=False)
    assert values.exit_rate(patient=True) == pytest.approx(1.075)


def test_roll_odds_compound_over_the_days_we_can_wait():
    assert values.roll_odds(0) == 0
    assert values.roll_odds(1) == pytest.approx(0.25)
    assert values.roll_odds(8) == pytest.approx(1 - 0.75 ** 8)
    assert values.roll_odds(8) > values.roll_odds(3)


def test_roll_odds_clamp_outside_the_band():
    assert values.roll_odds(5, threshold=values.EXIT_ROLL_MAX) == 0
    assert values.roll_odds(1, threshold=values.EXIT_ROLL_MIN) == 1


def test_a_deadline_turns_a_thin_flip_negative():
    entry, value, rate = 1_000_000, 1_000_000, 10_000
    patient, _ = values.margin(entry, value, rate, 7, patient=True)
    forced, _ = values.margin(entry, value, rate, 7, patient=False)
    assert patient > 0 > forced


def test_margin_is_reported_against_what_we_paid_not_the_value():
    _, pct = values.margin(500_000, 1_000_000, 0, 7)
    assert pct == pytest.approx((1_000_000 * values.EXIT_PATIENT - 500_000) / 500_000 * 100, abs=0.1)


def test_margin_survives_a_free_entry():
    assert values.margin(0, 1_000_000, 0, 7) == (round(1_000_000 * values.EXIT_PATIENT), 0.0)


def test_projection_is_damped_so_a_week_is_not_extrapolated_straight():
    assert values.project(100, 10, 7) == pytest.approx(100 + 10 * 7 * values.DAMPING)
    assert values.project(100, 10, 7) < 100 + 10 * 7


class History:
    def __init__(self, values_by_day):
        self.days = values_by_day

    def value_history(self, player_id):
        return [{"date": f"2026-11-{d:02d}", "marketValue": v} for d, v in self.days]


def test_the_recent_rate_wins_when_a_rise_slows_down():
    c = History([(d, 40_000_000 + 1_000_000 * i) for i, d in enumerate(range(20, 27))]
                + [(27, 46_300_000), (28, 46_600_000), (29, 46_900_000)])
    _, week = values.curve(c, 1)
    _, recent = values.curve(c, 1, recent=3)
    assert week > 500_000
    assert recent == pytest.approx(300_000)


def test_a_player_who_turned_reads_falling_even_if_the_week_is_up():
    c = History([(d, 40_000_000 + 1_000_000 * i) for i, d in enumerate(range(20, 27))]
                + [(27, 45_800_000), (28, 45_600_000), (29, 45_400_000)])
    _, rate = values.curve(c, 1, recent=3)
    assert rate < 0


def test_the_recent_rate_never_raises_the_weekly_one():
    c = History([(d, 40_000_000 + 100_000 * i) for i, d in enumerate(range(20, 30))])
    c.days[-1] = (29, c.days[-2][1] + 2_000_000)  # one big day at the end
    assert values.curve(c, 1, recent=3)[1] == values.curve(c, 1)[1]


def test_too_few_recent_points_fall_back_to_the_weekly_rate():
    c = History([(20, 40_000_000), (24, 42_000_000), (28, 44_000_000), (29, 43_000_000)])
    assert values.curve(c, 1, recent=3) == values.curve(c, 1)


def test_intraday_drift_adds_no_flat_day_to_the_curve():
    c = History([(d, 40_000_000 + 1_000_000 * i) for i, d in enumerate(range(20, 30))])
    assert values.curve(c, 1, live=49_000_015, today="2026-11-29") == values.curve(c, 1)
    assert values.curve(c, 1, live=50_000_000, today="2026-11-30")[0] == 50_000_000
