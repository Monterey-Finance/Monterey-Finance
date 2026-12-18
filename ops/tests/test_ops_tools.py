"""Operator tools kept beside the daily job: rules bumps, the audit log, health figures, the CLI."""

from __future__ import annotations

import pandas as pd
import pytest

from ops.audit import read_events
from ops.cli import main
from ops.health import health_report
from ops.account import PaperAccount, load_account, save_account
from ops.live_rules import live_spec
from ops.ruleset import confirm, propose


def test_rules_bump_waits_for_confirm_and_rejects_other_sleeves(tmp_path):
    root = tmp_path / "state"
    with pytest.raises(ValueError, match="roic"):
        propose({"roic": 1}, actor="ada", reason="no", root=root)
    proposal = propose({"name_cap": 0.08}, actor="ada", reason="tighter cap", root=root)
    assert live_spec(root).construction["name_cap"] == 0.10
    confirm(proposal["id"], actor="ada", root=root)
    assert live_spec().construction["name_cap"] == 0.10
    assert live_spec(root).construction["name_cap"] == 0.08
    events = read_events(root, event_type="rules_version_bumped")
    assert events[0]["recorded_not_legal_signoff"] is True
    assert events[0]["old"] == {"name_cap": 0.10}
    assert events[0]["new"] == {"name_cap": 0.08}


def test_older_account_files_still_load(tmp_path):
    path = tmp_path / "account.json"
    path.write_text(
        '{"cash": 5.0, "positions": {"AAA": 2}, "halted": true, "halt_reason": "by hand",'
        ' "venue": "alpaca", "fills": [{"symbol": "AAA"}], "contribution_months": ["2026-10"]}'
    )
    account = load_account(tmp_path)
    assert account.cash == 5.0 and account.positions == {"AAA": 2.0} and account.halted
    save_account(account, tmp_path)
    assert set(load_account(tmp_path).to_dict()) == set(PaperAccount().to_dict())


def test_health_stays_blank_until_the_series_is_long_enough():
    nav = pd.DataFrame({"as_of": pd.bdate_range("2026-01-01", periods=5), "nav": [100, 101, 99, 102, 100]})
    report = health_report(nav)
    assert report["n_sessions"] == 5
    assert report["sharpe"] is None
    assert report["max_drawdown"] is not None
    assert report["sessions_required"] == 20


def test_cli_lists_only_live_commands(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    text = capsys.readouterr().out
    for command in ("run", "replay", "audit", "rules", "health"):
        assert command in text
    for gone in ("schedule", "approve", "cancel", "cash", "contribute", "purify", "halt"):
        assert gone not in text


def test_account_mirror_clears_positions_when_the_book_goes_to_cash(tmp_path):
    from monterey.ledger import Ledger
    from monterey.spec import BookSpec
    from ops.fund import _sync_account

    save_account(PaperAccount(cash=10.0, positions={"AAA": 3.0}), tmp_path)
    ledger = Ledger(
        spec=BookSpec.load("fcf-sma-v2-baseline"),
        tables={},
        manifest={"state": {"cash": 12.0, "positions": {}, "pending": []}},
    )
    _sync_account(ledger, state_root=tmp_path)
    account = load_account(tmp_path)
    assert account.cash == 12.0
    assert account.positions == {}
