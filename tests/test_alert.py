import unittest
from datetime import date, datetime, timezone
from unittest.mock import Mock, patch

from stock_alert.__main__ import run
from stock_alert.providers.yahoo import parse_quote

DAY = date(2026, 12, 30)
NOW = datetime(2026, 12, 30, 23, tzinfo=timezone.utc)
RAW = dict(symbol="TEST", longName="Test Co", quoteType="EQUITY", exchange="NMS",
           currency="USD", regularMarketTime=NOW.timestamp(),
           regularMarketChangePercent=12.34, regularMarketPrice=1.2345)


class AlertTests(unittest.TestCase):
    def test_normalization(self):
        q = parse_quote(RAW, DAY, ["NMS"])
        self.assertEqual(q.symbol, "TEST")
        self.assertEqual(q.change_pct, 12.34)

    def test_stale_wrong_exchange_negative_invalid(self):
        for raw in (dict(RAW, regularMarketTime=0), dict(RAW, exchange="PNK"),
                    dict(RAW, regularMarketChangePercent=-1), dict(RAW, regularMarketPrice=float("nan"))):
            self.assertIsNone(parse_quote(raw, DAY, ["NMS"]))

    @patch("stock_alert.__main__.completed_session", return_value=None)
    def test_market_closed(self, calendar):
        provider, notifier = Mock(), Mock()
        self.assertFalse(run(NOW, {"limit": 5}, provider, notifier, False))
        provider.get_gainers.assert_not_called()
        notifier.send.assert_not_called()

    @patch("stock_alert.__main__.completed_session", return_value=DAY)
    def test_dry_run_and_send(self, calendar):
        provider, notifier = Mock(), Mock()
        provider.name = "Test provider"
        provider.get_gainers.return_value = [parse_quote(RAW, DAY, ["NMS"])]
        run(NOW, {"limit": 5}, provider, notifier, True)
        notifier.send.assert_not_called()
        run(NOW, {"limit": 5}, provider, notifier, False)
        subject, body = notifier.send.call_args.args
        self.assertIn("2026-12-30", subject)
        self.assertIn("+12.34%", body)

    @patch("stock_alert.__main__.completed_session", return_value=DAY)
    def test_top_ten_report(self, calendar):
        provider, notifier = Mock(), Mock()
        provider.name = "Test provider"
        provider.get_gainers.return_value = [
            parse_quote(dict(RAW, symbol=f"TEST{i}", regularMarketChangePercent=20-i),
                        DAY, ["NMS"])
            for i in range(1, 11)
        ]
        self.assertTrue(run(NOW, {"limit": 10}, provider, notifier, False))
        provider.get_gainers.assert_called_once_with(DAY, 10)
        notifier.send.assert_called_once()
        subject, body = notifier.send.call_args.args
        self.assertIn("Top 10 Gainers", subject)
        self.assertIn("10. TEST10", body)
        self.assertNotIn("Only ", body)

    @patch("stock_alert.__main__.completed_session", return_value=DAY)
    def test_empty_result_fails(self, calendar):
        provider, notifier = Mock(), Mock()
        provider.get_gainers.return_value = []
        with self.assertRaises(RuntimeError):
            run(NOW, {"limit": 5}, provider, notifier, False)
        notifier.send.assert_not_called()

class CalendarTests(unittest.TestCase):
    def test_calendar_real_holiday_early_close_and_open(self):
        try:
            import pandas_market_calendars
        except ImportError:
            self.skipTest("Calendar dependency not installed")
        from stock_alert.calendar import completed_session
        self.assertIsNone(completed_session(datetime(2027, 1, 1, 23, tzinfo=timezone.utc)))
        self.assertIsNone(completed_session(datetime(2026, 12, 30, 15, tzinfo=timezone.utc)))
        self.assertEqual(completed_session(NOW), DAY)
        self.assertEqual(completed_session(datetime(2026, 11, 27, 19, tzinfo=timezone.utc)),
                         date(2026, 11, 27))

    def test_provider_sorts_and_deduplicates(self):
        import sys
        from stock_alert.providers.yahoo import YahooFinanceProvider
        yf = Mock()
        yf.screen.return_value = {"quotes": [
            dict(RAW, symbol="B", regularMarketChangePercent=15),
            dict(RAW, symbol="C", regularMarketChangePercent=20),
            dict(RAW, symbol="B", regularMarketChangePercent=15),
            dict(RAW, symbol="OLD", regularMarketTime=0)]}
        with patch.dict(sys.modules, {"yfinance": yf}):
            result = YahooFinanceProvider(["NMS"]).get_gainers(DAY, 2)
        self.assertEqual([q.symbol for q in result], ["C", "B"])
        self.assertEqual(yf.screen.call_args.kwargs["sortField"], "percentchange")
