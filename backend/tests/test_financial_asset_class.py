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
