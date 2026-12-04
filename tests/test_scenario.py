import pytest

from chuleta.cli import _scenario, _what_if_cash


def player(nick, name=None, pid=None):
    return {"playerTeamId": pid or nick, "playerMaster": {"id": pid or nick, "nickname": nick, "name": name or nick}}


TEAM = {"players": [player("Javi Rodríguez"), player("Javi Guerra"), player("Isco")], "teamMoney": 1}
MARKET = [player("Kike Salas", "Enrique Salas", "m1"), player("Edu Expósito", pid="m2")]


def test_a_scenario_drops_squad_players_and_adds_market_ones():
    t, sold, bought = _scenario(TEAM, MARKET, sin=["javi rodriguez"], con=["kike salas"])
    assert [p["playerMaster"]["nickname"] for p in t["players"]] == ["Javi Guerra", "Isco", "Kike Salas"]
    assert t["teamMoney"] == 1
    assert len(TEAM["players"]) == 3  # the real squad is left alone
    assert [p["playerMaster"]["nickname"] for p in sold + bought] == ["Javi Rodríguez", "Kike Salas"]


def test_names_match_without_accents_and_on_the_full_name():
    t, _, _ = _scenario(TEAM, MARKET, sin=["isco"], con=["enrique salas"])
    assert "Kike Salas" in [p["playerMaster"]["nickname"] for p in t["players"]]


def test_an_ambiguous_or_unknown_name_stops_with_the_candidates():
    with pytest.raises(SystemExit, match="Javi Rodríguez, Javi Guerra"):
        _scenario(TEAM, MARKET, sin=["javi"], con=[])
    with pytest.raises(SystemExit, match="mercado"):
        _scenario(TEAM, MARKET, sin=[], con=["mbappe"])


def test_cash_keeps_now_apart_from_offers_not_yet_accepted():
    sold = [player("Javi Rodríguez", pid="s1"), player("Recio", pid="s2")]
    sold[1]["playerMaster"]["marketValue"] = 2_000_000
    bought = [{**player("Kike Salas", pid="m1"), "discr": "marketPlayerLeague", "salePrice": 49_000_000}]
    bought[0]["playerMaster"]["marketValue"] = 49_077_937
    offers = {"s1": [{"money": 6_805_871}, {"money": 6_500_000}]}
    cash = _what_if_cash(22_744_972, sold, bought, lambda p: offers.get(p["playerTeamId"], []))
    assert cash["ahora"] == 22_744_972
    assert cash["ventas"] == [("Javi Rodríguez", 6_805_871, "oferta"), ("Recio", 2_000_000, "valor")]
    assert cash["con_ventas"] == 22_744_972 + 6_805_871 + 2_000_000
    assert cash["compras"] == [("Kike Salas", 49_077_937)]
    assert cash["final"] == cash["con_ventas"] - 49_077_937
