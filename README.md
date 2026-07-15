# Daily Market Brief

A free, automated system that emails you an AI-written market news brief every weekday morning, focused on the sectors and stock tickers **you** choose. No server to rent, no app to install — it runs entirely on GitHub's free infrastructure.

Built for people with **no coding experience**. Every step below is spelled out.

![status](https://img.shields.io/badge/cost-~$1--2%2Fmonth-brightgreen) ![status](https://img.shields.io/badge/setup%20time-~30%20min-blue)

---

## What you get

Every weekday morning, at a time you choose:

1. It gathers news headlines from free public RSS feeds (MarketWatch, Yahoo Finance, CNBC, TechCrunch, BBC, OilPrice, and any others you add)
2. It sends those headlines to Claude (Anthropic's AI), which writes a structured brief covering:
   - **Market Pulse** — a 2-3 sentence summary of the overall mood
   - **Your sectors** (e.g. Tech & AI, Energy, Finance) — a few bulleted stories each, with a "why it matters" line
   - **Politics** — a few short bullets on global politics
   - **Your watchlist** — a table of any notable moves on tickers you're tracking
   - **Coming up** — upcoming earnings, central bank decisions, etc. mentioned in the news
3. It emails you a clean, mobile-friendly HTML brief (with a plain-text fallback for any email client)

If a news source is down, it's skipped automatically — the brief still arrives. If the whole run fails for any reason, you get a short "brief failed today" email instead of silence, so you always know something happened.

**Example: what the email looks like** (screenshot placeholder — add your own after your first run)

---

## Architecture — how it works, and why this way

```
GitHub Actions (free, scheduled)
   |
   v
fetch_news.py  ---->  RSS feeds (public, free)
   |
   v
build_brief.py ---->  Claude API (Anthropic) -- returns structured JSON
   |
   v
render.py      ---->  turns JSON into a designed HTML + plain-text email
   |
   v
send_email.py  ---->  Gmail SMTP -- delivers to your inbox
```

**Why GitHub Actions and not something else?** This needs to run automatically, unattended, on a schedule — nobody has to be at a computer or have an app open. GitHub Actions gives every GitHub account a free scheduler + free compute (2,000 minutes/month on private repos, more on public ones) that can run arbitrary code on a cron schedule. No server to pay for or maintain.

**Could this be a "Claude Skill" instead?** No — Skills are reference instructions Claude reads *during a conversation* to know how to do something; they don't have their own scheduler or compute, and nothing runs unless someone is actively chatting with Claude. This project needs to fire on its own every weekday morning with nobody watching, which is a fundamentally different kind of thing (an autonomous scheduled job, not a conversational aid).

---

## What this costs

| Item | Cost |
|---|---|
| GitHub Actions | Free (uses ~1.5 min/weekday, ~30 min/month - way under the free tier) |
| RSS feeds | Free, public |
| Gmail SMTP | Free |
| Claude API | Pay-as-you-go, roughly **$0.06-0.09 per email** -> **~$1.50-2/month** for 21 weekday sends |

The only real cost is the Claude API, and it's small. You can watch actual spend at [console.anthropic.com](https://console.anthropic.com) under Billing.

---

## Setup guide (start to finish, ~30 minutes)

### Prerequisites

- A [GitHub account](https://github.com/join) (free)
- A Gmail address (any Gmail account works, including one you already have)
- A little comfort using Terminal (Mac/Linux) or Command Prompt/PowerShell (Windows) — copy-paste is all you need, no coding required
- Python 3.10 or newer installed. Check with `python3 --version`. If you don't have it, get it from [python.org](https://www.python.org/downloads/)

### Step 1 — Get your own copy of this repository

Click **"Use this template"** at the top of this repo's GitHub page (or fork it if you don't see that button). This gives you your own independent copy under your own account, with no connection back to this original.

Then clone it to your computer:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
```

### Step 2 — Set up a Python environment

This keeps this project's packages separate from anything else on your computer.

```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

You'll need to run `source venv/bin/activate` again any time you open a new terminal window to work on this project.

### Step 3 — Get a Claude API key

1. Go to [console.anthropic.com](https://console.anthropic.com) and sign up or sign in
2. Add a small amount of billing credit under **Settings -> Billing** (this is pay-as-you-go, not a subscription — a few dollars will last a long time given the ~$1.50-2/month usage)
3. Go to **Settings -> API Keys -> Create Key**
4. Copy the key (starts with `sk-ant-...`) — you'll only see it once

### Step 4 — Get a Gmail app password

This lets the script send email as you, without giving it your actual Gmail password.

1. Go to [myaccount.google.com/security](https://myaccount.google.com/security) and make sure **2-Step Verification** is turned on
2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Name it something like `market-brief` and click **Create**
4. Copy the 16-character password shown

### Step 5 — Create your local `.env` file

```bash
cp .env.example .env
```

Open `.env` in any text editor and fill in the three values you just collected:

```
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_USER=you@gmail.com
GMAIL_APP_PASSWORD=your16charpassword
```

Save the file. **This file is already excluded from git** (see `.gitignore`) — it will never be uploaded to GitHub.

### Step 6 — Customize your brief

Open `config/settings.py` and edit:

- `RECIPIENT_EMAIL` — your email address
- `SECTOR_KEYWORDS` — the topics you care about, and keywords used to match news to them
- `WATCHLIST` — the stock tickers you want to follow
- `RSS_FEEDS` — add or remove news sources if you like
- `CLAUDE_PROJECT_LINK` — optional; if you create a [Claude Project](https://claude.ai) and want a "discuss today's brief" button in the email, paste its shareable link here, otherwise leave it as `None`

### Step 7 — Test it locally

```bash
python3 run_daily_brief.py
```

You should get a real email within about a minute. If something's wrong, the error message will tell you what to fix (usually a typo in `.env` or `config/settings.py`).

### Step 8 — Push your customized version to GitHub

```bash
git add -A
git commit -m "My personal settings"
git push
```

### Step 9 — Add your secrets to GitHub

Your `.env` file stays local and private — GitHub Actions needs its own copy of these three values, stored as encrypted "Secrets":

1. On your repo's GitHub page, go to **Settings -> Secrets and variables -> Actions**
2. Click **New repository secret** three times, once each for:
   - `ANTHROPIC_API_KEY`
   - `GMAIL_USER`
   - `GMAIL_APP_PASSWORD`
3. Paste the same values you put in `.env`

### Step 10 — Turn on the schedule

By default, the workflow is already active and will run automatically at 06:30 UTC on weekdays (see `.github/workflows/daily-brief.yml`). To pick your own time:

- Edit the `cron: "30 6 * * 1-5"` line — the two numbers are `minute hour` **in UTC**
- Commit and push the change

To test it right now without waiting for the schedule:

1. Go to your repo's **Actions** tab
2. Click **Daily Market Brief** in the sidebar
3. Click **Run workflow**

You should get an email within a couple of minutes, sent entirely from GitHub's servers — your computer doesn't need to be on.

---

## Customizing further

| Want to... | Edit this |
|---|---|
| Change sectors or keywords | `config/settings.py` -> `SECTOR_KEYWORDS` |
| Change watchlist tickers | `config/settings.py` -> `WATCHLIST` |
| Add/remove news sources | `config/settings.py` -> `RSS_FEEDS` |
| Change send time | `.github/workflows/daily-brief.yml` -> the `cron:` line |
| Change email design/colors | `render.py` -> the constants near the top (`ACCENT`, etc.) |
| Change how Claude writes the brief | `build_brief.py` -> `build_system_prompt()` |
| Switch Claude models | `config/settings.py` -> `CLAUDE_MODEL` |

## Pausing or stopping

Go to your repo's **Actions** tab -> **Daily Market Brief** -> **"..."** menu -> **Disable workflow**. Re-enable the same way whenever you want it back.

## Checking logs

Every run (scheduled or manual) is recorded automatically under your repo's **Actions** tab — click any run to see exactly what happened, including full error details if something failed. Runs are kept for 90 days. If you run it locally, a log is also saved to `logs/run-<date>.log`.

## Adding live market data (optional)

By default, `ENABLE_MARKET_DATA = False` and the brief is written from news headlines alone, which works well on its own. If you want actual price data:

1. Sign up for a free key at [finnhub.io](https://finnhub.io)
2. Add `FINNHUB_API_KEY=...` to your `.env` and to your GitHub Secrets
3. Set `ENABLE_MARKET_DATA = True` in `config/settings.py`
4. You'll need to extend `build_brief.py` to fetch and include price data in the prompt — this isn't wired up yet in this template, so treat it as a starting point rather than a finished feature

## Troubleshooting

| Problem | Likely fix |
|---|---|
| "GMAIL_USER / GMAIL_APP_PASSWORD not set" | Check `.env` exists and has no typos; for GitHub Actions runs, check the repo Secrets are set |
| Email never arrives, no error | Check spam folder; confirm 2-Step Verification is on and you used an *app password*, not your real Gmail password |
| "Claude did not return valid JSON" | Rare - usually resolves on the next run. If persistent, check your Anthropic account has billing credit |
| Workflow doesn't run on schedule | Confirm the workflow is enabled (Actions tab); GitHub disables scheduled workflows automatically after 60 days of repo inactivity - push any small commit to reactivate |
| `ModuleNotFoundError` when running locally | Run `source venv/bin/activate` first, then `pip install -r requirements.txt` |

## License

MIT — see [LICENSE](LICENSE). Use, modify, and share freely.

## What's not included

A web dashboard for browsing past briefs and chatting about individual stories is a natural next step, but isn't part of this template — this repo focuses on the email pipeline running reliably first.
