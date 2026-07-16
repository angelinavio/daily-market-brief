"""
Fetches basic price data (current price, change, % change vs previous
close) for major indices and watchlist tickers, using the free Finnhub
API.

If a symbol fails to fetch - for example an index or CFD-style symbol
that Finnhub's free tier doesn't support - it's skipped silently. The
brief still generates fine without it, consistent with the rest of this
project's "one failure shouldn't break the whole run" approach.

Run directly (python3 fetch_market_data.py) to see what data comes back
for your configured indices/watchlist, printed to the screen.
"""

import json
import os
import sys

import requests
from dotenv import load_dotenv

sys.path.insert(0, "config")
from settings import INDICES, WATCHLIST

load_dotenv()

FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY")
FINNHUB_QUOTE_URL = "https://finnhub.io/api/v1/quote"


def _fetch_quote(symbol: str) -> dict | None:
    try:
        resp = requests.get(
            FINNHUB_QUOTE_URL,
            params={"symbol": symbol, "token": FINNHUB_API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        # Finnhub returns all-zero/None fields for symbols it doesn't
        # recognize or doesn't support on the free tier - treat as a miss.
        if not data or not data.get("c"):
            return None
        return {
            "current": data["c"],
            "prev_close": data["pc"],
            "change": data["d"],
            "percent_change": data["dp"],
            "data_symbol": symbol,
        }
    except Exception:
        return None


def get_market_data() -> dict:
    """Returns {"indices": {symbol: quote}, "watchlist": {symbol: quote}}."""
    if not FINNHUB_API_KEY:
        return {"indices": {}, "watchlist": {}}

    indices = {}
    for item in INDICES:
        quote = _fetch_quote(item["data_symbol"])
        if quote:
            indices[item["symbol"]] = quote

    watchlist = {}
    for item in WATCHLIST:
        if not item.get("data_symbol"):
            continue
        quote = _fetch_quote(item["data_symbol"])
        if quote:
            watchlist[item["symbol"]] = quote

    return {"indices": indices, "watchlist": watchlist}


if __name__ == "__main__":
    data = get_market_data()
    print(json.dumps(data, indent=2))
    fetched = len(data["indices"]) + len(data["watchlist"])
    total = len(INDICES) + len([w for w in WATCHLIST if w.get("data_symbol")])
    print(f"\nFetched {fetched}/{total} symbols successfully.")
