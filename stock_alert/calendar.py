from datetime import datetime
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def completed_session(now: datetime):
    """Return today's NYSE session date only after the scheduled close."""
    import pandas_market_calendars as mcal
    day = now.astimezone(NY).date()
    schedule = mcal.get_calendar("NYSE").schedule(start_date=day, end_date=day)
    if schedule.empty or now < schedule.iloc[0]["market_close"].to_pydatetime():
        return None
    return day
