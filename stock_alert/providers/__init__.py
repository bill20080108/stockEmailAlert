from stock_alert.models import MarketDataProvider
from stock_alert.providers.yahoo import YahooFinanceProvider


def build_provider(name: str, exchanges: list[str]) -> MarketDataProvider:
    if name == "yahoo":
        return YahooFinanceProvider(exchanges)
    raise ValueError(f"Unknown market data provider: {name}")
