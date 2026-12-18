"""The live brain and the construction rules it feeds, tested rule by rule on hand-made data."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date

import pandas as pd
import pytest

from monterey.layers.construction import apply_name_cap, build_weights
from monterey.layers.signals import Context, run_brain
from monterey.spec import BookSpec
from monterey.tests.synthetic import make_data

DAY = date(2024, 6, 28)


@dataclass
class _Data:
    """Just what a brain reads: the metrics snapshot in force and sector labels."""

    snapshot: pd.DataFrame
    sectors: dict = field(default_factory=dict)

    def metrics_on(self, as_of) -> pd.DataFrame:
        return self.snapshot.copy()


def _ctx(rows: list[dict], *, failed: set[str] = frozenset(), **params) -> Context:
    """Names N01, N02, … with the given FCF margins. Names in ``failed`` fail the screen layer."""
    snap = pd.DataFrame(
        [
            {
                "symbol": row["symbol"],
                "fcf": row.get("fcf", row.get("margin", 0.1) * 1e10),
                "total_revenue": row.get("revenue", 1e10),
                "market_cap": row.get("cap", 1e11),
                "total_debt": 0.0,
                "cash_and_equiv": 0.0,
            }
            for row in rows
        ]
    )
    screen = pd.DataFrame({"symbol": snap["symbol"], "is_compliant": ~snap["symbol"].isin(failed)})
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(id="brain-test", signal={"params": params})
    return Context(data=_Data(snap), spec=spec, as_of=DAY, screen=screen)


def _names(n: int) -> list[dict]:
    """N01 … Nnn with FCF margins of 1% … n%."""
    return [{"symbol": f"N{i:02d}", "margin": i / 100} for i in range(1, n + 1)]


def _picked(ctx: Context) -> list[str]:
    return list(run_brain(ctx)["symbol"])


def test_keeps_the_top_half_by_fcf_margin() -> None:
    picked = _picked(_ctx(_names(10), keep_quantile=0.5, min_holdings=2))
    assert picked == ["N10", "N09", "N08", "N07", "N06"]


def test_tops_up_to_min_holdings_with_the_next_best() -> None:
    picked = _picked(_ctx(_names(10), keep_quantile=0.5, min_holdings=7))
    assert picked == ["N10", "N09", "N08", "N07", "N06", "N05", "N04"]


def test_too_few_candidates_means_no_selection() -> None:
    assert run_brain(_ctx(_names(10), keep_quantile=0.5, min_holdings=20)).empty


def test_drops_negative_fcf_zero_revenue_and_missing_market_cap() -> None:
    rows = _names(4) + [
        {"symbol": "NEG", "fcf": -5e9},
        {"symbol": "ZERO_REV", "fcf": 5e9, "revenue": 0.0},
        {"symbol": "NO_CAP", "margin": 0.5, "cap": float("nan")},
    ]
    picked = _picked(_ctx(rows, keep_quantile=1.0, min_holdings=1))
    assert sorted(picked) == ["N01", "N02", "N03", "N04"]


def test_never_selects_a_name_the_screen_layer_failed() -> None:
    # BEST has the highest margin but fails the screen, for any reason (here one the brain knows nothing about).
    rows = _names(6) + [{"symbol": "BEST", "margin": 0.9}]
    picked = _picked(_ctx(rows, failed={"BEST"}, keep_quantile=1.0, min_holdings=1))
    assert "BEST" not in picked
    assert len(picked) == 6


def test_margin_floor_keeps_the_line_and_never_tops_up() -> None:
    picked = _picked(_ctx(_names(10), margin_floor=0.08, min_holdings=20))
    assert picked == ["N10", "N09", "N08"]
    assert run_brain(_ctx(_names(10), margin_floor=0.5)).empty


def test_output_is_ranked_by_score_with_the_required_columns() -> None:
    out = run_brain(_ctx(_names(5), keep_quantile=1.0, min_holdings=1))
    assert {"symbol", "score", "market_cap"} <= set(out.columns)
    assert list(out["score"]) == sorted(out["score"], reverse=True)
    assert out["score"].tolist() == pytest.approx([0.05, 0.04, 0.03, 0.02, 0.01])


def test_name_cap_holds_and_the_excess_moves_to_the_rest() -> None:
    weights = apply_name_cap(pd.Series({"A": 0.5, "B": 0.2, "C": 0.2, "D": 0.1}), 0.30)
    assert weights.sum() == pytest.approx(1.0)
    assert weights.max() <= 0.30 + 1e-12
    assert weights["B"] == pytest.approx(weights["C"])
    assert weights["B"] / weights["D"] == pytest.approx(2.0)


def test_both_share_classes_are_never_held() -> None:
    selected = pd.DataFrame(
        {"symbol": ["GOOGL", "GOOG", "MSFT"], "score": [0.3, 0.3, 0.2], "market_cap": [2e12, 1.9e12, 3e12]}
    )
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(id="share-class-test", construction={"name_cap": None})
    weights = build_weights(selected, spec)
    assert sorted(weights.index) == ["GOOG", "MSFT"]
    # The larger listing (GOOGL here) supplies the weight, booked under GOOG.
    assert weights["GOOG"] == pytest.approx(2e12 / 5e12)


def test_live_path_loads_no_legacy_code() -> None:
    code = (
        "import sys, monterey.sim, ops.fund\n"
        "bad = [m for m in sys.modules if m.startswith(('monterey.legacy', 'sleeves'))]\n"
        "print(','.join(bad))\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == ""


def test_research_brains_still_load_by_name() -> None:
    from monterey.layers import screen

    data = make_data(crash_on=None, breach=None)
    spec = BookSpec.load("fcf-sma-v2-baseline").replace(
        id="research-brain-test", signal={"brain": "fcf_layers", "params": {"min_holdings": 1, "keep_quantile": 1.0}}
    )
    day = pd.Timestamp("2020-03-31").date()
    out = run_brain(Context(data=data, spec=spec, as_of=day, screen=screen(data, day, spec)))
    assert set(out["symbol"]) == {"AAA", "BBB"}


def test_unknown_brain_is_an_error() -> None:
    ctx = _ctx(_names(3))
    ctx.spec = ctx.spec.replace(signal={"brain": "no_such_brain", "params": {}})
    with pytest.raises(KeyError, match="no_such_brain"):
        run_brain(ctx)
