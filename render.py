"""
Turns the structured brief data (a Python dict from build_brief.py) into:
  - a designed HTML email (render_html)
  - a clean plain-text fallback (render_plaintext)

Design language is editorial/newspaper-style (inspired by financial
newsletters like FT's FirstFT): serif typography, narrative prose with
bold inline labels, minimal color used only for the top rule, links, and
table headers. All design decisions live here in code, not in the Claude
prompt, so the look is identical every day regardless of content.
"""

import sys
from datetime import datetime, timezone
from urllib.parse import urlparse

sys.path.insert(0, "config")
from settings import CLAUDE_PROJECT_LINK

# --- Design tokens (the ONE accent color + supporting neutrals) ---
ACCENT = "#1D4ED8"          # deep blue - used sparingly: rule, links, table header tint
ACCENT_TINT = "#F3F6FD"     # very light tint, for the watchlist table header row
TEXT_DARK = "#111827"
TEXT_BODY = "#26313F"
TEXT_MUTED = "#6B7280"
TEXT_FAINT = "#9CA3AF"
BG_PAGE = "#FFFFFF"
DIVIDER = "#E2E5EA"          # hairline rule separating sections

SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

DOMAIN_NAMES = {
    "techcrunch.com": "TechCrunch",
    "cnbc.com": "CNBC",
    "marketwatch.com": "MarketWatch",
    "finance.yahoo.com": "Yahoo Finance",
    "bbc.co.uk": "BBC",
    "oilprice.com": "OilPrice",
    "reuters.com": "Reuters",
    "ft.com": "Financial Times",
    "investors.com": "Investor's Business Daily",
}


def get_source_name(url: str) -> str:
    netloc = urlparse(url).netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    for domain, name in DOMAIN_NAMES.items():
        if netloc == domain or netloc.endswith("." + domain):
            return name
    label = netloc.split(".")[0]
    return label.capitalize() if label else "Source"


def _source_links_html(links: list[str]) -> str:
    if not links:
        return ""
    seen = set()
    parts = []
    for url in links:
        name = get_source_name(url)
        if name in seen:
            continue
        seen.add(name)
        parts.append(
            f'<a href="{url}" style="color:{ACCENT}; text-decoration:underline;">{name}</a>'
        )
    return " &middot; ".join(parts)


def _source_names_plain(links: list[str]) -> str:
    if not links:
        return ""
    seen = set()
    names = []
    for url in links:
        name = get_source_name(url)
        if name not in seen:
            seen.add(name)
            names.append(name)
    return ", ".join(names)


def _section_heading(text: str) -> str:
    return (
        f'<h2 style="margin:0 0 14px 0; font-family:{SERIF}; font-size:20px; '
        f'font-weight:700; color:{TEXT_DARK};">{text}</h2>'
    )


def _section_wrapper(inner_html: str, first: bool = False) -> str:
    border = "" if first else f"border-top:1px solid {DIVIDER};"
    top_pad = "28px" if first else "34px"
    return f'<tr><td style="padding:{top_pad} 8px 6px 8px; {border}">{inner_html}</td></tr>'


# --- "In today's brief" summary bullets ---

def _top_bullets_html(brief_data: dict) -> str:
    items = []
    for sector in brief_data.get("sectors", []):
        stories = sector.get("stories", [])
        if stories:
            first = stories[0]
            link = first.get("links", [None])[0]
            headline = first.get("headline", "")
            if link:
                items.append(f'<a href="{link}" style="color:{TEXT_DARK}; text-decoration:none;">{headline}</a>')
            else:
                items.append(headline)
    if not items:
        return ""
    rows = "".join(
        f'<li style="margin:0 0 10px 0; font-family:{SERIF}; font-size:16px; '
        f'color:{TEXT_DARK}; line-height:1.5;">{item}</li>'
        for item in items
    )
    return f"""
    <p style="margin:0 0 12px 0; font-family:{SERIF}; font-size:16px; color:{TEXT_BODY};">
      Good morning. Here's what's moving in your sectors today:
    </p>
    <ul style="margin:0; padding:0 0 0 20px; list-style-type:square;">{rows}</ul>"""


# --- Market Pulse (narrative lead paragraph, no box) ---

def _market_pulse_html(market_pulse: str, has_chart: bool = False) -> str:
    chart_html = ""
    if has_chart:
        chart_html = f"""
        <img src="cid:market-chart" alt="Today's % change across your indices and watchlist"
             width="600" style="width:100%; max-width:600px; height:auto; display:block; margin:18px 0 6px 0;">
        <p style="margin:0; font-family:{SANS}; font-size:11px; color:{TEXT_FAINT};">% change vs previous close &middot; source: Finnhub</p>"""
    return _section_heading("Market Pulse") + (
        f'<p style="margin:0; font-family:{SERIF}; font-size:16px; color:{TEXT_BODY}; '
        f'line-height:1.65;">{market_pulse}</p>{chart_html}'
    )


# --- Sector sections: each story is a bullet of flowing prose ---

def _story_item_html(story: dict) -> str:
    sources = _source_links_html(story.get("links", []))
    source_line = (
        f'<p style="margin:6px 0 0 0; font-family:{SANS}; font-size:12px; color:{TEXT_FAINT};">{sources}</p>'
        if sources else ""
    )
    return f"""
    <li style="margin:0 0 24px 0;">
      <p style="margin:0 0 8px 0; font-family:{SERIF}; font-size:16px; color:{TEXT_BODY}; line-height:1.65;">
        <strong style="color:{TEXT_DARK};">{story.get('headline', '')}.</strong>
        {story.get('context', '')}
      </p>
      <p style="margin:0; font-family:{SERIF}; font-size:16px; color:{TEXT_BODY}; line-height:1.65;">
        <strong>Why it matters:</strong> {story.get('why_it_matters', '')}
      </p>
      {source_line}
    </li>"""


def _sector_section_html(sector: dict) -> str:
    name = sector.get("name", "")
    stories = sector.get("stories", [])
    if stories:
        items = "".join(_story_item_html(s) for s in stories)
        body = f'<ul style="margin:0; padding:0 0 0 20px; list-style-type:square;">{items}</ul>'
    else:
        body = f'<p style="margin:0; font-family:{SERIF}; font-size:15px; color:{TEXT_MUTED};">Nothing notable in the last 24 hours.</p>'
    return _section_heading(name) + body


# --- Politics: quick-hit bullets with bold topic labels ---

def _politics_html(politics: list[dict]) -> str:
    if not politics:
        body = f'<p style="margin:0; font-family:{SERIF}; font-size:15px; color:{TEXT_MUTED};">Nothing notable in the last 24 hours.</p>'
    else:
        items = []
        for p in politics:
            sources = _source_links_html(p.get("links", []))
            source_span = f' <span style="font-family:{SANS}; font-size:12px; color:{TEXT_FAINT};">({sources})</span>' if sources else ""
            label = p.get("label", "")
            label_html = f'<strong style="color:{TEXT_DARK};">{label}:</strong> ' if label else ""
            items.append(
                f'<li style="margin:0 0 14px 0; font-family:{SERIF}; font-size:15px; '
                f'color:{TEXT_BODY}; line-height:1.6;">{label_html}{p.get("text", "")}{source_span}</li>'
            )
        body = f'<ul style="margin:0; padding:0 0 0 20px; list-style-type:square;">{"".join(items)}</ul>'
    return _section_heading("Politics") + body


# --- Your watchlist: clean hairline table ---

def _watchlist_html(watchlist: list[dict]) -> str:
    if not watchlist:
        body = f'<p style="margin:0; font-family:{SERIF}; font-size:15px; color:{TEXT_MUTED};">No notable watchlist moves in the last 24 hours.</p>'
    else:
        rows = []
        for w in watchlist:
            sources = _source_links_html(w.get("links", []))
            source_html = f'<div style="margin-top:5px; font-family:{SANS}; font-size:11px; color:{TEXT_FAINT};">{sources}</div>' if sources else ""
            rows.append(f"""
            <tr>
              <td style="padding:12px 10px 12px 0; font-family:{SANS}; font-size:14px; font-weight:700; color:{TEXT_DARK}; vertical-align:top; border-bottom:1px solid {DIVIDER}; white-space:nowrap;">{w.get('ticker', '')}</td>
              <td style="padding:12px 0 12px 10px; font-family:{SERIF}; font-size:15px; color:{TEXT_BODY}; vertical-align:top; border-bottom:1px solid {DIVIDER}; line-height:1.55;">{w.get('note', '')}{source_html}</td>
            </tr>""")
        body = f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
          <tr>
            <th align="left" style="padding:8px 10px 8px 0; font-family:{SANS}; font-size:11px; letter-spacing:0.05em; text-transform:uppercase; color:{TEXT_MUTED}; background-color:{ACCENT_TINT}; border-bottom:2px solid {ACCENT};">Ticker</th>
            <th align="left" style="padding:8px 0 8px 10px; font-family:{SANS}; font-size:11px; letter-spacing:0.05em; text-transform:uppercase; color:{TEXT_MUTED}; background-color:{ACCENT_TINT}; border-bottom:2px solid {ACCENT};">Update</th>
          </tr>
          {"".join(rows)}
        </table>"""
    return _section_heading("Your watchlist") + body


# --- Coming up: compact bulleted list, bold dates ---

def _coming_up_html(coming_up: list[dict]) -> str:
    if not coming_up:
        body = f'<p style="margin:0; font-family:{SERIF}; font-size:15px; color:{TEXT_MUTED};">No specific upcoming events found in today\'s sources.</p>'
    else:
        items = []
        for c in coming_up:
            link = c.get("link")
            event_text = c.get("event", "")
            if link:
                event_html = f'<a href="{link}" style="color:{ACCENT}; text-decoration:underline;">{event_text}</a>'
            else:
                event_html = event_text
            items.append(
                f'<li style="margin:0 0 10px 0; font-family:{SERIF}; font-size:15px; '
                f'color:{TEXT_BODY}; line-height:1.6;"><strong style="color:{TEXT_DARK};">{c.get("date", "")}</strong> &mdash; {event_html}</li>'
            )
        body = f'<ul style="margin:0; padding:0 0 0 20px; list-style-type:square;">{"".join(items)}</ul>'
    return _section_heading("Coming up") + body


def render_html(brief_data: dict, has_chart: bool = False) -> str:
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")

    header = f"""
    <tr><td style="padding:32px 8px 18px 8px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
        <tr>
          <td style="font-family:{SERIF}; font-size:26px; font-weight:700; color:{TEXT_DARK};">Market Brief</td>
          <td align="right" style="font-family:{SANS}; font-size:13px; color:{TEXT_MUTED}; white-space:nowrap;">{today}</td>
        </tr>
      </table>
      <p style="margin:4px 0 0 0; font-family:{SANS}; font-size:13px; color:{TEXT_MUTED};">Compiled automatically from public news sources</p>
      <div style="margin-top:14px; border-top:3px solid {ACCENT};"></div>
    </td></tr>"""

    top_bullets = _top_bullets_html(brief_data)
    intro_section = _section_wrapper(top_bullets, first=True) if top_bullets else ""

    market_pulse = _section_wrapper(
        _market_pulse_html(brief_data.get('market_pulse', ''), has_chart=has_chart),
        first=not top_bullets,
    )

    sector_sections = "".join(
        _section_wrapper(_sector_section_html(s)) for s in brief_data.get("sectors", [])
    )
    politics_section = _section_wrapper(_politics_html(brief_data.get("politics", [])))
    watchlist_section = _section_wrapper(_watchlist_html(brief_data.get("watchlist", [])))
    coming_up_section = _section_wrapper(_coming_up_html(brief_data.get("coming_up", [])))

    project_link = (
        f'<a href="{CLAUDE_PROJECT_LINK}" style="color:{ACCENT}; text-decoration:underline; '
        f'font-family:{SANS}; font-size:14px; font-weight:600;">Ask me about today\'s brief &rarr;</a>'
        if CLAUDE_PROJECT_LINK else ""
    )
    footer = f"""
    <tr><td style="padding:30px 8px 36px 8px; border-top:1px solid {DIVIDER};">
      {project_link}
      <p style="margin:16px 0 0 0; font-family:{SANS}; font-size:12px; color:{TEXT_FAINT}; line-height:1.6;">Generated automatically &middot; Educational only, not financial advice.</p>
    </td></tr>"""

    body = "".join([
        header, intro_section, market_pulse, sector_sections,
        politics_section, watchlist_section, coming_up_section, footer,
    ])

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Market Brief</title>
</head>
<body style="margin:0; padding:0; background-color:{BG_PAGE};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{BG_PAGE};">
<tr><td align="center" style="padding:0 16px;">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="max-width:640px; width:100%;">
{body}
</table>
</td></tr>
</table>
</body>
</html>"""


def _plain_story(story: dict) -> str:
    sources = _source_names_plain(story.get("links", []))
    lines = [
        f"- {story.get('headline', '')}. {story.get('context', '')}",
        f"  Why it matters: {story.get('why_it_matters', '')}",
    ]
    if sources:
        lines.append(f"  Source: {sources}")
    return "\n".join(lines)


def render_plaintext(brief_data: dict) -> str:
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")
    lines = [f"MARKET BRIEF — {today}", "=" * 40, ""]

    top_headlines = []
    for sector in brief_data.get("sectors", []):
        stories = sector.get("stories", [])
        if stories:
            top_headlines.append(stories[0].get("headline", ""))
    if top_headlines:
        lines.append("Good morning. Here's what's moving in your sectors today:")
        for h in top_headlines:
            lines.append(f"- {h}")
        lines.append("")

    lines.append("MARKET PULSE")
    lines.append(brief_data.get("market_pulse", ""))
    lines.append("")

    for sector in brief_data.get("sectors", []):
        name = sector.get("name", "")
        lines.append(name.upper())
        lines.append("-" * len(name))
        stories = sector.get("stories", [])
        if stories:
            for s in stories:
                lines.append(_plain_story(s))
                lines.append("")
        else:
            lines.append("Nothing notable in the last 24 hours.")
            lines.append("")

    lines.append("POLITICS")
    lines.append("-" * 8)
    politics = brief_data.get("politics", [])
    if politics:
        for p in politics:
            sources = _source_names_plain(p.get("links", []))
            label = p.get("label", "")
            prefix = f"{label}: " if label else ""
            lines.append(f"- {prefix}{p.get('text', '')}")
            if sources:
                lines.append(f"  Source: {sources}")
            lines.append("")
    else:
        lines.append("Nothing notable in the last 24 hours.")
        lines.append("")

    lines.append("YOUR WATCHLIST")
    lines.append("-" * 14)
    watchlist = brief_data.get("watchlist", [])
    if watchlist:
        for w in watchlist:
            sources = _source_names_plain(w.get("links", []))
            lines.append(f"- {w.get('ticker', '')}: {w.get('note', '')}")
            if sources:
                lines.append(f"  Source: {sources}")
            lines.append("")
    else:
        lines.append("No notable watchlist moves in the last 24 hours.")
        lines.append("")

    lines.append("COMING UP")
    lines.append("-" * 9)
    coming_up = brief_data.get("coming_up", [])
    if coming_up:
        for c in coming_up:
            lines.append(f"- {c.get('date', '')}: {c.get('event', '')}")
    else:
        lines.append("No specific upcoming events found in today's sources.")
    lines.append("")

    lines.append("---")
    if CLAUDE_PROJECT_LINK:
        lines.append(f"Ask follow-up questions in your Claude Project: {CLAUDE_PROJECT_LINK}")
    lines.append("Generated automatically. Educational only, not financial advice.")

    return "\n".join(lines)
