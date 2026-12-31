import urllib.error

from chuleta.sources import press

INDEX = '<a href="/laliga/equipos/betis">Betis</a> <a href="/laliga/equipos/levante">Levante</a>'


def down(url, **kw):
    raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, None)


def test_a_good_index_gives_the_clubs(monkeypatch):
    monkeypatch.setattr(press.http, "get_text", lambda url, **kw: INDEX)
    assert press.club_slugs() == ["betis", "levante"]


def test_a_broken_index_reuses_the_last_good_list(monkeypatch):
    monkeypatch.setattr(press.http, "get_text", lambda url, **kw: INDEX)
    press.club_slugs()
    monkeypatch.setattr(press.http, "get_text", down)
    assert press.club_slugs() == ["betis", "levante"]


def test_a_broken_index_with_no_saved_list_gives_no_clubs(monkeypatch):
    monkeypatch.setattr(press.http, "get_text", down)
    assert press.club_slugs() == []


def test_an_empty_index_does_not_overwrite_the_saved_list(monkeypatch):
    monkeypatch.setattr(press.http, "get_text", lambda url, **kw: INDEX)
    press.club_slugs()
    monkeypatch.setattr(press.http, "get_text", lambda url, **kw: "<html></html>")
    press.club_slugs()
    monkeypatch.setattr(press.http, "get_text", down)
    assert press.club_slugs() == ["betis", "levante"]


def test_probable_lineups_survive_a_broken_index(monkeypatch):
    monkeypatch.setattr(press.http, "get_text", down)
    assert press.probable_lineups() == {}
