"""
Turns the structured brief data (a Python dict from build_brief.py) into:
  - a designed HTML email (render_html)
  - a clean plain-text fallback (render_plaintext)

All design decisions (colors, emoji, layout) live here in code, not in the
Claude prompt, so the look is identical every day regardless of content.
"""

import sys
from datetime import datetime, timezone
from urllib.parse import urlparse

sys.path.insert(0, "config")
from settings import CLAUDE_PROJECT_LINK

# --- Design tokens (the ONE accent color + supporting neutrals) ---
ACCENT = "#1D4ED8"          # deep blue
ACCENT_LIGHT_BG = "#EFF4FF"  # tint of accent, for boxed sections
TEXT_DARK = "#111827"
TEXT_BODY = "#374151"
TEXT_MUTED = "#6B7280"
TEXT_FAINT = "#9CA3AF"
BG_OUTER = "#F3F4F6"
BG_CARD = "#FFFFFF"
DIVIDER = "#E5E7EB"          # neutral line separating sections

# Padding used at the top of every divided section - generous, per feedback
# that sections needed more breathing room.
SECTION_PAD = "32px 24px 8px 24px"
SECTION_BORDER = f"border-top:1px solid {DIVIDER};"

SECTOR_EMOJI = {
    "Tech & AI": "\U0001F4BB",           # 💻
    "Energy & Renewables": "\U0001F50B", # 🔋
    "Finance & Banking": "\U0001F3E6",   # 🏦
}
DEFAULT_SECTOR_EMOJI = "\U0001F4CC"      # 📌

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
            f'<a href="{url}" style="color:{ACCENT}; text-decoration:none; '
            f'font-weight:600;">{name}</a>'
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


def _story_card_html(story: dict) -> str:
    sources = _source_links_html(story.get("links", []))
    source_line = (
        f'<p style="margin:8px 0 0 0; font-size:12px;">{sources}</p>' if sources else ""
    )
    return f"""
    <li style="margin:0 0 26px 0; padding-left:2px;">
      <p style="margin:0 0 6px 0; font-weight:700; font-size:16px; color:{TEXT_DARK}; line-height:1.5;">{story.get('headline', '')}</p>
      <p style="margin:0 0 6px 0; font-size:15px; color:{TEXT_BODY}; line-height:1.6;">{story.get('context', '')}</p>
      <p style="margin:0; font-size:14px; font-style:italic; color:{TEXT_MUTED}; line-height:1.5;">Why it matters: {story.get('why_it_matters', '')}</p>
      {source_line}
    </li>"""


def _sector_section_html(sector: dict) -> str:
    name = sector.get("name", "")
    emoji = SECTOR_EMOJI.get(name, DEFAULT_SECTOR_EMOJI)
    stories = sector.get("stories", [])
    if stories:
        items = "".join(_story_card_html(s) for s in stories)
        body = f'<ul style="margin:0; padding:0 0 0 20px; list-style-type:disc;">{items}</ul>'
    else:
        body = f'<p style="margin:0 0 10px 0; font-size:14px; color:{TEXT_MUTED};">Nothing notable in the last 24 hours.</p>'
    return f"""
    <tr><td style="padding:{SECTION_PAD}; {SECTION_BORDER}">
      <h2 style="margin:0 0 16px 0; font-size:18px; color:{ACCENT}; font-weight:700;">{emoji} {name}</h2>
      {body}
    </td></tr>"""


def _politics_html(politics: list[dict]) -> str:
    if not politics:
        body = f'<p style="margin:0; font-size:14px; color:{TEXT_MUTED};">Nothing notable in the last 24 hours.</p>'
    else:
        items = []
        for p in politics:
            sources = _source_links_html(p.get("links", []))
            source_line = f'<p style="margin:6px 0 0 0; font-size:12px;">{sources}</p>' if sources else ""
            items.append(
                f'<li style="margin:0 0 18px 0;">'
                f'<p style="margin:0; font-size:15px; color:{TEXT_BODY}; line-height:1.6;">{p.get("text", "")}</p>'
                f'{source_line}</li>'
            )
        body = f'<ul style="margin:0; padding:0 0 0 20px; list-style-type:disc;">{"".join(items)}</ul>'
    return f"""
    <tr><td style="padding:{SECTION_PAD}; {SECTION_BORDER}">
      <h2 style="margin:0 0 16px 0; font-size:18px; color:{ACCENT}; font-weight:700;">\U0001F30D Politics</h2>
      {body}
    </td></tr>"""


def _watchlist_html(watchlist: list[dict]) -> str:
    if not watchlist:
        body = f'<p style="margin:0; font-size:14px; color:{TEXT_MUTED};">No notable watchlist moves in the last 24 hours.</p>'
    else:
        rows = []
        for w in watchlist:
            sources = _source_links_html(w.get("links", []))
            source_html = f'<div style="margin-top:6px; font-size:11px;">{sources}</div>' if sources else ""
            rows.append(f"""
            <tr>
              <td style="padding:12px 10px; font-size:14px; font-weight:700; color:{TEXT_DARK}; vertical-align:top; border-bottom:1px solid {DIVIDER}; white-space:nowrap;">{w.get('ticker', '')}</td>
              <td style="padding:12px 10px; font-size:14px; color:{TEXT_BODY}; vertical-align:top; border-bottom:1px solid {DIVIDER}; line-height:1.55;">{w.get('note', '')}{source_html}</td>
            </tr>""")
        body = f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
          <tr>
            <th align="left" style="padding:8px 10px; font-size:11px; letter-spacing:0.04em; text-transform:uppercase; color:{ACCENT}; background-color:{ACCENT_LIGHT_BG}; border-bottom:2px solid {ACCENT};">Ticker</th>
            <th align="left" style="padding:8px 10px; font-size:11px; letter-spacing:0.04em; text-transform:uppercase; color:{ACCENT}; background-color:{ACCENT_LIGHT_BG}; border-bottom:2px solid {ACCENT};">Update</th>
          </tr>
          {"".join(rows)}
        </table>"""
    return f"""
    <tr><td style="padding:{SECTION_PAD}; {SECTION_BORDER}">
      <h2 style="margin:0 0 16px 0; font-size:18px; color:{ACCENT}; font-weight:700;">\U0001F4C8 Your watchlist:</h2>
      {body}
    </td></tr>"""


def _coming_up_html(coming_up: list[dict]) -> str:
    if not coming_up:
        body = f'<p style="margin:0; font-size:14px; color:{TEXT_MUTED};">No specific upcoming events found in today\'s sources.</p>'
    else:
        items = []
        for c in coming_up:
            link = c.get("link")
            event_text = c.get("event", "")
            if link:
                event_html = f'<a href="{link}" style="color:{ACCENT}; text-decoration:none;">{event_text}</a>'
            else:
                event_html = event_text
            items.append(
                f'<li style="margin:0 0 10px 0;"><strong style="color:{TEXT_DARK};">{c.get("date", "")}</strong> &mdash; {event_html}</li>'
            )
        body = f'<ul style="margin:0; padding-left:18px; color:{TEXT_BODY}; font-size:14px; line-height:1.7;">{"".join(items)}</ul>'
    return f"""
    <tr><td style="padding:32px 24px 32px 24px; {SECTION_BORDER}">
      <div style="background-color:{ACCENT_LIGHT_BG}; border-radius:12px; padding:18px 20px;">
        <h2 style="margin:0 0 12px 0; font-size:13px; letter-spacing:0.04em; text-transform:uppercase; color:{ACCENT}; font-weight:700;">\U0001F4C5 Coming Up</h2>
        {body}
      </div>
    </td></tr>"""


def render_html(brief_data: dict) -> str:
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")

    header = f"""
    <tr><td style="padding:28px 24px 16px 24px; border-bottom:3px solid {ACCENT}; text-align:center;">
      <h1 style="margin:0; font-size:22px; color:{TEXT_DARK}; font-weight:800; letter-spacing:-0.01em;">Market Brief</h1>
      <p style="margin:6px 0 0 0; font-size:14px; color:{TEXT_MUTED};">{today}</p>
    </td></tr>"""

    market_pulse = f"""
    <tr><td style="padding:24px 24px 32px 24px;">
      <div style="background-color:{ACCENT_LIGHT_BG}; border-radius:12px; padding:18px 20px;">
        <h2 style="margin:0 0 8px 0; font-size:13px; letter-spacing:0.04em; text-transform:uppercase; color:{ACCENT}; font-weight:700;">Market Pulse</h2>
        <p style="margin:0; font-size:15px; color:{TEXT_DARK}; line-height:1.6;">{brief_data.get('market_pulse', '')}</p>
      </div>
    </td></tr>"""

    sector_sections = "".join(_sector_section_html(s) for s in brief_data.get("sectors", []))
    politics_section = _politics_html(brief_data.get("politics", []))
    watchlist_section = _watchlist_html(brief_data.get("watchlist", []))
    coming_up_section = _coming_up_html(brief_data.get("coming_up", []))

    project_button = (
        f'<a href="{CLAUDE_PROJECT_LINK}" style="display:inline-block; background-color:{ACCENT}; '
        f'color:#ffffff; text-decoration:none; font-weight:700; font-size:15px; padding:12px 26px; '
        f'border-radius:8px;">Ask me about today\'s brief &rarr;</a>'
        if CLAUDE_PROJECT_LINK else ""
    )
    footer = f"""
    <tr><td style="padding:32px 24px 32px 24px; text-align:center; {SECTION_BORDER}">
      {project_button}
      <p style="margin:18px 0 0 0; font-size:12px; color:{TEXT_FAINT};">Generated automatically &middot; Educational only, not financial advice.</p>
    </td></tr>"""

    body = "".join([
        header, market_pulse, sector_sections,
        politics_section, watchlist_section, coming_up_section, footer,
    ])

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Market Brief</title>
</head>
<body style="margin:0; padding:0; background-color:{BG_OUTER};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{BG_OUTER};">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px; width:100%; background-color:{BG_CARD}; border-radius:16px; overflow:hidden; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
{body}
</table>
</td></tr>
</table>
</body>
</html>"""


def _plain_story(story: dict) -> str:
    sources = _source_names_plain(story.get("links", []))
    lines = [
        f"- {story.get('headline', '')}",
        f"  {story.get('context', '')}",
        f"  Why it matters: {story.get('why_it_matters', '')}",
    ]
    if sources:
        lines.append(f"  Source: {sources}")
    return "\n".join(lines)


def render_plaintext(brief_data: dict) -> str:
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")
    lines = [f"MARKET BRIEF — {today}", "=" * 40, ""]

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
            lines.append(f"- {p.get('text', '')}")
            if sources:
                lines.append(f"  Source: {sources}")
            lines.append("")
    else:
        lines.append("Nothing notable in the last 24 hours.")
        lines.append("")

    lines.append("YOUR WATCHLIST:")
    lines.append("-" * 15)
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
