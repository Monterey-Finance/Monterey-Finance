"""The daily job fails loudly when behind, and labels caught-up sessions."""

from __future__ import annotations

import json
from datetime import date

import pytest

from monterey import BookSpec
from monterey.ledger import Ledger
from monterey.sim import simulate
from monterey.tests.synthetic import make_data
from ops.fund import StaleBookError, check_fresh, record_replayed


def test_fresh_book_passes() -> None:
    check_fresh(date(2026, 12, 16), date(2026, 12, 16), date(2026, 12, 16))


def test_holiday_gap_is_allowed() -> None:
    # Thanksgiving: no bar on Thursday, job runs for Thursday.
    check_fresh(date(2026, 11, 25), date(2026, 11, 25), date(2026, 11, 26))


def test_stale_data_fails() -> None:
    with pytest.raises(StaleBookError, match="stale"):
        check_fresh(date(2026, 9, 30), date(2026, 9, 30), date(2026, 12, 16))


def test_book_behind_its_data_fails() -> None:
    with pytest.raises(StaleBookError, match="behind"):
        check_fresh(date(2026, 12, 14), date(2026, 12, 16), date(2026, 12, 16))


def test_no_prices_fails() -> None:
    with pytest.raises(StaleBookError):
        check_fresh(None, None, date(2026, 12, 16))


def test_caught_up_sessions_are_labelled_replayed(tmp_path) -> None:
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(id="test-book", signal={"params": {"min_holdings": 1, "keep_quantile": 1.0}})
    ledger = simulate(spec, make_data(), "2020-01-02", "2020-01-10")
    ledger.write(path=tmp_path)
    entry = record_replayed(ledger, before=date(2020, 1, 6), as_of=date(2020, 1, 10), reason="test")
    assert entry["start"] == "2020-01-07" and entry["end"] == "2020-01-09" and entry["sessions"] == 3
    stored = json.loads((tmp_path / "manifest.json").read_text())
    assert stored["replayed"][-1]["reason"] == "test"
    assert Ledger.read(tmp_path).manifest["replayed"][-1]["end"] == "2020-01-09"


def test_a_normal_day_records_nothing(tmp_path) -> None:
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(id="test-book", signal={"params": {"min_holdings": 1, "keep_quantile": 1.0}})
    ledger = simulate(spec, make_data(), "2020-01-02", "2020-01-10")
    ledger.write(path=tmp_path)
    assert record_replayed(ledger, before=date(2020, 1, 9), as_of=date(2020, 1, 10), reason="test") is None
