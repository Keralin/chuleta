"""News radar: typed headlines are parsed and matched to players by whole words."""

import unittest
from datetime import datetime

from chuleta.sources import news

HTML = '''
<a href="https://www.futbolfantasy.com/laliga/noticias/149745-x" class="noticia">
  <img src="https://static.futbolfantasy.com/uploads/images/tiponoticia/icono_big_traspaso.png">
  <div class="date"><span class="day">%s</span> <span class="time">22:50</span></div>
  <h2 class="titular">Presa cede y se abre a negociar la salida de Pathé Ciss</h2>
</a>
<a href="https://www.futbolfantasy.com/laliga/noticias/149000-y" class="noticia">
  <div class="date"><span class="day">%s</span> <span class="time">10:00</span></div>
  <h2 class="titular">Lejeune renueva hasta 2028</h2>
</a>
''' % (datetime.now().strftime("%d/%m"), datetime.now().strftime("%d/%m"))


class NewsRadar(unittest.TestCase):
    def test_parse_types_and_titles(self):
        items = news._parse(HTML, "rayo-vallecano")
        self.assertEqual(items[0]["tipo"], "traspaso")
        self.assertIn("Pathé Ciss", items[0]["titular"])
        self.assertEqual(items[1]["tipo"], "general")

    def test_parse_h3_headlines(self):
        page = HTML.replace("<h2", "<h3").replace("</h2>", "</h3>")
        self.assertEqual([n["titular"] for n in news._parse(page, "x")],
                         [n["titular"] for n in news._parse(HTML, "x")])

    def test_parse_lazy_item_with_div_headline(self):
        # the lazy-loaded variant: extra attributes on the <a>, icon in data-src,
        # headline in a div
        page = ('<a href="https://www.futbolfantasy.com/laliga/noticias/156568-x" class="noticia" alt="x">'
                '<img class="lazyload" src="default.jpg" data-src="https://static.futbolfantasy.com/uploads/images/tiponoticia/icono_big_lesion.png">'
                f'<div class="date"><span class="day">{_today()}</span> <span class="time">14:45</span></div>'
                '<div class="titular mb-2 pr-2">Mikautadze, baja por lesión</div>'
                '<div class="tipo-imagen"><img alt="x" /></div></a>')
        [item] = news._parse(page, "villarreal")
        self.assertEqual((item["tipo"], item["titular"], item["hora"]), ("lesion", "Mikautadze, baja por lesión", "14:45"))

    def test_parse_skips_match_and_more_links(self):
        page = ('<a href="https://www.futbolfantasy.com/partidos/22598-sevilla-malaga" class="noticia">'
                '<h3 class="titular">Jornada 15: Sevilla 6-1 Málaga</h3></a>'
                '<a href="https://www.futbolfantasy.com/laliga/equipos/sevilla/noticias/1" class="noticia">'
                '<div class="titular">Ver más noticias del Sevilla</div></a>')
        self.assertEqual(news._parse(page, "sevilla"), [])

    def test_bad_news_matches_player(self):
        news.team_news = lambda slug: news._parse(HTML, slug)
        self.assertEqual(len(news.bad_news_for("Pathé I. Ciss", "Pathe Ciss", "rayo-vallecano")), 1)
        self.assertEqual(news.bad_news_for("Lejeune", "Florian Lejeune", "rayo-vallecano"), [])


def _item(day, time, tipo, titular, nid):
    icon = f'<img src="https://static.futbolfantasy.com/uploads/images/tiponoticia/icono_big_{tipo}.png">' if tipo else ""
    return (f'<a href="https://www.futbolfantasy.com/laliga/noticias/{nid}-x" class="noticia">{icon}'
            f'<div class="date"><span class="day">{day}</span> <span class="time">{time}</span></div>'
            f'<h2 class="titular">{titular}</h2></a>')


def _today(offset=0):
    from datetime import timedelta
    return (datetime.now() - timedelta(days=offset)).strftime("%d/%m")


def _lamine(*items):
    page = "".join(_item(*i) for i in items)
    news.team_news = lambda slug: news._parse(page, slug)


class InjuryNews(unittest.TestCase):
    def test_parse_keeps_the_time(self):
        self.assertEqual(news._parse(HTML, "rayo-vallecano")[0]["hora"], "22:50")

    def test_the_official_report_rules_him_out(self):
        # the page that cost a wrong call: the press tagged Lamine at 90% and the
        # club's medical report that afternoon had him out until after Christmas
        _lamine((_today(), "14:42", "lesion", "Parte médico oficial de Lamine Yamal, que no volverá hasta después de Navidad", 156236),
                (_today(), "13:32", None, "Koundé hace carrera y Christensen no salta al césped en la sesión previa al parte de Lamine", 156226))
        verdict, item = news.injury_news("Lamine Yamal", "Lamine Yamal Nasraoui", "barcelona")
        self.assertEqual(verdict, "out")
        self.assertIn("Navidad", item["titular"])

    def test_the_newest_headline_wins_even_on_the_same_day(self):
        _lamine((_today(), "09:10", "lesion", "Lamine Yamal apunta a estar disponible contra el Celta tras el susto", 156180),
                (_today(), "14:42", "lesion", "Parte médico oficial de Lamine Yamal, que no volverá hasta después de Navidad", 156236))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona")[0], "out")
        _lamine((_today(1), "14:42", "lesion", "Parte médico oficial de Lamine Yamal, que no volverá hasta después de Navidad", 156236),
                (_today(), "09:10", "lesion", "Lamine Yamal recibe el alta y estará disponible contra el Celta", 156300))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona")[0], "fit")

    def test_a_coach_denying_the_injury_reads_fit(self):
        _lamine((_today(), "11:00", "ruedaprensa", "Flick, en DAZN, descarta que Lamine esté lesionado y habla de Cancelo", 156100))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona")[0], "fit")

    def test_a_negated_availability_is_not_fit(self):
        _lamine((_today(), "11:00", "lesion", "Lamine Yamal no estará disponible ante el Celta", 156100))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona")[0], "out")

    def test_vague_or_foreign_headlines_decide_nothing(self):
        _lamine((_today(), "11:00", "lesion", "El Barça rebaja la preocupación por Lamine Yamal tras su cambio", 156100),
                (_today(), "12:00", "lesion", "Christensen, descartado para recibir al Celta", 156101))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona"), (None, None))

    def test_a_name_next_to_punctuation_still_matches(self):
        _lamine((_today(), "15:19", "lesion", "Christensen, descartado para recibir al Celta según Mundo Deportivo", 156240))
        self.assertEqual(news.injury_news("Christensen", "Andreas Christensen", "barcelona")[0], "out")
        self.assertEqual(len(news.bad_news_for("Christensen", "Andreas Christensen", "barcelona")), 1)

    def test_a_hyphenated_name_still_matches(self):
        _lamine((_today(), "10:00", "lesion", "Kang-In Lee se pierde el partido ante el Betis", 156400))
        self.assertEqual(news.injury_news("Kang-In Lee", "Lee Kang-In", "atletico")[0], "out")

    def test_playing_through_an_injury_decides_nothing(self):
        _lamine((_today(), "14:07", "lesion", "Gordon jugó ante el Atlético con una rotura de ligamento en la mano", 156231))
        self.assertEqual(news.injury_news("Gordon", "Anthony Gordon", "barcelona"), (None, None))

    def test_old_news_is_ignored(self):
        _lamine((_today(news.RECENT_DAYS + 2), "11:00", "lesion", "Lamine Yamal se pierde el próximo partido", 150000))
        self.assertEqual(news.injury_news("Lamine Yamal", "Lamine Yamal", "barcelona"), (None, None))


if __name__ == "__main__":
    unittest.main()
