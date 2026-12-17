"""Universe layer: who is in the index on a date."""

from __future__ import annotations

import pandas as pd

from monterey.data import ResearchData
from monterey.spec import BookSpec


class MissingMembershipError(RuntimeError):
    """A point-in-time book was given data without index membership history."""


def require_membership(data: ResearchData, spec: BookSpec) -> bool:
    """The spec's ``pit`` flag, after checking the data can honour it.

    A ``pit: true`` book refuses to run without membership stints rather than
    silently trading today's list under its own hash.
    """
    pit = bool(spec.universe["pit"])
    if pit and not data.pit_available:
        raise MissingMembershipError(
            f"Book {spec.id} needs point-in-time index membership, but the data has no stints. "
            "Refresh the halalquant cache (membership history) before running."
        )
    return pit


def members(data: ResearchData, as_of, spec: BookSpec) -> pd.DataFrame:
    """Index members on ``as_of``, point-in-time or today's list as the spec says."""
    return data.universe(as_of, pit=require_membership(data, spec))
