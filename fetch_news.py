"""
Fetches headlines from free public RSS feeds, tags them by sector using
keyword matching, and removes duplicate stories.

Run directly (python3 fetch_news.py) to see what it gathers, printed to
the screen. Nothing is sent anywhere in this script.
"""

import calendar
import sys
import time
from difflib import SequenceMatcher

import feedparser

sys.path.insert(0, "config")
from settings import RSS_FEEDS, SECTOR_KEYWORDS

# How far back to look for "last 24 hours" news. Set a bit above 24h to
# allow for the run happening a little later, feeds lagging, etc.
LOOKBACK_HOURS = 26


def fetch_all_feeds():
    """Fetch every RSS feed. If one fails, skip it and keep going."""
    entries = []
    cutoff = time.time() - LOOKBACK_HOURS * 3600
    for category, urls in RSS_FEEDS.items():
        for url in urls:
            try:
                parsed = feedparser.parse(url)
                if parsed.bozo and not parsed.entries:
                    # bozo = feedparser hit a parsing problem AND got nothing usable
                    print(f"  [skip] {url} -> could not parse ({parsed.bozo_exception})")
                    continue
                count = 0
                skipped_old = 0
                for e in parsed.entries:
                    published_struct = e.get("published_parsed") or e.get("updated_parsed")
                    if published_struct is None:
                        # No date info at all - keep it, we can't tell how old it is.
                        published_ts = None
                    else:
                        published_ts = calendar.timegm(published_struct)
                        if published_ts < cutoff:
                            skipped_old += 1
                            continue
                    entries.append({
                        "title": e.get("title", "").strip(),
                        "summary": e.get("summary", "").strip(),
                        "link": e.get("link", ""),
                        "published": e.get("published", ""),
                        "published_ts": published_ts,
                        "source_category": category,
                    })
                    count += 1
                print(f"  [ok]   {url} -> {count} recent stories ({skipped_old} older skipped)")
            except Exception as exc:
                print(f"  [skip] {url} -> error: {exc}")
    return entries


def tag_sectors(entries):
    """Attach a list of matching sectors to each entry based on keywords."""
    for entry in entries:
        haystack = f"{entry['title']} {entry['summary']}".lower()
        matched = []
        for sector, keywords in SECTOR_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in haystack:
                    matched.append(sector)
                    break
        entry["sectors"] = matched
    return entries


def _similar(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def dedupe(entries):
    """Drop stories whose titles are near-duplicates of one already kept."""
    kept = []
    for entry in entries:
        if not entry["title"]:
            continue
        is_dupe = any(_similar(entry["title"], k["title"]) > 0.85 for k in kept)
        if not is_dupe:
            kept.append(entry)
    return kept


def get_relevant_news():
    """Full pipeline: fetch, tag, dedupe, keep only sector-relevant + politics stories."""
    print("Fetching RSS feeds...")
    entries = fetch_all_feeds()
    entries = tag_sectors(entries)
    entries = dedupe(entries)

    sector_news = [e for e in entries if e["sectors"]]
    politics_news = [e for e in entries if e["source_category"] == "politics"]

    return sector_news, politics_news


if __name__ == "__main__":
    start = time.time()
    sector_news, politics_news = get_relevant_news()
    elapsed = time.time() - start

    print(f"\nDone in {elapsed:.1f}s")
    print(f"Sector-relevant stories: {len(sector_news)}")
    print(f"Politics stories: {len(politics_news)}\n")

    print("=== Sample sector-relevant stories ===")
    for e in sector_news[:15]:
        print(f"- [{', '.join(e['sectors'])}] {e['title']}")
        print(f"    {e['link']}")

    print("\n=== Sample politics stories ===")
    for e in politics_news[:5]:
        print(f"- {e['title']}")
        print(f"    {e['link']}")
