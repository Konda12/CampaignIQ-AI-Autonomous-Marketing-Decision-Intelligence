"""Deterministic, fail-closed constrained budget allocator.

All monetary arithmetic is performed in integer cents. Candidate rows must be
pre-validated by the evidence adapter; this module enforces allocation limits,
not source-data correctness.
"""
from __future__ import annotations

from collections import defaultdict
import math


def _cents(value, field):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a finite non-negative number")
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{field} must be a finite non-negative number")
    return int(round(number * 100))


def _score(candidate, objective):
    value = candidate.get("primary_value")
    if value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    if objective == "cost_per_outcome":
        base = 1.0 / value
    elif objective in ("net_value", "maximize_value"):
        base = value
    elif objective in ("maximize_outcomes", "max_confirmed_outcomes"):
        base = 1.0 / value if candidate.get("metric_name") == "cost_per_outcome" else value
    else:
        raise ValueError(f"Unsupported objective: {objective}")

    # Shrink uncertain estimates toward zero. The 1.0 default preserves
    # compatibility with existing normalized candidate producers; the official
    # evidence adapter should always provide an explicit confidence value.
    confidence = candidate.get("confidence", 1.0)
    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
        return None
    return base * confidence


def allocate_budget(candidates, budget_usd, objective="cost_per_outcome",
                    increment_usd=1.0, diminishing_returns=0.5):
    """Allocate budget in increments while enforcing every supplied cap.

    Required candidate fields: ad_variant_id, scope_id, eligible,
    secondary_meets_limit, primary_value, max_additional_usd.
    Optional caps: scope_cap_usd, ad_cap_usd, campaign_cap_usd.
    Optional confidence (0..1) shrinks the candidate score. A positive
    diminishing_returns value reduces a candidate's score as its capacity fills.
    """
    budget_cents = _cents(budget_usd, "budget_usd")
    step = max(1, _cents(increment_usd, "increment_usd"))
    if not math.isfinite(float(diminishing_returns)) or diminishing_returns < 0:
        raise ValueError("diminishing_returns must be finite and non-negative")

    pool = []
    seen = set()
    scope_caps, ad_caps, campaign_caps = {}, {}, {}
    for candidate in candidates:
        if not candidate.get("eligible") or candidate.get("secondary_meets_limit") is not True:
            continue
        ad = candidate.get("ad_variant_id")
        scope = candidate.get("scope_id")
        if not ad or not scope:
            continue
        key = (str(ad), str(scope))
        if key in seen:
            raise ValueError(f"Duplicate candidate key: {key}")
        seen.add(key)
        score = _score(candidate, objective)
        if score is None or score <= 0:
            continue
        cap = _cents(candidate.get("max_additional_usd", 0), "max_additional_usd")
        scope_cap = _cents(candidate.get("scope_cap_usd", cap / 100), "scope_cap_usd")
        ad_cap = _cents(candidate.get("ad_cap_usd", cap / 100), "ad_cap_usd")
        campaign = str(candidate.get("campaign_id", "__default__"))
        campaign_cap = _cents(candidate.get("campaign_cap_usd", budget_cents / 100),
                              "campaign_cap_usd")
        if cap <= 0:
            continue
        pool.append((candidate, key, str(ad), str(scope), campaign, score, cap))
        scope_caps[ str(scope) ] = min(scope_caps.get(str(scope), scope_cap), scope_cap)
        ad_caps[ str(ad) ] = min(ad_caps.get(str(ad), ad_cap), ad_cap)
        campaign_caps[campaign] = min(campaign_caps.get(campaign, campaign_cap), campaign_cap)

    allocations = defaultdict(int)
    scope_totals, ad_totals, campaign_totals = defaultdict(int), defaultdict(int), defaultdict(int)
    while budget_cents >= step:
        best = None
        for candidate, key, ad, scope, campaign, base_score, cap in pool:
            used = allocations[key]
            room = min(
                cap - used,
                scope_caps[scope] - scope_totals[scope],
                ad_caps[ad] - ad_totals[ad],
                campaign_caps[campaign] - campaign_totals[campaign],
                budget_cents,
            )
            if room < step:
                continue
            fill = used / cap if cap else 1.0
            score = base_score / (1.0 + diminishing_returns * fill)
            tie = (score, str(ad), str(scope))
            if best is None or tie > best[0]:
                best = (tie, key, ad, scope, campaign)
        if best is None:
            break
        _, key, ad, scope, campaign = best
        allocations[key] += step
        scope_totals[scope] += step
        ad_totals[ad] += step
        campaign_totals[campaign] += step
        budget_cents -= step

    result = [
        {"ad_variant_id": ad, "scope": {"scope_id": scope},
         "allocation_usd": cents / 100.0}
        for (ad, scope), cents in sorted(allocations.items()) if cents
    ]
    return result, budget_cents / 100.0
