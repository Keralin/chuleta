"""Typed club news from futbolfantasy team pages.

Each team page carries a news block where every item has a type icon
(traspaso, nodisponible, lesion...), a date and a headline naming the player.
That is the signal the market filter lacked when a manager tried to sell us a
player who was refusing to train to force a transfer: press had already
dropped him to no probability, and three headlines said why.
"""

import re
from datetime import datetime, timedelta

from .. import config, http
from ..matching import normalize

CACHE_TTL = 1800
RECENT_DAYS = 7
BAD_TYPES = {"traspaso", "nodisponible", "lesion", "sancion"}
BAD_WORDS = ("salida", "se niega", "niega a entrenar", "sancion", "lesion", "traspaso",
             "rescindir", "descartado", "baja", "fuera del equipo", "conflicto", "forzar")

# Words that settle a press injury tag one way or the other. "Out" is read
# first so that "no estará disponible" does not count as available.
OUT_WORDS = ("no volvera", "no estara", "no jugara", "no llega", "no viaja", "se pierde",
             "parte medico", "rotura", "baja para", "baja ante", "estara de baja",
             "descartado", "pasara por el quirofano", "operado")
FIT_WORDS = ("disponible", "recibe el alta", "alta medica", "descarta que", "recuperado",
             "vuelve a entrenar", "entrena con el grupo", "apunta a jugar")
# "jugó con una rotura" reports a past game, not whether he plays the next one
PLAYED_WORDS = ("jugo",)

# Three item layouts live on the same page: <h2> or <h3> headlines, and a
# lazy-loaded one with extra attributes on the <a> and the headline in a div.
_ITEM = re.compile(r'<a href="(https://www\.futbolfantasy\.com/laliga/noticias/[^"]+)" class="noticia"[^>]*>(.*?)</a>', re.S)
_TITLE = re.compile(r'<(h[1-6]|div)\b[^>]*class="titular[^"]*"[^>]*>(.*?)</\1>', re.S)


def _parse(html, slug):
    out = []
    year = datetime.now().year
    for href, body in _ITEM.findall(html):
        tipo = re.search(r'tiponoticia/icono_big_([a-z_]+)\.png', body)
        day = re.search(r'<span class="day">(\d\d)/(\d\d)</span>', body)
        hora = re.search(r'<span class="time">(\d\d:\d\d)</span>', body)
        tit = _TITLE.search(body)
        if not tit:
            continue
        titular = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", tit.group(2))).strip()
        fecha = None
        if day:
            try:
                fecha = datetime(year, int(day.group(2)), int(day.group(1)))
                if fecha > datetime.now() + timedelta(days=1):  # December items seen in January
                    fecha = fecha.replace(year=year - 1)
            except ValueError:
                fecha = None
        out.append({"equipo": slug, "tipo": tipo.group(1) if tipo else "general",
                    "fecha": fecha.date().isoformat() if fecha else None,
                    "hora": hora.group(1) if hora else None,
                    "titular": titular, "url": href})
    return out


def team_news(slug):
    return http.cached(f"news_{slug}", CACHE_TTL,
                        lambda: _parse(http.get_text(config.FF_TEAM.format(slug=slug)), slug))


def _words(text):
    return re.findall(r"\w+", normalize(text))


def _about(nickname, full_name, slug, days):
    """Recent headlines of the club that name this player by a whole word.
    Words, not spaces: "Christensen, descartado" hides the name behind a comma."""
    tokens = [t for t in _words(f"{nickname} {full_name}") if len(t) >= 4]
    cutoff = (datetime.now() - timedelta(days=days)).date().isoformat()
    for n in team_news(slug):
        if n["fecha"] and n["fecha"] < cutoff:
            continue
        if any(t in _words(n["titular"]) for t in tokens):
            yield n


def bad_news_for(nickname, full_name, slug, days=RECENT_DAYS):
    """Recent headlines about this player that smell like transfer/conflict/injury."""
    return [n for n in _about(nickname, full_name, slug, days)
            if n["tipo"] in BAD_TYPES or any(w in normalize(n["titular"]) for w in BAD_WORDS)]


def injury_news(nickname, full_name, slug, days=RECENT_DAYS):
    """('out' | 'fit', headline) from the newest headline that settles whether
    the player is injured, or (None, None) when none does.

    Newest by date and time: the same afternoon can carry "apunta a estar
    disponible" in the morning and the medical report ruling him out after
    lunch, and the page does not list them in order."""
    for n in sorted(_about(nickname, full_name, slug, days),
                    key=lambda n: (n["fecha"] or "", n.get("hora") or ""), reverse=True):
        low = normalize(n["titular"])
        if any(w in _words(low) for w in PLAYED_WORDS):
            continue
        if any(w in low for w in OUT_WORDS):
            return "out", n
        if any(w in low for w in FIT_WORDS):
            return "fit", n
    return None, None
