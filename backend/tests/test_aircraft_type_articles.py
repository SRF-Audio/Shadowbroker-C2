import pytest
import requests

from services.fetchers import aircraft_type_articles as ata

PAGE = """
<table>
<tr><th>ICAO code</th><th>IATA type code</th><th>Model</th></tr>
<tr><td>B738</td><td>738</td><td><a href="/wiki/Boeing_737_Next_Generation">Boeing 737-800</a></td></tr>
<tr><td>B738</td><td>73H</td><td><a href="/wiki/Boeing_737_Next_Generation">Boeing 737-800 winglets</a></td></tr>
<tr><td>B732</td><td>732</td><td><a href="/wiki/Boeing_737_Classic">Boeing 737-200</a></td></tr>
<tr><td>B732</td><td>73M</td><td><a href="/wiki/Boeing_737#Combi">Boeing 737-200 Combi</a></td></tr>
<tr><td>B732</td><td>73X</td><td><a href="/wiki/Boeing_737_Original">Boeing 737-200 Freighter</a></td></tr>
<tr><td>A158</td><td>A58</td><td>Antonov An-158</td></tr>
<tr><td>E135</td><td>ER3</td><td><a href="/wiki/Embraer_ERJ_135">Embraer ERJ 135</a></td></tr>
<tr><td>E135</td><td>ERD</td><td>Embraer ERJ 145</td></tr>
<tr><td>C30J</td><td>C3J</td><td><a href="/wiki/File:Hercules.jpg"></a><a href="/wiki/Lockheed_Martin_C-130J_Hercules">Lockheed C-130J</a></td></tr>
</table>
"""


@pytest.fixture(autouse=True)
def articles(monkeypatch):
    monkeypatch.setattr(ata, "_article_by_code", {})
    monkeypatch.setattr(ata, "_last_refresh", 0.0)


def test_a_code_with_one_article_gets_that_article():
    parsed = ata.parse_articles(PAGE)
    assert parsed["B738"] == "https://en.wikipedia.org/wiki/Boeing_737_Next_Generation"
    assert parsed["C30J"] == "https://en.wikipedia.org/wiki/Lockheed_Martin_C-130J_Hercules"


def test_codes_with_conflicting_or_missing_links_get_none():
    parsed = ata.parse_articles(PAGE)
    assert "B732" not in parsed
    assert "A158" not in parsed
    assert "E135" not in parsed


def test_page_without_linked_rows_is_rejected():
    with pytest.raises(ValueError):
        ata.parse_articles("<table><tr><td>A158</td><td>A58</td><td>Antonov</td></tr></table>")
    with pytest.raises(ValueError):
        ata.parse_articles(None)


class _Response:
    def __init__(self, text):
        self._text = text

    def raise_for_status(self):
        return None

    def json(self):
        return {"parse": {"text": self._text}}


def test_refresh_loads_the_list_and_lookup_is_exact(monkeypatch):
    monkeypatch.setattr(ata.requests, "get", lambda *a, **k: _Response(PAGE))
    assert ata.refresh_type_articles(force=True) is True
    assert ata.lookup_type_article("b738").endswith("/Boeing_737_Next_Generation")
    assert ata.lookup_type_article("B73") == ""
    assert ata.lookup_type_article("") == ""
    assert ata.refresh_type_articles() is False


def test_failed_refresh_keeps_the_last_good_list(monkeypatch):
    monkeypatch.setattr(ata.requests, "get", lambda *a, **k: _Response(PAGE))
    ata.refresh_type_articles(force=True)

    def down(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(ata.requests, "get", down)
    assert ata.refresh_type_articles(force=True) is True
    assert ata.lookup_type_article("B738") != ""


def test_outage_before_any_refresh_gives_no_link(monkeypatch):
    def down(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(ata.requests, "get", down)
    ata.refresh_type_articles(force=True)
    assert ata.lookup_type_article("B738") == ""
