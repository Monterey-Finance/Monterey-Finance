"""The safety halt stops the book when a marked session does not add up."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from monterey import BookSpec
from monterey.sim import simulate
from monterey.tests.synthetic import make_data
from ops import fund
from ops.account import PaperAccount, load_account, save_account
from ops.audit import read_events
from ops.safety import SafetyHalt, check_ledger, check_session, clear_halt, halt


def _ledger():
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(id="test-book", signal={"params": {"min_holdings": 1, "keep_quantile": 1.0}})
    return simulate(spec, make_data(), "2020-01-02", "2020-01-31")


def _held_day(ledger):
    """A session with holdings: its NAV row and position rows."""
    nav = ledger.nav[ledger.nav["n_positions"] > 0].iloc[-1].to_dict()
    pos = ledger.positions[pd.to_datetime(ledger.positions["date"]) == pd.Timestamp(nav["date"])]
    return nav, pos.copy()


def test_a_normal_book_passes_every_session() -> None:
    ledger = _ledger()
    assert (ledger.nav["n_positions"] > 0).any()
    assert check_ledger(ledger.nav, ledger.positions) is None


def test_negative_cash_halts() -> None:
    nav, pos = _held_day(_ledger())
    nav["cash"] = -50.0
    assert "cash" in check_session(nav, pos)


def test_bad_nav_halts() -> None:
    nav, pos = _held_day(_ledger())
    for value in (0.0, float("nan"), None):
        assert "NAV" in check_session({**nav, "nav": value}, pos)


def test_a_held_name_without_a_price_halts() -> None:
    nav, pos = _held_day(_ledger())
    held = pos.index[pos["shares"] > 0][0]
    pos.loc[held, "price"] = None
    assert "no price for held " + pos.loc[held, "symbol"] in check_session(nav, pos)


def test_holdings_that_do_not_add_up_to_nav_halt() -> None:
    nav, pos = _held_day(_ledger())
    held = pos.index[pos["shares"] > 0][0]
    pos.loc[held, "shares"] += 10
    assert "does not equal" in check_session(nav, pos)


def test_only_sessions_after_the_last_mark_are_checked() -> None:
    ledger = _ledger()
    nav = ledger.nav.copy()
    nav.loc[0, "cash"] = -50.0
    first = pd.Timestamp(nav["date"].iloc[0]).date()
    assert check_ledger(nav, ledger.positions)[0] == first
    assert check_ledger(nav, ledger.positions, after=first) is None


def test_halt_and_clear_are_audited(tmp_path) -> None:
    save_account(PaperAccount(), tmp_path)
    halt("cash is -50", as_of="2026-12-18", root=tmp_path)
    assert load_account(tmp_path).halted and load_account(tmp_path).halt_reason == "cash is -50"
    with pytest.raises(ValueError):
        clear_halt(actor="", reason="checked", root=tmp_path)
    clear_halt(actor="owner", reason="checked the ledger", root=tmp_path)
    assert not load_account(tmp_path).halted
    types = [e["type"] for e in read_events(tmp_path)]
    assert types == ["halted", "halt_cleared"]
    with pytest.raises(ValueError, match="not halted"):
        clear_halt(actor="owner", reason="again", root=tmp_path)


def test_the_daily_job_refuses_to_run_while_halted(monkeypatch) -> None:
    monkeypatch.setattr(fund, "load_account", lambda *a, **k: PaperAccount(halted=True, halt_reason="cash is -50"))
    monkeypatch.setattr("ops.data.resolve_as_of", lambda as_of: date(2026, 12, 18))
    monkeypatch.setattr("ops.data.refresh_facts", lambda *a, **k: pytest.fail("refreshed while halted"))
    with pytest.raises(SafetyHalt, match="cash is -50"):
        fund.daily_run("2026-12-18")
