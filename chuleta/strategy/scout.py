"""Market screening: the four-leg buy filter with hard vetoes.

Legs: (1) value trend on the API's real history, (2) minutes and games this
season, (3) press starting odds, (4) historic points. Vetoes: any status but
ok; an injury or suspension flag from the press, which overrides the API
status because that one keeps saying ok while the club has the player
training apart; falling >= 0.5%/day; falling with zero games (a transfer in
progress); low odds with low average; listed by the press without odds while
fit (a player forced out of the XI); a transfer, injury or conflict headline.
"""

from ..api import club_of
from ..matching import POS
from ..sources.clubs import club_names
from ..sources.last_season import last_season_points
from ..sources.news import bad_news_for
from ..sources.press import club_slug, club_slugs, condition, entry_for, injury_for, probable_lineups
from . import values
from .lineup import fill_blank_odds

FALLING_PCT_VETO = -0.5


def _season_usage(client, player_id):
    detail = client.player(player_id)
    stats = detail.get("playerStats") or []
    minutes = sum(((s.get("stats") or {}).get("mins_played") or [0])[0] or 0 for s in stats)
    return len(stats), minutes, detail.get("averagePoints"), detail.get("lastSeasonPoints"), detail


def vetoes(status, rate, rate_pct, games, avg, info, news, injury=None):
    """Hard reasons not to buy. `info` is the press entry for the player, or
    None when the press does not list him; `injury` the club news verdict on
    his press injury tag."""
    prob = info.get("prob") if info else None
    fitness, reason = condition(info, status, injury)
    out = []
    # buying is where the asymmetry bites: skipping a fit player costs an
    # opportunity, paying full price for one who will not play costs money and
    # then bleeds value, so an unresolved doubt is enough to pass
    if fitness != "fit":
        out.append(reason)
    if rate_pct <= FALLING_PCT_VETO:
        out.append("cayendo fuerte")
    if rate < 0 and games == 0:
        out.append("cae sin haber jugado (¿traspaso?)")
    if prob is not None and prob < 40 and (avg or 0) < 3:
        out.append(f"titularidad {prob}%")
    if info and prob is None and fitness == "fit":
        out.append("descartado por la prensa sin lesión (¿conflicto/salida?)")
    for n in news[:2]:
        out.append(f"noticia {n['fecha']}: {n['titular'][:70]}")
    return out


def _entry_price(el, value):
    pt = el.get("playerTeam") or {}
    if el.get("discr") == "marketPlayerLeague" or not pt:
        return max(el.get("salePrice") or 0, value), "SISTEMA"
    return pt.get("buyoutClause") or max(el.get("salePrice") or 0, value), "CLAUSULA"


def competition(el):
    """How many rivals are already on a listing.

    The market mixes two shapes and each names the count differently: a
    listing put up by the system carries `numberOfBids`, one put up by a
    manager carries `numberOfOffers`. Reading only the first reports no
    competition at all on every player a rival is selling.
    """
    for key in ("numberOfBids", "numberOfOffers"):
        if el.get(key) is not None:
            return int(el[key])
    return 0


def study(client, league_id, horizon=7, patient=True, my_user_id=None):
    slugs = club_slugs()
    clubs = club_names(client)
    market = client.market(league_id)
    # the club page leaves odds blank that the player page has; read blank,
    # a fit starter looks dropped from the XI and gets vetoed
    press = fill_blank_odds(probable_lineups(), {"players": market}, clubs=clubs)
    rows = []
    for el in market:
        pm = el.get("playerMaster") or {}
        if not pm.get("id"):
            continue
        seller = ((el.get("playerTeam") or {}).get("manager") or {}).get("id")
        if my_user_id is not None and str(seller) == str(my_user_id):
            continue  # our own listing is not something to buy
        # the slower of the week and the last three days, so a rise that is
        # fading does not read as a buy nor hide the falling-value veto
        c = values.curve(client, pm["id"], live=int(pm.get("marketValue") or 0) or None, recent=3)
        value, rate = c if c else (int(pm.get("marketValue") or 0), 0.0)
        games, minutes, avg, last_detail, detail = _season_usage(client, pm["id"])
        club = club_of(detail if detail.get("team") else pm, clubs)[0]
        info = entry_for(press, pm.get("nickname", ""), pm.get("name", ""), club)
        prob = info.get("prob") if info else None
        slug = (info or {}).get("equipo") or club_slug(club, slugs)
        news = []
        if slug:
            try:
                news = bad_news_for(pm.get("nickname", ""), pm.get("name", ""), slug)
            except Exception:
                news = []
        status = pm.get("playerStatus")
        rate_pct = rate / value * 100 if value else 0.0
        entry, via = _entry_price(el, value)
        _, margin_pct = values.margin(entry, value, rate, horizon, patient) if entry else (0, None)

        injury = injury_for(info, pm.get("nickname", ""), pm.get("name", ""))
        vets = vetoes(status, rate, rate_pct, games, avg, info, news, injury)

        hist = pm.get("lastSeasonPoints")
        if hist is None:
            hist = last_detail if last_detail is not None else last_season_points(pm.get("nickname", ""), pm.get("name", ""))
        pt = el.get("playerTeam") or {}
        rows.append({
            "nombre": pm.get("nickname") or pm.get("name"), "pos": POS.get(int(pm.get("positionId") or 0), "?"),
            "equipo": club, "vendedor": (pt.get("manager") or {}).get("managerName", "SISTEMA") if pt else "SISTEMA",
            "via": via, "entrada": entry, "valor": value, "tend_dia": round(rate), "margen_pct": margin_pct,
            "ptos_25_26": hist, "pj": games, "minutos": minutes, "media": float(avg or 0), "prob": prob,
            "estado": status, "vetos": vets, "market_id": el.get("id"), "pujas": competition(el),
        })
    rows.sort(key=lambda r: (bool(r["vetos"]), -(r["margen_pct"] if r["margen_pct"] is not None else -99)))
    return rows
