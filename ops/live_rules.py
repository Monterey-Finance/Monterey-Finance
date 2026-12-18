"""The live book: its YAML spec, plus any confirmed rules overlay."""

from __future__ import annotations

import json
from pathlib import Path

from monterey.spec import SECTIONS, BookSpec
from ops.paths import STATE

LIVE_BOOK = "fcf-sma-v2-baseline"


def live_spec(root: Path | None = None) -> BookSpec:
    """The traded book. An overlay in ``ops/state/rules_overlay.json`` is applied if present."""
    spec = BookSpec.load(LIVE_BOOK)
    overlay = _overlay(root)
    if not overlay:
        return spec
    return spec.replace(**overlay)


def _overlay(root: Path | None) -> dict:
    path = (root or STATE) / "rules_overlay.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    changes = dict(payload.get("changes") or {})
    return {key: value for key, value in changes.items() if key in SECTIONS}
