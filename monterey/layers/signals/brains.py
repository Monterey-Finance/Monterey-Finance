"""The live brain: rank the names the screen layer passed by free cash flow margin.

A brain only chooses and ranks. It does not judge Halal status (the screen
layer does), weight names (construction does) or decide how much is invested
(the overlay does). Research brains from the papers are in ``research_brains.py``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from monterey.layers.signals.registry import Context, brain

OUTPUT = ["symbol", "score", "market_cap", "fcf_margin", "fcf_yield", "sector"]


def fcf_candidates(ctx: Context) -> pd.DataFrame:
    """Screen-passing names with positive free cash flow, a finite FCF margin and a market cap.

    ``fcf_margin`` is FCF ÷ revenue. ``fcf_yield`` is FCF ÷ (market cap + debt − cash).
    """
    snap = ctx.snapshot(compliant_only=True)
    if snap.empty:
        return pd.DataFrame(columns=OUTPUT)
    fcf = pd.to_numeric(snap["fcf"], errors="coerce")
    revenue = pd.to_numeric(snap["total_revenue"], errors="coerce")
    cap = pd.to_numeric(snap["market_cap"], errors="coerce")
    debt = pd.to_numeric(snap["total_debt"], errors="coerce").fillna(0.0)
    cash = pd.to_numeric(snap["cash_and_equiv"], errors="coerce").fillna(0.0)
    out = snap.assign(
        fcf=fcf,
        market_cap=cap,
        fcf_margin=fcf / revenue.replace(0, np.nan),
        fcf_yield=fcf / (cap + debt - cash).replace(0, np.nan),
    )
    usable = (out["fcf"] > 0) & np.isfinite(out["fcf_margin"]) & (out["market_cap"] > 0)
    return out.loc[usable]


@brain("fcf_quality")
def fcf_quality(
    ctx: Context,
    keep_quantile: float = 0.5,
    min_holdings: int = 20,
    margin_floor: float | None = None,
) -> pd.DataFrame:
    """Paper 01: the top ``keep_quantile`` of candidates by FCF margin.

    - Fewer than ``min_holdings`` candidates in total: return nothing, so the book holds cash.
    - Fewer than ``min_holdings`` above the cutoff: take the ``min_holdings`` best instead.
    - Paper 24: with ``margin_floor`` set, keep every candidate at or above that margin
      and never top up. An empty result is the whole book in cash.
    """
    pool = fcf_candidates(ctx)
    if margin_floor is not None:
        return _ranked(pool[pool["fcf_margin"] >= float(margin_floor)])
    if len(pool) < int(min_holdings):
        return _ranked(pool.iloc[0:0])
    cutoff = pool["fcf_margin"].quantile(1.0 - float(keep_quantile))
    picked = pool[pool["fcf_margin"] >= cutoff]
    if len(picked) < int(min_holdings):
        picked = pool.nlargest(int(min_holdings), "fcf_margin")
    return _ranked(picked)


def _ranked(picked: pd.DataFrame) -> pd.DataFrame:
    """Best margin first; equal margins in market-cap order."""
    out = picked.assign(score=picked["fcf_margin"])
    out = out.sort_values("market_cap", ascending=False).sort_values("score", ascending=False)
    return out.reindex(columns=OUTPUT)
