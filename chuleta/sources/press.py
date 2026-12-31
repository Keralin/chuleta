"""futbolfantasy probable lineups: per club, each player's starting odds and
injury / suspension flags, read from the shirt tags on the club page."""

import json
import os
import re
import sys

from .. import config, http
from ..matching import match_name, normalize
from .news import injury_news

CACHE_TTL = 30 * 60


def _saved_slugs(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def club_slugs():
    """Club slugs from the lineups index. The index page can go down on its own
    (a 500 all afternoon while every club page answered), so the last good list
    is kept and reused: the clubs only change between seasons."""
    path = os.path.join(config.CACHE, "press_club_slugs.json")
    try:
        slugs = sorted(set(re.findall(r"/laliga/equipos/([a-z0-9-]+)", http.get_text(config.FF_LINEUPS))))
    except Exception as e:
        slugs = _saved_slugs(path)
        print(f"[aviso] índice de alineaciones caído ({e}): "
              f"{'uso la última lista de clubes' if slugs else 'sin datos de prensa'}", file=sys.stderr)
        return slugs
    if not slugs:  # a page that loads but lists nothing is broken too
        return _saved_slugs(path)
    os.makedirs(config.CACHE, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(slugs, f)
    return slugs


def _attr(tag, name):
    m = re.search(rf'{name}="([^"]*)"', tag)
    return m.group(1) if m else None


def club_lineup(slug):
    html = http.get_text(config.FF_TEAM.format(slug=slug))
    players = {}
    for tag in re.findall(r'<a class="camiseta[^>]*>', html):
        m = re.search(r"/jugadores/([a-z0-9-]+)", _attr(tag, "href") or "")
        if not m:
            continue
        pslug = m.group(1)
        prob = (_attr(tag, "data-probabilidad") or "").rstrip("%")
        injured = _attr(tag, "data-lesion") not in (None, "-1", "0")
        unavailable = _attr(tag, "data-sancionado") == "1" or _attr(tag, "data-nodisponible") == "1"
        entry = {"slug": pslug, "nombre": pslug.replace("-", " "), "equipo": slug,
                 "prob": int(prob) if prob.isdigit() else None,
                 "lesionado": injured, "disponible": not unavailable}
        old = players.get(pslug)
        if old is None or (entry["prob"] or 0) > (old["prob"] or 0):
            players[pslug] = entry
    return list(players.values())


def _index(slugs):
    idx = {}
    for slug in slugs:
        try:
            for p in club_lineup(slug):
                idx[normalize(p["nombre"])] = p
        except Exception as e:
            print(f"[aviso] prensa {slug}: {e}", file=sys.stderr)
    return idx


def probable_lineups(slugs=None):
    """normalized name -> press entry, all clubs, cached 30 min."""
    if slugs is not None:
        return _index(slugs)
    return http.cached("press_index", CACHE_TTL, lambda: _index(club_slugs()))


_PLAYER_ODDS = re.compile(r"Titular J\d+</strong>.{0,600}?porcentaje-perfil.{0,300}?>\s*(\d{1,3})%\s*<", re.S)


def odds_from_player_page(html):
    """Starting odds from a player's own page ("Titular J10 80%"), or None."""
    m = _PLAYER_ODDS.search(html or "")
    return int(m.group(1)) if m else None


def player_odds(pslug):
    """Starting odds from the player's page, cached 30 min; None on any failure.

    The club page leaves some players without a percentage while their own page
    carries one: Barrios at 80% and Jonathan David at 50% the same afternoon
    both showed blank on the Atlético page."""
    try:
        return http.cached(f"press_player_{pslug}", CACHE_TTL,
                           lambda: odds_from_player_page(http.get_text(config.FF_PLAYER.format(slug=pslug))))
    except Exception as e:
        print(f"[aviso] prensa {pslug}: {e}", file=sys.stderr)
        return None


def condition(entry, api_status=None, injury=None):
    """('out' | 'doubt' | 'fit', reason) from the press entry and the API status.

    The press keeps its injury tag on a player long after he is fit, and its
    starting odds do not separate the two cases: Luismi Cruz carried the tag at
    80% while his club had him training apart and ruled him out, and Bellerín
    carried it at 70% on a day the press expected him to start. Both clubs even
    announced it in nearly the same words. So the tag is a doubt to resolve by
    reading the club news, never a status on its own. `injury` is that reading,
    from `injury_for()`: a headline that rules him out makes the tag an absence,
    one that clears him drops it, and without either it stays a doubt.
    """
    prob = (entry or {}).get("prob")
    odds = f"{prob}% de ser titular" if prob is not None else "sin probabilidad"
    if api_status and api_status != "ok":
        return "out", f"estado {api_status}"
    if entry and not entry.get("disponible", True):
        return "out", "sancionado o no disponible según la prensa"
    if entry and entry.get("lesionado"):
        verdict, item = injury or (None, None)
        if verdict == "out":
            return "out", f"lesionado (noticia {item.get('fecha')}): {item.get('titular')}"
        if verdict != "fit":
            return "doubt", f"la prensa lo marca lesionado ({odds}), sin confirmar"
    return "fit", ""


def injury_for(entry, nickname, full_name, lookup=None):
    """The club news verdict on a press injury tag, or None when there is no tag
    to resolve or the news cannot be read. Only tagged players are looked up, so
    a report costs one cached team page per club with a tagged player."""
    if not (entry and entry.get("lesionado") and entry.get("equipo")):
        return None
    try:
        return (lookup or injury_news)(nickname, full_name, entry["equipo"])
    except Exception as e:
        print(f"[aviso] noticias {entry['equipo']}: {e}", file=sys.stderr)
        return None


def entry_for(press, nickname, full_name, club):
    """Press entry of a player of `club` (the API club name), or None.

    Names alone collide across clubs: Real Madrid's Gonzalo took the odds of
    Elche's Gonzalo Villar, and Barcelona's Ferran those of Celta's Jutglà. So
    the search stays inside the player's own club, and only a club the press
    does not know falls back to the whole index."""
    slug = club_slug(club, {e["equipo"] for e in press.values() if e.get("equipo")}) if club else None
    if slug:
        press = {k: v for k, v in press.items() if v.get("equipo") == slug}
    return match_name(nickname, full_name, press)


def club_slug(club_name, slugs):
    """'Deportivo Alavés' -> 'alaves': the slug whose words all appear in the
    name, preferring the one covering the distinctive last word."""
    words = normalize(club_name).split()
    hits = [s for s in slugs if set(s.split("-")) <= set(words)]
    if not hits:
        return None
    return max(hits, key=lambda s: (words[-1] in s.split("-"), len(s)))
