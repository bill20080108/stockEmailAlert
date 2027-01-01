import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
import tomllib

from stock_alert.calendar import completed_session
from stock_alert.models import Quote, Notifier, MarketDataProvider
from stock_alert.notifiers import EmailNotifier
from stock_alert.providers import build_provider

ROOT = Path(__file__).resolve().parent.parent


def format_report(day, quotes: list[Quote], source: str, limit: int) -> tuple[str, str]:
    subject = f"US Stock Top {limit} Gainers | {day.isoformat()}"
    lines = [f"Regular trading session: {day.isoformat()} (US Eastern Time)",
             f"Data source: {source}", ""]
    for i, q in enumerate(quotes, 1):
        lines.append(f"{i}. {q.symbol} | {q.name} | {q.exchange} | "
                     f"+{q.change_pct:.2f}% | ${q.price:.4f}")
    if len(quotes) < limit:
        lines.append(f"Only {len(quotes)} valid gainers returned.")
    lines += ["", "Ranking uses provider-reported regular-session change "
              "from the previous close, not after-hours change.",
              "Coverage is limited to the configured provider and exchanges."]
    return subject, "\n".join(lines)


def run(now, config: dict, provider: MarketDataProvider, notifier: Notifier, dry_run: bool) -> bool:
    day = completed_session(now)
    if day is None:
        print("No completed US market session today; skipping.")
        return False
    limit = int(config["limit"])
    quotes = provider.get_gainers(day, limit)
    if not quotes:
        raise RuntimeError("Provider returned no quotes; alert not sent")
    subject, body = format_report(day, quotes, provider.name, limit)
    if dry_run:
        if os.getenv("REDACT_REPORT") == "1":
            print(f"Dry run: {len(quotes)} current-session gainers found; email not sent.")
        else:
            print(subject)
            print(body)
    else:
        notifier.send(subject, body)
        print("Email sent.")
    return True


def main() -> None:
    p = argparse.ArgumentParser(description="Daily US stock gainers alert")
    p.add_argument("--dry-run", action="store_true", help="Print report without sending email")
    p.add_argument("--config", type=Path, default=ROOT / "config.toml")
    args = p.parse_args()
    with args.config.open("rb") as file:
        config = tomllib.load(file)["alert"]
    if not 1 <= int(config["limit"]) <= 100:
        raise ValueError("limit must be between 1 and 100")
    run(datetime.now(timezone.utc), config, build_provider(config["provider"], config["exchanges"]),
        EmailNotifier(), args.dry_run)


if __name__ == "__main__":
    main()
