"""``today`` resolves to the last completed US session."""

from __future__ import annotations

from datetime import date, datetime, timezone

from ops.data import NEW_YORK, last_completed_session, resolve_as_of


def ny(*args) -> datetime:
    return datetime(*args, tzinfo=NEW_YORK)


def test_weekday_before_the_close_is_the_previous_session() -> None:
    assert last_completed_session(ny(2026, 12, 16, 14, 0)) == date(2026, 12, 15)


def test_weekday_after_the_close_settles_is_that_day() -> None:
    assert last_completed_session(ny(2026, 12, 16, 17, 0)) == date(2026, 12, 16)


def test_just_after_the_bell_is_not_settled_yet() -> None:
    assert last_completed_session(ny(2026, 12, 16, 16, 10)) == date(2026, 12, 15)


def test_weekend_is_friday() -> None:
    assert last_completed_session(ny(2026, 12, 19, 12, 0)) == date(2026, 12, 18)
    assert last_completed_session(ny(2026, 12, 20, 23, 0)) == date(2026, 12, 18)


def test_monday_morning_is_friday() -> None:
    assert last_completed_session(ny(2026, 12, 21, 9, 0)) == date(2026, 12, 18)


def test_utc_clock_is_judged_in_new_york() -> None:
    # 22:30 UTC on Wednesday is 17:30 in New York: Wednesday is done.
    assert last_completed_session(datetime(2026, 12, 16, 22, 30, tzinfo=timezone.utc)) == date(2026, 12, 16)
    # 03:00 UTC on Thursday is still Wednesday evening in New York.
    assert last_completed_session(datetime(2026, 12, 17, 3, 0, tzinfo=timezone.utc)) == date(2026, 12, 16)


def test_explicit_dates_pass_through() -> None:
    assert resolve_as_of("2026-10-01") == date(2026, 10, 1)
    assert resolve_as_of("today", now=ny(2026, 12, 19, 12, 0)) == date(2026, 12, 18)
