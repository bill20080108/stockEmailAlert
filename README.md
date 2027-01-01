# Daily US Stock Gainers Alert

A small Python application that sends the top five US equity gainers by email after the regular trading session.

## Behavior

- Runs Monday–Friday at 5:00 PM America/Chicago via GitHub Actions (daylight saving time aware).
- Uses the NYSE session calendar to skip holidays and checks for early closes.
- Queries Yahoo Finance through the unofficial open-source `yfinance` library (no API key required).
- Ranks stocks by regular-session percentage gain versus the previous close; after-hours gains are not used.
- By default includes NYSE, Nasdaq's three tiers, NYSE American, and Cboe BZX. OTC, funds, and ETFs are excluded by the configured equity/exchange screen. No minimum market cap, price, or volume filter.
- Rejects stale trading dates and invalid quotes. The list represents the configured provider's available coverage, not a guarantee of a complete US-market ranking.
- Sends email using SMTP over TLS. No credentials are stored in this repository.

## Architecture

```text
GitHub Actions (schedule)
  -> trading calendar
  -> MarketDataProvider (YahooFinanceProvider)
  -> normalized Quote records
  -> report formatter
  -> Notifier (EmailNotifier)
```

- `config.toml`: choose the source, number of gainers, and exchange universe.
- `stock_alert/models.py`: provider/notifier contracts and normalized quote type.
- `stock_alert/providers/yahoo.py`: Yahoo-specific implementation.
- `stock_alert/providers/__init__.py`: provider factory.
- `stock_alert/notifiers/email.py`: SMTP notifier.

To switch sources, create a new provider implementing `get_gainers(session_date, limit)` and returning normalized, current-session, descending-ranked positive gainers, register it in the factory, and change `provider` in the config. Keep vendor-specific symbols and API credentials in the adapter and environment variables; update exchange mapping if needed. The formatter, calendar, SMTP and scheduling code can remain unchanged.

## GitHub setup

Open this repository's **Settings → Secrets and variables → Actions**.

Create repository **variables**:

| Name | Gmail example |
| --- | --- |
| SMTP_HOST | smtp.gmail.com |
| SMTP_PORT | 465 |
| SMTP_SECURITY | ssl |

Create repository **secrets**:

| Name | Value |
| --- | --- |
| SMTP_USERNAME | Your sending email address |
| SMTP_PASSWORD | Provider-specific app password or SMTP credential, not your regular account password |
| EMAIL_TO | Destination email address |

For Gmail, if your account supports app passwords, enable 2-Step Verification and generate an app password in your Google Account. Other providers can use their SMTP host, port, and credential; for STARTTLS typically use port 587 and set SMTP_SECURITY=starttls. Never commit credentials.

Go to **Actions → Daily stock gainers email → Run workflow**. Leave send_email unchecked to validate the data fetch (only the number of quotes is logged; no email); check it when ready to send. On a market holiday, weekend or before the close the job skips even when manually triggered.

Scheduled runs attempt email delivery, so configure credentials first. GitHub Actions may be delayed or occasionally drop scheduled runs, especially at the top of the hour. On public repositories GitHub may disable scheduled workflows after 60 days without repository activity; re-enable the workflow if needed. Re-running a successful delivery may send a duplicate email.

## Local development

Python 3.12+

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m stock_alert --dry-run
```

To send locally, set the SMTP environment variables above and run `python -m stock_alert`. The calendar gate still applies.

## Data limitations

Yahoo Finance's API access through yfinance is unofficial and may change, be rate-limited, omit securities, or return delayed prices. It is intended for personal use; review Yahoo and vendor terms before distributing data or using commercially. The application sends data privately and does not persist quotes in the public GitHub repository, and GitHub dry-run logs show only the number of valid quotes, not the quote data. A successful unit test is not proof of live data availability. Verify the first market-day result and delivery.

References: [yfinance screening documentation](https://ranaroussi.github.io/yfinance/reference/api/yfinance.screen.html), [GitHub scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
