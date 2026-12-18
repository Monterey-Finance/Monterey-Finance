"""The live spec the daily job trades."""

from __future__ import annotations

from ops.live_rules import live_spec


def test_live_spec_is_the_v2_baseline():
    spec = live_spec()
    assert spec.id == "fcf-sma-v2-baseline"
    assert spec.universe["pit"] is True
    assert spec.screen["sectors"] is True
    assert spec.accounting["dividends"] is True
    assert spec.accounting["cost_bps"] == 10.0
    assert spec.hash()
