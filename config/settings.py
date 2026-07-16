"""
Your personal settings for the Daily Market Brief.
Edit this file any time to change your sectors, tickers, feeds, or timing.
No coding knowledge needed — just edit the text between quotes, keeping the
commas and brackets in place.
"""

# --- Who gets the email ---
# Change this to your own email address.
RECIPIENT_EMAIL = "you@example.com"

# --- Your sectors of interest (used to filter/tag news stories) ---
# Each sector has a list of keywords used to match news headlines/summaries.
# Add, remove, or rename sectors freely - the email layout adapts automatically.
SECTOR_KEYWORDS = {
    "Tech & AI": [
        "artificial intelligence", "AI ", "chip", "semiconductor", "software",
        "cloud computing", "data center", "Nvidia", "Apple", "Microsoft",
        "Google", "Amazon", "Meta", "OpenAI", "big tech", "app store",
        "cybersecurity", "startup", "IPO",
    ],
    "Energy & Renewables": [
        "oil", "gas prices", "OPEC", "renewable", "solar", "wind power",
        "battery", "electric vehicle", "EV ", "energy transition",
        "carbon", "climate", "green energy", "natural gas", "crude",
        "utility", "power grid",
    ],
    "Finance & Banking": [
        "Federal Reserve", "interest rate", "central bank", "bank ",
        "inflation", "Wall Street", "stock market", "bond yield",
        "IMF", "ECB", "Bank of England", "credit", "loan", "regulator",
        "SEC ", "earnings",
    ],
}

# --- Your watchlist tickers ---
# Replace with whatever tickers you actually want to follow.
# "symbol" is what's displayed in the email.
# "data_symbol" is what's looked up for live prices (see ENABLE_MARKET_DATA
# below) - leave it matching "symbol" for ordinary stock tickers, or set to
# None to skip price lookups for that item (it's still used for news
# matching). If you track an index/CFD-style symbol that isn't a plain
# stock ticker, point data_symbol at the closest liquid ETF instead (e.g.
# "SPY" for the S&P 500) - Finnhub's free tier doesn't support raw index
# symbols like "^GSPC".
WATCHLIST = [
    {"symbol": "AAPL", "data_symbol": "AAPL"},
    {"symbol": "MSFT", "data_symbol": "MSFT"},
    {"symbol": "GOOG", "data_symbol": "GOOG"},
    {"symbol": "AMZN", "data_symbol": "AMZN"},
]

# --- Major indices always shown in "Market Pulse" ---
# Only used if you enable live market data (see ENABLE_MARKET_DATA below).
# These track SPY/QQQ (liquid ETFs that follow the S&P 500 / Nasdaq-100)
# rather than the raw index symbols, since Finnhub's free tier doesn't
# support ^GSPC/^NDX directly - close enough for a daily directional read.
INDICES = [
    {"symbol": "S&P 500", "data_symbol": "SPY"},
    {"symbol": "Nasdaq", "data_symbol": "QQQ"},
]

# --- Free public RSS feeds, tagged by rough category ---
# We fetch all of these, then filter by the sector keywords above.
# Feel free to add your own feeds, or remove ones you don't want. If a
# feed goes offline or stops updating, it's automatically skipped - it
# won't break the brief.
RSS_FEEDS = {
    "general_markets": [
        "https://feeds.marketwatch.com/marketwatch/topstories/",
        "https://feeds.marketwatch.com/marketwatch/marketpulse/",
        "https://finance.yahoo.com/news/rssindex",
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    ],
    "tech": [
        "https://techcrunch.com/feed/",
        "http://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://www.cnbc.com/id/19854910/device/rss/rss.html",
    ],
    "energy": [
        "https://oilprice.com/rss/main",
    ],
    "finance": [
        "https://www.cnbc.com/id/10000664/device/rss/rss.html",
        "http://feeds.bbci.co.uk/news/business/rss.xml",
    ],
    "politics": [
        "http://feeds.bbci.co.uk/news/world/rss.xml",
    ],
}

# --- Timing ---
# The actual schedule lives in .github/workflows/daily-brief.yml as a UTC
# cron expression - GitHub Actions cannot read this value, it's just here
# for reference. See the README for how to pick your own send time.
# GitHub Actions cron is always UTC and never auto-adjusts for daylight
# saving time - if that matters to you, the README explains your options.
CRON_UTC_TIME = "06:30"  # example: 06:30 UTC

# --- Market data (optional, off by default) ---
# Set to True once you've signed up for a free Finnhub API key and added
# FINNHUB_API_KEY to your .env file. This adds real prices to the Market
# Pulse and watchlist sections, plus a small chart of today's % moves.
# Until then, the brief runs on news headlines only, which works
# perfectly well on its own.
ENABLE_MARKET_DATA = False

# --- Claude API ---
# See https://console.anthropic.com for current model names and pricing.
# Sonnet-tier models keep this near-free to run daily; Opus-tier models
# are notably more capable but cost roughly 5-8x more per email.
CLAUDE_MODEL = "claude-sonnet-4-6"

# --- Your Claude Project link (optional) ---
# If you want a "Ask me about today's brief" button at the bottom of every
# email linking to a Claude Project where you can discuss the news, put
# its shareable link here. Leave as None to hide the button entirely.
CLAUDE_PROJECT_LINK = None
