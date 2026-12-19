"""The safety halt: stop the book when a marked session does not add up.

``daily_run`` checks every session it marked. A failed check sets the kill switch
in ``ops/state/account.json``, writes an audit event and raises, so the job fails
before anything is uploaded or committed. Only ``clear_halt`` lifts it.
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import pandas as pd

from ops.account import PaperAccount, load_account, save_account
from ops.audit import append_event

CASH_FLOOR = -1.0      # dollars; rounding can leave a few cents either way
NAV_TOLERANCE = 1.0    # dollars between NAV and cash + holdings


class SafetyHalt(RuntimeError):
    """The book is halted: a session failed a safety check, or the kill switch is already on."""


def check_session(nav_row: dict, positions: pd.DataFrame) -> str | None:
    """Why one marked session is unsafe, or ``None`` if it adds up.

    ``positions`` holds that session's rows of the ledger's positions table.
    """
    nav = _num(nav_row.get("nav"))
    cash = _num(nav_row.get("cash"))
    if nav is None or nav <= 0:
        return f"NAV is {nav_row.get('nav')}"
    if cash is None or cash < CASH_FLOOR:
        return f"cash is {nav_row.get('cash')}"
    held = positions[pd.to_numeric(positions.get("shares"), errors="coerce").fillna(0.0) != 0] if not positions.empty else positions
    if not held.empty:
        shares = pd.to_numeric(held["shares"], errors="coerce")
        if (shares < 0).any():
            return "negative shares in " + ", ".join(sorted(held.loc[shares < 0, "symbol"].astype(str)))
        price = pd.to_numeric(held["price"], errors="coerce")
        bad = held.loc[~(price > 0), "symbol"].astype(str)
        if not bad.empty:
            return "no price for held " + ", ".join(sorted(bad))
        value = float((shares * price).sum())
    else:
        value = 0.0
    gap = nav - (cash + value)
    if abs(gap) > NAV_TOLERANCE:
        return f"NAV {nav:,.2f} does not equal cash plus holdings {cash + value:,.2f}"
    return None


def check_ledger(nav: pd.DataFrame, positions: pd.DataFrame, after: date | None = None) -> tuple[date, str] | None:
    """The first session after ``after`` that fails ``check_session``, with the reason."""
    if nav.empty:
        return None
    days = pd.to_datetime(nav["date"]).dt.date
    by_day = {}
    if not positions.empty:
        pos_days = pd.to_datetime(positions["date"]).dt.date
        by_day = {d: frame for d, frame in positions.groupby(pos_days)}
    empty = positions.iloc[0:0] if not positions.empty else pd.DataFrame(columns=["symbol", "shares", "price"])
    for day, row in zip(days, nav.to_dict("records")):
        if after is not None and day <= after:
            continue
        reason = check_session(row, by_day.get(day, empty))
        if reason:
            return day, reason
    return None


def halt(reason: str, *, as_of: date | str, root: Path | None = None) -> PaperAccount:
    """Turn the kill switch on and record why."""
    account = load_account(root)
    account.halted = True
    account.halt_reason = str(reason)
    save_account(account, root)
    append_event("halted", actor="session", root=root, as_of=str(as_of), reason=str(reason))
    return account


def clear_halt(*, actor: str, reason: str, root: Path | None = None) -> PaperAccount:
    """Turn the kill switch off. Needs a person and a reason, and is audited."""
    who = str(actor or "").strip()
    why = str(reason or "").strip()
    if not who or not why:
        raise ValueError("actor and reason are required")
    account = load_account(root)
    if not account.halted:
        raise ValueError("the account is not halted")
    prior = account.halt_reason
    account.halted = False
    account.halt_reason = ""
    save_account(account, root)
    append_event("halt_cleared", actor=who, root=root, reason=why, prior_reason=prior)
    return account


def _num(value) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None
