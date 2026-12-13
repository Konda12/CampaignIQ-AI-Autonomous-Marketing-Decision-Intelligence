"""Deterministic constrained budget allocator over verified candidate placements."""
from __future__ import annotations
from collections import defaultdict

def allocate_budget(candidates, budget_usd, objective="cost_per_outcome", increment_usd=1.0):
    """Allocate in small increments to eligible, guardrail-passing candidates.

    Candidate contract:
      ad_variant_id, scope_id, eligible, secondary_meets_limit,
      primary_value (CPA for cost_per_outcome; value-per-dollar proxy for net_value),
      max_additional_usd, scope_cap_usd, ad_cap_usd.
    Missing/uncertain primary or secondary evidence is never funded.
    """
    budget_cents = max(0, int(round(float(budget_usd) * 100)))
    step = max(1, int(round(float(increment_usd) * 100)))
    pool = []
    for c in candidates:
        value = c.get("primary_value")
        if not c.get("eligible") or c.get("secondary_meets_limit") is not True:
            continue
        if value is None or float(value) <= 0:
            continue
        if objective == "cost_per_outcome":
            score = 1.0 / float(value)
        elif objective in ("net_value", "maximize_value"):
            score = float(value)
        elif objective in ("maximize_outcomes", "max_confirmed_outcomes"):
            score = 1.0 / float(value) if c.get("metric_name") == "cost_per_outcome" else float(value)
        else:
            score = 1.0 / float(value)
        max_cents = min(
            int(round(float(c.get("max_additional_usd", 0)) * 100)),
            int(round(float(c.get("scope_cap_usd", c.get("max_additional_usd", 0))) * 100)),
            int(round(float(c.get("ad_cap_usd", c.get("max_additional_usd", 0))) * 100)),
        )
        if max_cents > 0:
            pool.append((c, score, max_cents))
    allocations = defaultdict(int)
    scope_totals, ad_totals = defaultdict(int), defaultdict(int)
    while budget_cents >= step:
        best = None
        for c, score, cap in pool:
            key = (c["ad_variant_id"], c["scope_id"])
            ad, scope = c["ad_variant_id"], c["scope_id"]
            room = min(cap-allocations[key],
                       int(round(float(c.get("scope_cap_usd", 1e12))*100))-scope_totals[scope],
                       int(round(float(c.get("ad_cap_usd", 1e12))*100))-ad_totals[ad])
            if room < step: continue
            if best is None or score > best[0]:
                best = (score, key, ad, scope)
        if best is None: break
        _, key, ad, scope = best
        allocations[key] += step
        ad_totals[ad] += step
        scope_totals[scope] += step
        budget_cents -= step
    result = [
        {"ad_variant_id": ad, "scope": {"scope_id": scope},
         "allocation_usd": round(cents/100, 2)}
        for (ad, scope), cents in sorted(allocations.items()) if cents
    ]
    return result, round(budget_cents/100, 2)
