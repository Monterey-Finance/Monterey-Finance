"""Operator tools kept beside the daily job: rules bumps, the audit log, health figures, the CLI."""

from __future__ import annotations

import pandas as pd
import pytest

from ops.audit import read_events
from ops.cli import main
from ops.health import health_report
from ops.live_rules import live_rules, live_spec
from ops.ruleset import confirm, propose, rules_for_run


def test_rules_bump_waits_for_confirm_and_rejects_other_sleeves(tmp_path):
    root = tmp_path / "state"
    with pytest.raises(ValueError, match="roic"):
        propose({"roic": 1}, actor="ada", reason="no", root=root)
    proposal = propose({"name_cap": 0.08}, actor="ada", reason="tighter cap", root=root)
    assert rules_for_run(root)[0].book.name_cap == 0.10
    confirm(proposal["id"], actor="ada", root=root)
    assert live_rules().book.name_cap == 0.10
    assert rules_for_run(root)[0].book.name_cap == 0.08
    assert live_spec(root).construction["name_cap"] == 0.08
    events = read_events(root, event_type="rules_version_bumped")
    assert events[0]["recorded_not_legal_signoff"] is True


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
