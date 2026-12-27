"""Wikipedia article for an exact ICAO type code, from Wikipedia's own type list.

The page "List of aircraft type designators" is fetched at runtime through the
MediaWiki API and never bundled. A code gets an article only when every row the
list has for that code links to the same single article. A code with no row,
a row without a link, or rows that link to different articles gets none, so a
missing link is an honest "no exact article known", never a guess.
"""

from __future__ import annotations

import logging
import threading
import time
from html.parser import HTMLParser
from typing import Any

import requests

from services.aircraft_photos import DEFAULT_CONTACT

logger = logging.getLogger(__name__)

WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
LIST_PAGE = "List_of_aircraft_type_designators"
ARTICLE_BASE_URL = "https://en.wikipedia.org"
_REFRESH_INTERVAL_S = 24 * 3600
_DOWNLOAD_TIMEOUT_S = 30
_CODE_COLUMN = 0
_MODEL_COLUMN = 2
_COLUMNS = 3
_ARTICLE_PREFIX = "/wiki/"
_lock = threading.RLock()
_article_by_code: dict[str, str] = {}
_last_refresh = 0.0


def _user_agent() -> str:
    from services.network_utils import outbound_user_agent

    return f"{outbound_user_agent('wikipedia')} (+{DEFAULT_CONTACT})"


class _ListParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[tuple[str, list[str]]]] = []
        self._row: list[tuple[str, list[str]]] | None = None
        self._cell_text: list[str] | None = None
        self._cell_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell_text = []
            self._cell_links = []
        elif tag == "a" and self._cell_text is not None:
            href = dict(attrs).get("href") or ""
            if href.startswith(_ARTICLE_PREFIX) and ":" not in href and "#" not in href:
                self._cell_links.append(href)

    def handle_data(self, data: str) -> None:
        if self._cell_text is not None:
            self._cell_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._row is not None and self._cell_text is not None:
            self._row.append(("".join(self._cell_text).strip(), self._cell_links))
            self._cell_text = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None


def parse_articles(html: Any) -> dict[str, str]:
    if not isinstance(html, str):
        raise ValueError("type list page is not text")
    parser = _ListParser()
    parser.feed(html)
    links_by_code: dict[str, list[str | None]] = {}
    for row in parser.rows:
        if len(row) < _COLUMNS:
            continue
        code = row[_CODE_COLUMN][0].upper()
        model_links = row[_MODEL_COLUMN][1]
        if not code or " " in code:
            continue
        links_by_code.setdefault(code, []).append(model_links[0] if model_links else None)
    articles: dict[str, str] = {}
    for code, links in links_by_code.items():
        distinct = set(links)
        if len(distinct) == 1 and None not in distinct:
            articles[code] = ARTICLE_BASE_URL + links[0]
    if not articles:
        raise ValueError("type list page has no linked rows")
    return articles


def refresh_type_articles(force: bool = False) -> bool:
    """Fetch the list; a failed fetch keeps the last good table.

    Returns True when a fetch was attempted, False when the table is still fresh.
    """
    global _article_by_code, _last_refresh

    with _lock:
        if not force and _article_by_code and (time.time() - _last_refresh) < _REFRESH_INTERVAL_S:
            return False
    try:
        response = requests.get(
            WIKIPEDIA_API_URL,
            params={
                "action": "parse",
                "page": LIST_PAGE,
                "prop": "text",
                "format": "json",
                "formatversion": "2",
            },
            timeout=_DOWNLOAD_TIMEOUT_S,
            headers={"User-Agent": _user_agent()},
        )
        response.raise_for_status()
        articles = parse_articles(response.json().get("parse", {}).get("text"))
    except (requests.RequestException, OSError, ValueError, AttributeError) as exc:
        logger.warning("aircraft type article list refresh failed: %s", exc)
        return True
    with _lock:
        _article_by_code = articles
        _last_refresh = time.time()
    logger.info("aircraft type article list refreshed: %d codes", len(articles))
    return True


def lookup_type_article(type_code: str) -> str:
    key = (type_code or "").strip().upper()
    with _lock:
        return _article_by_code.get(key, "")
