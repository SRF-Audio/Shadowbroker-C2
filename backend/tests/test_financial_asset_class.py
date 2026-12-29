from services.fetchers.financial import _tag_asset_class


def test_every_crypto_ticker_is_tagged_crypto_and_others_equity():
    quotes = {
        "BTC": {"price": 1.0},
        "SOL": {"price": 2.0},
        "NVDA": {"price": 3.0},
    }

    tagged = _tag_asset_class(quotes)

    assert tagged["BTC"]["asset_class"] == "crypto"
    assert tagged["SOL"]["asset_class"] == "crypto"
    assert tagged["NVDA"]["asset_class"] == "equity"
    assert "asset_class" not in quotes["BTC"]


def _stocks(monkeypatch, initial=None):
    from services.fetchers import _store

    monkeypatch.setitem(_store.latest_data, "stocks", dict(initial or {}))
    return _store


def test_defense_quotes_keep_crypto_already_in_stocks(monkeypatch):
    from services.fetchers import unusual_whales
    from services import unusual_whales_connector as connector

    store = _stocks(monkeypatch, {"BTC": {"price": 9.0, "asset_class": "crypto"}})
    monkeypatch.setenv("FINNHUB_API_KEY", "test-key")
    monkeypatch.setattr(connector, "fetch_defense_quotes", lambda: {"RTX": {"price": 100.0}})
    monkeypatch.setattr(connector, "fetch_congress_trades", lambda: {"trades": []})
    monkeypatch.setattr(connector, "fetch_insider_transactions", lambda: {"transactions": []})

    unusual_whales.fetch_unusual_whales()

    stocks = store.latest_data["stocks"]
    assert stocks["BTC"]["asset_class"] == "crypto"
    assert stocks["RTX"]["asset_class"] == "equity"


def test_financial_fetch_keeps_defense_quotes_already_in_stocks(monkeypatch):
    from services.fetchers import financial

    store = _stocks(monkeypatch, {"RTX": {"price": 100.0, "asset_class": "equity"}})
    monkeypatch.setenv("FINNHUB_API_KEY", "test-key")
    monkeypatch.setattr(financial, "_last_fetch_time", 0.0)
    monkeypatch.setattr(financial, "_last_fetch_results", {})
    monkeypatch.setattr(
        financial, "_fetch_finnhub_quote", lambda sym, key: (sym, {"price": 5.0, "change_percent": 1.0, "up": True})
    )

    financial.fetch_financial_markets()

    stocks = store.latest_data["stocks"]
    assert stocks["RTX"]["price"] == 100.0
    assert stocks["BTC"]["asset_class"] == "crypto"


def test_every_ticker_in_stocks_has_an_asset_class(monkeypatch):
    from services.fetchers import financial

    store = _stocks(monkeypatch)

    financial.merge_stock_quotes({"BTC": {"price": 1.0}, "LMT": {"price": 2.0}})
    financial.merge_stock_quotes({"ETH": {"price": 3.0}})

    assert {k: v["asset_class"] for k, v in store.latest_data["stocks"].items()} == {
        "BTC": "crypto",
        "LMT": "equity",
        "ETH": "crypto",
    }


def test_connector_no_longer_calls_premium_crypto_candle(monkeypatch):
    from services import unusual_whales_connector as connector

    paths = []

    def fake_request(path, params=None):
        paths.append(path)
        return {"c": 10.0, "dp": 1.0}

    connector._quote_cache.clear()
    monkeypatch.setattr(connector, "_request", fake_request)

    quotes = connector.fetch_defense_quotes()

    assert set(paths) == {"/quote"}
    assert "BTC" not in quotes
