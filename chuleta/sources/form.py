"""Team form from the official calendar: goals for/against per played match,
plus each team's rivals for the next few gameweeks. Cached 6h; no auth needed."""

import json

from .. import config, http

BASE = f"{config.API}/v1/competition/{config.COMPETITION}"
PLAYED = 7
AHEAD = 3  # gameweeks of fixtures kept for `chuleta dificultad`


def upcoming(cals, first, n):
    """{week: {team_id: {"opp", "home"}}} for `n` weeks from `first`, skipping
    weeks the API did not return."""
    out = {}
    for w in range(first, first + n):
        if w not in cals:
            continue
        out[w] = {}
        for m in cals[w]:
            loc, vis = str(m.get("localId")), str(m.get("visitorId"))
            out[w][loc] = {"opp": vis, "home": True}
            out[w][vis] = {"opp": loc, "home": False}
    return out


def _fetch():
    week = json.loads(http.get_text(f"{BASE}/week/current?x-lang=es")).get("weekNumber") or 1
    form, cals = {}, {}
    for w in range(1, week + 1 + AHEAD):
        try:
            cals[w] = json.loads(http.get_text(f"{BASE}/calendar?weekNumber={w}&x-lang=es"))
        except Exception:
            continue
        for m in cals[w]:
            if m.get("matchState") == PLAYED and m.get("localScore") is not None:
                for t, gf, gc in ((str(m["localId"]), m["localScore"], m["visitorScore"]),
                                  (str(m["visitorId"]), m["visitorScore"], m["localScore"])):
                    f = form.setdefault(t, {"pj": 0, "gf": 0, "gc": 0})
                    f["pj"] += 1; f["gf"] += gf; f["gc"] += gc
    # The lineup we optimize is for the next OPEN gameweek: once the current
    # week has kicked off (XI frozen) the relevant fixture is next week's.
    cur = cals.get(week, [])
    target = week + 1 if any(m.get("matchState") == PLAYED for m in cur) else week
    ahead = upcoming(cals, target, AHEAD)
    return {"form": form, "next": ahead.get(target, {}), "week": target, "upcoming": ahead}


def team_form():
    # the key carries the shape: a cache written before "upcoming" existed
    # would otherwise be served for six hours after a deploy
    return http.cached("team_form_v2", 6 * 3600, _fetch)


def goal_diff_per_game(form, team_id):
    f = (form or {}).get(str(team_id))
    if not f or not f["pj"]:
        return 0.0
    return (f["gf"] - f["gc"]) / f["pj"]
