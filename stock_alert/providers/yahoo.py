from datetime import date, datetime, timezone
from math import isfinite
from zoneinfo import ZoneInfo

from stock_alert.models import Quote

NY = ZoneInfo("America/New_York")


def parse_quote(raw: dict, session_date: date, exchanges: list[str]) -> Quote | None:
    """Normalize a Yahoo regular-session quote; reject stale or invalid rows."""
    try:
        when = datetime.fromtimestamp(float(raw["regularMarketTime"]), timezone.utc)
        if when.astimezone(NY).date() != session_date:
            return None
        if raw.get("quoteType") != "EQUITY" or raw.get("exchange") not in exchanges:
            return None
        if raw.get("currency") != "USD":
            return None
        pct = float(raw["regularMarketChangePercent"])
        price = float(raw["regularMarketPrice"])
        symbol = str(raw["symbol"]).strip()
        if not symbol or not isfinite(pct) or not isfinite(price) or pct <= 0 or price <= 0:
            return None
        return Quote(symbol, raw.get("longName") or raw.get("shortName") or symbol,
                     raw["exchange"], pct, price, "USD", when)
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return None


class YahooFinanceProvider:
    name = "Yahoo Finance (yfinance)"

    def __init__(self, exchanges: list[str]):
        self.exchanges = exchanges

    def get_gainers(self, session_date: date, limit: int) -> list[Quote]:
        import yfinance as yf
        # Avoid the built-in day_gainers preset, which may apply extra filters.
        query = yf.EquityQuery("and", [
            yf.EquityQuery("eq", ["region", "us"]),
            yf.EquityQuery("is-in", ["exchange", *self.exchanges]),
            yf.EquityQuery("gt", ["percentchange", 0]),
        ])
        accepted: dict[str, Quote] = {}
        offset = 0
        size = 100
        while True:
            data = yf.screen(query, offset=offset, size=size,
                             sortField="percentchange", sortAsc=False)
            rows = data.get("quotes")
            if not isinstance(rows, list):
                raise RuntimeError("Yahoo Finance did not return a valid quote list")
            for raw in rows:
                quote = parse_quote(raw, session_date, self.exchanges)
                if quote and quote.symbol not in accepted:
                    accepted[quote.symbol] = quote
            offset += len(rows)
            if len(accepted) >= limit or len(rows) < size:
                break
            if offset >= 1000:
                raise RuntimeError("Yahoo quote pagination safety limit reached")
        # Yahoo sorts the matching universe; also sort normalized rows locally.
        result = sorted(accepted.values(), key=lambda q: (-q.change_pct, q.symbol))
        if not result:
            raise RuntimeError("No valid current-session gainers returned; alert not sent")
        return result[:limit]
