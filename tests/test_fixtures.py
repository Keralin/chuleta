from chuleta.sources.form import upcoming
from chuleta.strategy.fixtures import difficulty, level


def match(local, visitor, state=1):
    return {"localId": local, "visitorId": visitor, "matchState": state}


def test_upcoming_maps_each_team_to_its_rival_and_venue():
    cals = {15: [match(4, 6)], 16: [match(12, 4)], 17: [match(4, 16)]}
    up = upcoming(cals, 15, 3)
    assert up[15]["4"] == {"opp": "6", "home": True}
    assert up[16]["4"] == {"opp": "12", "home": False}
    assert up[16]["12"] == {"opp": "4", "home": True}
    assert list(up) == [15, 16, 17]


def test_upcoming_skips_weeks_the_api_did_not_return():
    assert list(upcoming({15: [match(4, 6)]}, 15, 3)) == [15]


def test_levels_cover_the_whole_scale():
    assert level(1.3) == "muy fácil"
    assert level(1.0) == "normal"
    assert level(0.7) == "muy difícil"
    assert [level(f) for f in (1.12, 1.05, 1.0, 0.95, 0.85)] == \
        ["muy fácil", "fácil", "normal", "difícil", "muy difícil"]


def form_with(up):
    # a strong side (+2 goals a game), a weak one (-1) and two average ones
    stats = {"1": {"pj": 10, "gf": 30, "gc": 10}, "2": {"pj": 10, "gf": 5, "gc": 15},
             "3": {"pj": 10, "gf": 10, "gc": 10}, "4": {"pj": 10, "gf": 10, "gc": 10}}
    return {"form": stats, "upcoming": up}


def test_strong_side_at_home_to_a_weak_one_is_the_easiest_fixture():
    up = upcoming({15: [match(1, 2), match(3, 4)]}, 15, 1)
    rows = difficulty(form_with(up))
    assert [r["equipo"] for r in rows][0] == "1"
    assert [r["equipo"] for r in rows][-1] == "2"
    easy = rows[0]["partidos"][0]
    assert easy == {"jornada": 15, "rival": "2", "casa": True, "factor": easy["factor"], "nivel": easy["nivel"]}
    assert easy["factor"] > 1 > rows[-1]["partidos"][0]["factor"]


def test_home_beats_away_between_equal_sides():
    up = upcoming({15: [match(3, 4)]}, 15, 1)
    rows = {r["equipo"]: r for r in difficulty(form_with(up))}
    assert rows["3"]["media"] > rows["4"]["media"]


def test_the_average_runs_over_the_weeks_a_team_plays():
    up = upcoming({15: [match(1, 2)], 16: [match(3, 4)]}, 15, 2)
    rows = {r["equipo"]: r for r in difficulty(form_with(up))}
    assert len(rows["1"]["partidos"]) == 1  # no match in 16
    assert rows["1"]["media"] == rows["1"]["partidos"][0]["factor"]
