"""Evidence-gated deterministic allocator for verified ad placements."""
from __future__ import annotations
from collections import defaultdict

def allocate_budget(candidates, budget_usd, objective="cost_per_outcome", increment_usd=1.0):
    """Allocate increments using optional per-increment marginal performance values.

    Required fields: ad_variant_id, scope_id, eligible, secondary_meets_limit,
    primary_value, max_additional_usd. Optional: scope_cap_usd, ad_cap_usd,
    marginal_primary_values (values in primary_value units, one per increment).
    Lower values win for cost_per_outcome; higher values win for value objectives.
    Missing evidence, failed/unknown guardrails, invalid metrics and caps are not funded.
    """
    budget_cents=max(0,int(round(float(budget_usd)*100)))
    step=max(1,int(round(float(increment_usd)*100)))
    if budget_cents == 0: return [], 0.0
    pool=[]; seen=set()
    for raw in candidates:
        c=dict(raw); ad=c.get("ad_variant_id"); scope=c.get("scope_id")
        if not ad or not scope: continue
        key=(str(ad),str(scope))
        if key in seen: raise ValueError(f"Duplicate candidate for ad/scope pair: {key}")
        seen.add(key)
        if c.get("eligible") is not True or c.get("secondary_meets_limit") is not True: continue
        try:
            primary=float(c["primary_value"])
            maximum=max(0,int(round(float(c["max_additional_usd"])*100)))
            scope_cap=max(0,int(round(float(c.get("scope_cap_usd",maximum/100))*100)))
            ad_cap=max(0,int(round(float(c.get("ad_cap_usd",maximum/100))*100)))
        except (KeyError,TypeError,ValueError,OverflowError): continue
        if not (0 < primary < float("inf")) or min(maximum,scope_cap,ad_cap)<=0: continue
        curve=c.get("marginal_primary_values")
        if curve is None: curve=[primary]
        if not isinstance(curve,(list,tuple)) or not curve: continue
        try: curve=[float(v) for v in curve]
        except (TypeError,ValueError,OverflowError): continue
        if any(not (0 < v < float("inf")) for v in curve): continue
        if objective=="cost_per_outcome" or (objective in ("maximize_outcomes","max_confirmed_outcomes") and c.get("metric_name")=="cost_per_outcome"):
            direction="lower"
        elif objective in ("net_value","maximize_value","maximize_outcomes","max_confirmed_outcomes"):
            direction="higher"
        else: continue
        pool.append({"key":key,"ad":str(ad),"scope":str(scope),"curve":curve,
                     "direction":direction,"cap":min(maximum,scope_cap,ad_cap),"raw":c})
    allocations=defaultdict(int); scope_totals=defaultdict(int); ad_totals=defaultdict(int)
    while budget_cents>=step:
        best=None
        for item in pool:
            key,ad,scope=item["key"],item["ad"],item["scope"]
            raw=item["raw"]
            scope_limit=int(round(float(raw.get("scope_cap_usd",item["cap"]/100))*100))
            ad_limit=int(round(float(raw.get("ad_cap_usd",item["cap"]/100))*100))
            room=min(item["cap"]-allocations[key],scope_limit-scope_totals[scope],ad_limit-ad_totals[ad])
            chunk=min(step,budget_cents,room)
            if chunk<=0: continue
            idx=allocations[key]//step
            value=item["curve"][min(idx,len(item["curve"])-1)]
            score=1.0/value if item["direction"]=="lower" else value
            if best is None or score>best[0]: best=(score,item,chunk)
        if best is None: break
        _,item,chunk=best; key,ad,scope=item["key"],item["ad"],item["scope"]
        allocations[key]+=chunk; ad_totals[ad]+=chunk; scope_totals[scope]+=chunk; budget_cents-=chunk
    result=[{"ad_variant_id":ad,"scope":{"scope_id":scope},"allocation_usd":round(cents/100,2)}
            for (ad,scope),cents in sorted(allocations.items()) if cents]
    return result,round(budget_cents/100,2)
