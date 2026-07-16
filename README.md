# Daily Market Brief

If you want financial market news like an FT newsletter without an FT subscription, this project is for you. Every weekday morning it emails you an AI-written market brief covering your chosen sectors, in a clean editorial newsletter style. It also includes personalized ticker tracking for your own portfolio/watchlist, with live prices and a small chart of the day's moves, and gathers its news from a range of authentic public sources (MarketWatch, Yahoo Finance, CNBC, TechCrunch, BBC, OilPrice, and any others you add).

No coding experience needed. No server to rent — it runs free on GitHub Actions. Setup takes about 15-20 minutes.

## What you get, every weekday morning

- **Market Pulse** — a short lead paragraph on the overall mood, plus (optionally) a chart of today's % moves across your tracked tickers
- **Your sectors** — a few stories each, written in natural newspaper prose with a "why it matters" line
- **Politics** — quick-hit global politics bullets
- **Your watchlist** — a clean table of any notable moves on your tickers
- **Coming up** — earnings, central bank decisions, etc. mentioned in the news

If a news source is down, it's skipped automatically. If the whole run fails, you get a short "brief failed" email instead of silence.

---

## Setup

### You'll need

- A free [GitHub account](https://github.com/join)
- A Gmail address
- Python 3.10+ (`python3 --version` to check; get it from [python.org](https://www.python.org/downloads/) if not)

### 1. Get your own copy

Click **"Use this template"** on this repo's GitHub page. This gives you your own independent copy under your own account, with no connection back to this original. Then clone it:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get two free API keys

**Claude (Anthropic)** — writes the brief:
1. Sign up at [console.anthropic.com](https://console.anthropic.com)
2. Add a small amount of billing credit (pay-as-you-go; this costs ~$1.50-2/month)
3. Settings → API Keys → Create Key → copy it

**Gmail app password** — sends the email:
1. Turn on 2-Step Verification at [myaccount.google.com/security](https://myaccount.google.com/security)
2. Create a password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Copy the 16-character password

### 3. Configure locally

```bash
cp .env.example .env
```

Open `.env` and fill in the three values:

```
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_USER=you@gmail.com
GMAIL_APP_PASSWORD=your16charpassword
```

Then open `config/settings.py` and edit `RECIPIENT_EMAIL`, `SECTOR_KEYWORDS`, and `WATCHLIST` to your own interests and tickers.

### 4. Test it

```bash
python3 run_daily_brief.py
```

You should get a real email within about a minute.

### 5. Deploy

```bash
git add -A
git commit -m "My settings"
git push
```

On GitHub: **Settings → Secrets and variables → Actions → New repository secret**, and add the same three values from your `.env` (`ANTHROPIC_API_KEY`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`).

That's it — the schedule in `.github/workflows/daily-brief.yml` is already active (06:30 UTC, weekdays). To test it right now instead of waiting: **Actions tab → Daily Market Brief → Run workflow**.

---

## Adding live prices + a chart (optional)

1. Get a free key at [finnhub.io](https://finnhub.io) — it's on your dashboard right after signup
2. Add `FINNHUB_API_KEY=...` to `.env` **and** as a GitHub Secret
3. Set `ENABLE_MARKET_DATA = True` in `config/settings.py`
4. Commit and push

Your brief will now include real prices and a bar chart of the day's % moves for your indices and watchlist. Note: Finnhub's free tier covers ordinary stock tickers but not raw index symbols (like `^GSPC`) — for indices or CFD-style symbols, point `data_symbol` at the nearest liquid ETF instead (the config file has an example: `SPY` tracks the S&P 500). Unsupported symbols are just skipped, not an error.

---

## Customizing

| Want to... | Edit this |
|---|---|
| Change sectors, keywords, or watchlist | `config/settings.py` |
| Change send time | `.github/workflows/daily-brief.yml` → the `cron:` line (UTC) |
| Change colors/fonts/layout | `render.py` → the constants near the top |
| Change how Claude writes the brief | `build_brief.py` → `build_system_prompt()` |
| Switch Claude models | `config/settings.py` → `CLAUDE_MODEL` |

**Pause it:** Actions tab → Daily Market Brief → "..." → Disable workflow.

**Check logs:** every run is recorded automatically under the Actions tab, kept 90 days.

---

## Cost

| Item | Cost |
|---|---|
| GitHub Actions | Free (~30 min/month used, way under the free tier) |
| RSS feeds + Gmail | Free |
| Claude API | ~$1.50-2/month for 21 weekday emails |
| Finnhub (optional) | Free tier |

## Troubleshooting

| Problem | Fix |
|---|---|
| "GMAIL_USER / GMAIL_APP_PASSWORD not set" | Check `.env` for typos; check GitHub Secrets for scheduled runs |
| Email never arrives | Check spam; confirm you used an *app password*, not your real Gmail password |
| Workflow doesn't run on schedule | Confirm it's enabled (Actions tab); GitHub disables schedules after 60 days of repo inactivity - push any commit to reactivate |
| `ModuleNotFoundError` locally | Run `source venv/bin/activate` then `pip install -r requirements.txt` |

## License

MIT — see [LICENSE](LICENSE). Use, modify, and share freely.
