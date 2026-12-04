"""Fixture difficulty for the next gameweeks, per club.

Each match is rated with the same factor the lineup uses for expected points
(`lineup.fixture_factor`: rival and own goal difference per game plus home
advantage), so the calendar and the XI never tell two different stories. The
factor is a multiplier on expected points: above 1 the fixture helps, below 1
it hurts.
"""

from .lineup import fixture_factor

# Cut on the factor, symmetric around 1 so "normal" is within 3% either way.
# Gameweeks 15 to 17 of 26/27 ran from 0.83 to 1.21 and these cuts split their
# 60 matches 8 / 13 / 18 / 14 / 7 from easiest to hardest.
LEVELS = ((1.08, "muy fácil"), (1.03, "fácil"), (0.97, "normal"), (0.92, "difícil"))


def level(factor):
    return next((name for cut, name in LEVELS if factor >= cut), "muy difícil")


def difficulty(form):
    """One row per club with its rated matches and their mean factor, easiest
    run first. `form` is `sources.form.team_form()`."""
    rows = {}
    for week, pairs in (form.get("upcoming") or {}).items():
        view = {"form": form.get("form") or {}, "next": pairs}
        for team in pairs:
            f = fixture_factor({"team": {"id": team}}, view)
            rows.setdefault(team, []).append({"jornada": week, "rival": pairs[team]["opp"],
                                              "casa": pairs[team]["home"], "factor": round(f, 3),
                                              "nivel": level(f)})
    out = [{"equipo": t, "partidos": ms, "media": round(sum(m["factor"] for m in ms) / len(ms), 3)}
           for t, ms in rows.items()]
    return sorted(out, key=lambda r: -r["media"])
