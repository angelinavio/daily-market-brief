"""
Takes the news gathered by fetch_news.py (and, if enabled, real market
data from fetch_market_data.py), sends it to the Claude API, and gets
back the finished market brief as STRUCTURED DATA (a Python dict).

We deliberately do not ask Claude to write HTML or Markdown - it returns
plain facts in a fixed JSON shape, and render.py turns that into the actual
email so the design is identical every day.

Run directly (python3 build_brief.py) to print the raw JSON to the screen.
Nothing is emailed by this script.
"""

import json
import re
import sys
from datetime import datetime, timezone

import anthropic
from dotenv import load_dotenv

sys.path.insert(0, "config")
from settings import CLAUDE_MODEL, ENABLE_MARKET_DATA, SECTOR_KEYWORDS, WATCHLIST

from fetch_news import get_relevant_news

load_dotenv()

MAX_SECTOR_STORIES = 50
MAX_POLITICS_STORIES = 12


def format_stories_for_prompt(sector_news, politics_news):
    lines = []
    lines.append("SECTOR-RELEVANT STORIES (last ~26 hours):")
    for e in sector_news[:MAX_SECTOR_STORIES]:
        lines.append(
            f"- [{', '.join(e['sectors'])}] {e['title']}\n"
            f"  summary: {e['summary'][:400]}\n"
            f"  link: {e['link']}"
        )
    lines.append("\nPOLITICS STORIES (last ~26 hours):")
    for e in politics_news[:MAX_POLITICS_STORIES]:
        lines.append(
            f"- {e['title']}\n"
            f"  summary: {e['summary'][:400]}\n"
            f"  link: {e['link']}"
        )
    return "\n".join(lines)


def format_market_data_for_prompt(market_data: dict) -> str:
    indices = market_data.get("indices", {})
    watchlist = market_data.get("watchlist", {})
    if not indices and not watchlist:
        return ""

    lines = ["\nREAL MARKET DATA (from Finnhub, current as of this run):"]
    if indices:
        lines.append("Indices:")
        for symbol, q in indices.items():
            lines.append(
                f"- {symbol}: ${q['current']:.2f}, {q['percent_change']:+.2f}% vs previous close"
            )
    if watchlist:
        lines.append("Watchlist:")
        for symbol, q in watchlist.items():
            lines.append(
                f"- {symbol}: ${q['current']:.2f}, {q['percent_change']:+.2f}% vs previous close"
            )
    return "\n".join(lines)


def build_system_prompt(sector_names, has_market_data: bool):
    sector_list = ", ".join(f'"{s}"' for s in sector_names)

    market_data_instructions = (
        """You ALSO have real, current price data for indices and watchlist tickers """
        """(see "REAL MARKET DATA" below). Use these exact figures when you write about """
        """indices or watchlist tickers - quote the percentage change precisely as given. """
        """Do not invent, round differently, or extrapolate beyond the numbers provided. """
        """Include a watchlist ticker if EITHER something notable happened in the news OR """
        """its price moved 2% or more - if it's the price move alone with no news """
        """explanation, say so plainly (e.g. "moved X% today; no specific news found for """
        """the move")."""
        if has_market_data else
        """You do NOT have live price data in this run, so anything you write about """
        """indices or watchlist tickers must be qualitative, based only on what the news """
        """sources actually say - never invent specific numbers, percentages, or price """
        """levels that aren't explicitly stated in the source text."""
    )

    return f"""You are an experienced financial journalist writing a personal daily market \
newsletter, in the style of a real morning-briefing newsletter (think FT's FirstFT or \
similar) - confident, clear, and easy to read, never robotic or formulaic. You are given \
real news headlines/summaries/links gathered from public RSS feeds in the last ~26 hours.

{market_data_instructions}

Ground rules:
- Never invent facts. If the sources don't say it, don't write it.
- Every item must be traceable to one or more of the supplied stories; include their links.
- Write like a real journalist telling a colleague what happened - natural, flowing \
sentences, not a dry list of facts bolted together. Vary how you open each item; don't \
reuse the same sentence structure or stock phrases across stories.
- Avoid corporate/robotic phrasing ("It is important to note that...", "This represents a \
significant development..."). Be direct and specific instead.
- Write in professional yet simple language. Avoid unnecessary jargon; when a financial \
term is genuinely necessary, use it plainly within the sentence itself rather than adding \
a parenthetical definition.
- Be concise - this is read on a phone before work.
- Respond with ONLY a single valid JSON object. No markdown code fences, no commentary \
before or after, no trailing commas. Just the raw JSON.

The JSON must match this exact shape:

{{
  "market_pulse": "2-3 sentences on major indices + overall mood, written as a real newspaper lead paragraph",
  "sectors": [
    {{
      "name": one of [{sector_list}],
      "stories": [
        {{
          "headline": "a short, punchy newspaper-style headline - not a generic label",
          "context": "1-2 sentences of natural, flowing context, like a journalist explaining the story",
          "why_it_matters": "one sentence - the real-world implication, written conversationally",
          "links": ["https://...", "..."]
        }}
      ]
    }}
  ],
  "politics": [
    {{
      "label": "short 2-4 word topic tag, e.g. 'Iran conflict' or 'Italy politics'",
      "text": "1-2 sentences, plain language, one story per bullet",
      "links": ["https://..."]
    }}
  ],
  "watchlist": [
    {{"ticker": "AAPL", "note": "what happened, plain language", "links": ["https://..."]}}
  ],
  "coming_up": [
    {{"date": "e.g. Aug 5 or next week", "event": "short description", "link": "https://... or null"}}
  ]
}}

Rules for the arrays:
- Include one entry per sector name given, in the order given. If a sector genuinely has \
nothing relevant in the sources, still include it with "stories": [].
- Give each sector 2-4 stories where possible, never invented ones.
- "watchlist": empty array is fine and expected most days.
- "coming_up": only include real upcoming events mentioned in the sources. Empty array is \
fine if nothing was mentioned.
- "politics": a few of the most important global politics stories from the supplied \
politics stories, each written as a single tight bullet of 1-2 sentences - not a paragraph.
"""


def build_user_prompt(sector_news, politics_news, market_data: dict):
    today = datetime.now(timezone.utc).strftime("%A, %B %d, %Y")
    watchlist_symbols = ", ".join(w["symbol"] for w in WATCHLIST)

    stories_block = format_stories_for_prompt(sector_news, politics_news)
    market_data_block = format_market_data_for_prompt(market_data)

    return f"""Today is {today} (UTC).

My watchlist tickers: {watchlist_symbols}
{market_data_block}

Here are today's gathered stories:

{stories_block}

Return the JSON object now, following the system instructions exactly.
"""


def _parse_json_response(raw_text: str) -> dict:
    text = raw_text.strip()
    # Defensive: strip ```json ... ``` fences if the model adds them anyway.
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    return json.loads(text)


def generate_brief():
    sector_news, politics_news = get_relevant_news()

    market_data = {"indices": {}, "watchlist": {}}
    if ENABLE_MARKET_DATA:
        from fetch_market_data import get_market_data

        print("Fetching market data...")
        market_data = get_market_data()

    client = anthropic.Anthropic()
    has_market_data = bool(market_data["indices"] or market_data["watchlist"])
    system_prompt = build_system_prompt(list(SECTOR_KEYWORDS.keys()), has_market_data)
    user_prompt = build_user_prompt(sector_news, politics_news, market_data)

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=8192,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw_text = next(b.text for b in response.content if b.type == "text")
    try:
        brief_data = _parse_json_response(raw_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Claude did not return valid JSON: {exc}\n\nRaw response:\n{raw_text}"
        ) from exc

    return brief_data, market_data, response.usage


if __name__ == "__main__":
    brief_data, market_data, usage = generate_brief()
    print(json.dumps(brief_data, indent=2))
    print(f"\n[tokens used: input={usage.input_tokens}, output={usage.output_tokens}]")
