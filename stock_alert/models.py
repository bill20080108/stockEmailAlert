from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True)
class Quote:
    symbol: str
    name: str
    exchange: str
    change_pct: float
    price: float
    currency: str
    as_of: datetime


class MarketDataProvider(Protocol):
    @property
    def name(self) -> str: ...
    def get_gainers(self, session_date: date, limit: int) -> list[Quote]: ...


class Notifier(Protocol):
    def send(self, subject: str, body: str) -> None: ...
