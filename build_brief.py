"""
Takes the news gathered by fetch_news.py, sends it to the Claude API, and
gets back the finished market brief as STRUCTURED DATA (a Python dict).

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
from settings import CLAUDE_MODEL, SECTOR_KEYWORDS, WATCHLIST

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


def build_system_prompt(sector_names):
    sector_list = ", ".join(f'"{s}"' for s in sector_names)
    return f"""You are a financial news editor producing structured data for a personal \
daily market brief. You are given real news headlines/summaries/links gathered from \
public RSS feeds in the last ~26 hours. You do NOT have access to live stock prices in \
this run, so anything you write about indices or watchlist tickers must be qualitative, \
based only on what the sources actually say - never invent specific numbers, percentages, \
or price levels that are not explicitly stated in the source text.

Ground rules:
- Never invent facts. If the sources don't say it, don't write it.
- Every item must be traceable to one or more of the supplied stories; include their links.
- Write in professional yet simple language. Avoid unnecessary jargon; when a financial \
term is genuinely necessary, use it plainly within the sentence itself rather than adding \
a parenthetical definition.
- Be concise - this is read on a phone before work.
- Respond with ONLY a single valid JSON object. No markdown code fences, no commentary \
before or after, no trailing commas. Just the raw JSON.

The JSON must match this exact shape:

{{
  "market_pulse": "2-3 sentence string on major indices + overall mood, qualitative only",
  "sectors": [
    {{
      "name": one of [{sector_list}],
      "stories": [
        {{
          "headline": "short bold-worthy headline sentence, not a question",
          "context": "1-2 sentences of plain-language context",
          "why_it_matters": "one sentence, plain language",
          "links": ["https://...", "..."]
        }}
      ]
    }}
  ],
  "politics": [
    {{"text": "1-2 sentences, plain language, one story per bullet", "links": ["https://..."]}}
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
- "watchlist": only include tickers where something notable happened. Empty array is fine \
and expected most days.
- "coming_up": only include real upcoming events mentioned in the sources. Empty array is \
fine if nothing was mentioned.
- "politics": a few of the most important global politics stories from the supplied \
politics stories, each written as a single tight bullet of 1-2 sentences - not a paragraph.
"""


def build_user_prompt(sector_news, politics_news):
    today = datetime.now(timezone.utc).strftime("%A, %B %d, %Y")
    watchlist_symbols = ", ".join(w["symbol"] for w in WATCHLIST)

    stories_block = format_stories_for_prompt(sector_news, politics_news)

    return f"""Today is {today} (UTC).

My watchlist tickers: {watchlist_symbols}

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

    client = anthropic.Anthropic()
    system_prompt = build_system_prompt(list(SECTOR_KEYWORDS.keys()))
    user_prompt = build_user_prompt(sector_news, politics_news)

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

    return brief_data, response.usage


if __name__ == "__main__":
    brief_data, usage = generate_brief()
    print(json.dumps(brief_data, indent=2))
    print(f"\n[tokens used: input={usage.input_tokens}, output={usage.output_tokens}]")
