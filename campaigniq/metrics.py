"""Cutoff-aware metric reconstruction helpers.

The functions operate on normalized report rows. Source-specific column mapping
belongs in the data adapter so metric definitions remain explicit and testable.
"""
from __future__ import annotations
from datetime import date
from typing import Iterable

def as_date(value):
    if value in (None, ""): return None
    if isinstance(value, date): return value
    return date.fromisoformat(str(value)[:10])

def visible_by_cutoff(row: dict, as_of: str, published_key="published_at") -> bool:
    published = as_date(row.get(published_key))
    cutoff = as_date(as_of)
    return published is not None and cutoff is not None and published <= cutoff

def cost_per_outcome(spend: float, outcomes: float):
    if outcomes is None or outcomes <= 0: return None
    if spend is None or spend < 0: return None
    return round(float(spend) / float(outcomes), 4)

def rate_percent(numerator: float, denominator: float):
    if numerator is None or denominator is None or denominator <= 0: return None
    return round(100.0 * float(numerator) / float(denominator), 4)

def classify_report(rows: Iterable[dict], as_of: str, expected_key="expected_at",
                    published_key="published_at"):
    """Return only reports available by cutoff and flag still-pending reports."""
    visible, pending = [], []
    cutoff = as_date(as_of)
    for row in rows:
        pub = as_date(row.get(published_key))
        expected = as_date(row.get(expected_key))
        if pub is not None and cutoff is not None and pub <= cutoff:
            visible.append(row)
        elif expected is not None and cutoff is not None and expected > cutoff:
            pending.append(row)
    return visible, pending
