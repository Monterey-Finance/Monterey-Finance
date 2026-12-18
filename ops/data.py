"""Session dates and the halalquant data refresh for the daily job."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd


NEW_YORK = ZoneInfo("America/New_York")
# The close is 16:00 New York time; give the data vendors half an hour to settle.
SETTLED_AT = time(16, 30)


def last_completed_session(now: datetime | None = None) -> date:
    """The latest weekday whose US close has settled, judged in New York time.

    Holidays are not known here: a weekday with no SPY bar is skipped later,
    by the price data, as "not a market session".
    """
    clock = (now or datetime.now(NEW_YORK)).astimezone(NEW_YORK)
    day = clock.date()
    if clock.time() < SETTLED_AT:
        day -= timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def resolve_as_of(as_of: str | date | None, now: datetime | None = None) -> date:
    """A session date. ``today`` means the last completed session, never an open or future one."""
    if as_of is None or str(as_of).strip().lower() in {"", "today"}:
        return last_completed_session(now)
    return pd.Timestamp(as_of).date()


def refresh_facts(as_of: date | str | None = None) -> pd.DataFrame:
    import halalquant as hq

    return hq.refresh_dataset(as_of=resolve_as_of(as_of), cache=True, progress=True)
