"""Official SQLite evidence adapter for CampaignIQ.

Explicit joins: case_id -> case_scopes -> delivery_report -> outcome/secondary/AB/video;
ad_id -> ads; (scope_id, ad_id) -> ad_limits. Reports are cutoff-aware and fail closed.
"""
from __future__ import annotations
import csv, json, sqlite3
from collections import defaultdict
from functools import lru_cache
from datetime import date
from pathlib import Path
from .metrics import cost_per_outcome, rate_percent
from .optimizer import allocate_budget
from .creative_evidence import build_comparisons, build_creative_recommendations, propose_followup_test
from .request_intent import parse_request_intent

@lru_cache(maxsize=None)
def _table(root, filename, table):
    path=Path(root)/filename
    if not path.exists(): raise FileNotFoundError(f"Missing official evidence database: {path}")
    con=sqlite3.connect(f"file:{path.resolve()}?mode=ro",uri=True); con.row_factory=sqlite3.Row
    try: return [dict(r) for r in con.execute(f'SELECT * FROM "{table}"')]
    finally: con.close()

def _day(value):
    return date.fromisoformat(str(value)[:10]) if value else None

def _visible(row, cutoff):
    published, settled=_day(row.get("reported_on")),_day(row.get("settles_on"))
    return published is not None and published<=cutoff and (settled is None or settled<=cutoff)

def _authority(row):
    d=(row.get("measurement_definition") or "").lower()
    score=0
    if "signed review replacing" in d: score+=100
    if "final unique qualifying" in d or "final attributed outcome" in d: score+=80
    if "signed" in d: score+=40
    if "dashboard" in d or "placeholder" in d or "rolling" in d: score-=100
    if "review still open" in d: score-=50
    return score

def _select_report(rows, cutoff):
    visible=[r for r in rows if _visible(r,cutoff)]
    if visible:
        visible.sort(key=lambda r:(_authority(r),str(r.get("reported_on") or "")),reverse=True)
        return visible[0],"confirmed"
    if any((_day(r.get("reported_on")) and _day(r["reported_on"])>cutoff) or
           (_day(r.get("settles_on")) and _day(r["settles_on"])>cutoff) for r in rows):
        return None,"pending"
    return None,"unavailable"

def _campaign_brief(root, campaign_id):
    """Retrieve the exact client brief by its declared Campaign ID."""
    folder=Path(root)/"campaign_briefs"
    if not folder.exists(): return None, None
    for path in sorted(folder.glob("*.md")):
        content=path.read_text(encoding="utf-8")
        if f"`{campaign_id}`" in content or f"`{campaign_id.lower()}`" in content:
            return path, content
    return None, None

def _load_requests(path):
    with Path(path).open("r",encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        required={"case_id","campaign_id","as_of","budget_usd","objective","success_event",
                  "secondary_metric","secondary_operator","secondary_limit_pct","question"}
        missing=required-set(reader.fieldnames or [])
        if missing: raise ValueError(f"Request CSV missing columns: {sorted(missing)}")
        return list(reader)

def build_plan(request, root):
    intent = parse_request_intent(request)
    cutoff=_day(request["as_of"])
    if cutoff is None: raise ValueError(f"Invalid as_of for {request['case_id']}")
    budget=round(float(request["budget_usd"]),2)
    case_id,campaign_id=request["case_id"],request["campaign_id"]
    scopes=[r for r in _table(root,"case_scopes.sqlite","case_scopes") if r["case_id"]==case_id]
    scope_by_id={r["scope_id"]:r for r in scopes}
    scope_ids=set(scope_by_id)
    deliveries=[r for r in _table(root,"delivery_report.sqlite","delivery_report")
                if r["scope_id"] in scope_ids and _day(r.get("delivery_date")) and _day(r["delivery_date"])<=cutoff]
    ads={r["ad_id"]:r for r in _table(root,"ads.sqlite","ads")}
    brief_path, brief_text = _campaign_brief(root, campaign_id)
    outcomes=_table(root,"outcome_reports.sqlite","outcome_reports")
    secondary=_table(root,"secondary_reports.sqlite","secondary_reports")
    limits=_table(root,"ad_limits.sqlite","ad_limits")
    ab_tests=_table(root,"ab_tests.sqlite","ab_tests")
    video_segments=_table(root,"video_segment_metrics.sqlite","video_segment_metrics")
    by_key=defaultdict(list)
    for d in deliveries:
        ad=ads.get(d["ad_id"])
        if ad and ad.get("ad_source")=="campaign" and ad.get("campaign_id")==campaign_id:
            by_key[(d["ad_id"],d["scope_id"])].append(d)

    metrics,evidence,candidates=[],[],[]
    if brief_path:
        heading=next((line.strip("# ").strip() for line in brief_text.splitlines()
                      if line.startswith("# ")), brief_path.stem)
        evidence.append({"source_id":f"campaign-brief:{brief_path.stem}",
                         "detail":f"Retrieved client campaign brief: {heading}."})
    for (ad_id,scope_id),group in sorted(by_key.items()):
        scope=scope_by_id[scope_id]
        spend=round(sum(float(d.get("spend_usd") or 0) for d in group),2)
        dids={d["delivery_id"] for d in group}
        matching=[r for r in outcomes if r["delivery_id"] in dids and
                  r.get("event")==request["success_event"] and r.get("stage")=="outcome"]
        outcome_count=0; outcome_refs=[]; outcome_states=[]
        for did in dids:
            selected,state=_select_report([r for r in matching if r["delivery_id"]==did],cutoff)
            outcome_states.append(state)
            if selected:
                outcome_count+=int(selected.get("count") or 0); outcome_refs.append(selected["report_id"])
        outcome_status=("confirmed" if outcome_refs and all(s=="confirmed" for s in outcome_states)
                        else "pending" if "pending" in outcome_states else "unavailable")

        metric_name=request.get("secondary_metric") or ""
        sec_rows=[r for r in secondary if r["delivery_id"] in dids and r.get("metric")==metric_name]
        numerator=denominator=0; sec_refs=[]; sec_states=[]
        for did in dids:
            selected,state=_select_report([r for r in sec_rows if r["delivery_id"]==did],cutoff)
            if selected and (selected.get("numerator") is None or selected.get("denominator") is None):
                selected,state=None,"pending"
            sec_states.append(state)
            if selected:
                numerator+=int(selected["numerator"]); denominator+=int(selected["denominator"])
                sec_refs.append(selected["report_id"])
        if sec_states and all(s=="confirmed" for s in sec_states) and denominator>0:
            sec_value=rate_percent(numerator,denominator); sec_status="confirmed"
        elif "pending" in sec_states:
            sec_value,sec_status=None,"pending"
        else: sec_value,sec_status=None,"unavailable"

        operator=request.get("secondary_operator") or "<="
        limit_value=float(request.get("secondary_limit_pct") or 0)
        if sec_status=="confirmed":
            meets=(sec_value<=limit_value if operator=="<=" else
                   sec_value>=limit_value if operator==">=" else False)
        else: meets=None

        objective=request.get("objective") or "cost_per_outcome"
        if objective=="cost_per_outcome":
            primary_value=cost_per_outcome(spend,outcome_count) if outcome_status=="confirmed" else None
            primary={"name":"cost_per_outcome","value":primary_value,"unit":"USD","status":outcome_status}
            metric_name_for_optimizer="cost_per_outcome"
        elif objective in ("max_confirmed_outcomes","maximize_outcomes"):
            primary_value=float(outcome_count) if outcome_status=="confirmed" else None
            primary={"name":"confirmed_outcomes","value":primary_value,"unit":"count","status":outcome_status}
            metric_name_for_optimizer="confirmed_outcomes"
        elif objective=="net_value":
            value=request.get("outcome_value_usd")
            incentive=float(request.get("incentive_cost_usd") or 0)
            signed_value = intent["signed_contribution_per_unit_usd_by_ad"].get(ad_id)
            if signed_value is not None and outcome_status=="confirmed":
                primary_value=round(signed_value*outcome_count-spend,2)
                primary_name="signed_net_contribution_usd"
                primary_unit="USD"
            elif value not in (None,"") and outcome_status=="confirmed" and spend>0:
                primary_value=((float(value)-incentive)*outcome_count-spend)/spend
                primary_name="net_contribution_per_dollar"
                primary_unit="ratio"
            else:
                primary_value=None
                primary_name="net_contribution_per_dollar"
                primary_unit="ratio"
            primary={"name":primary_name,"value":primary_value,"unit":primary_unit,
                     "status":"confirmed" if primary_value is not None else "unavailable"}
            metric_name_for_optimizer="net_value"
        else:
            primary_value=None
            primary={"name":objective,"value":None,"unit":"unknown","status":"unavailable"}
            metric_name_for_optimizer=objective

        valid_limits=[r for r in limits if r["scope_id"]==scope_id and r["ad_id"]==ad_id and
                      _day(r.get("effective_on")) and _day(r["effective_on"])<=cutoff and
                      _day(r.get("reported_on")) and _day(r["reported_on"])<=cutoff]
        valid_limits.sort(key=lambda r:(str(r.get("effective_on") or ""),str(r.get("reported_on") or "")),reverse=True)
        ad_cap=float(valid_limits[0]["max_spend_usd"]) if valid_limits else float(scope.get("max_spend_usd") or 0)
        scope_cap=float(scope.get("max_spend_usd") or 0)
        max_additional=max(0.0,min(ad_cap,scope_cap))
        minimum_outcomes=intent["minimum_confirmed_outcomes"]
        minimum_ok=(minimum_outcomes is None or
                    (outcome_status=="confirmed" and outcome_count>=minimum_outcomes))
        can_fund=(bool(scope.get("eligible")) and max_additional>0 and outcome_status=="confirmed"
                  and primary_value is not None and meets is True and minimum_ok)
        metrics.append({
            "ad_variant_id":ad_id,"scope":{"scope_id":scope_id},"spend_usd":spend,
            "qualifying_outcomes":outcome_count if outcome_status=="confirmed" else None,
            "primary":primary,
            "secondary":{"name":metric_name,"value":sec_value,"unit":"percent","status":sec_status,
                         "operator":operator,"limit":limit_value,"meets_limit":meets}})
        evidence.append({"source_id":scope_id,"detail":f"Scope eligibility and spend cap for {scope.get('region')}."})
        for d in group:
            evidence.append({"source_id":d["delivery_id"],"detail":f"Delivery for {ad_id} in {scope_id}; spend USD {float(d.get('spend_usd') or 0):.2f}."})
        for ref in outcome_refs: evidence.append({"source_id":ref,"detail":f"Qualifying {request['success_event']} report."})
        for ref in sec_refs: evidence.append({"source_id":ref,"detail":f"{metric_name} numerator/denominator report."})
        if valid_limits: evidence.append({"source_id":valid_limits[0]["limit_id"],"detail":"Latest ad-specific spend limit available at cutoff."})
        if can_fund:
            candidates.append({"ad_variant_id":ad_id,"scope_id":scope_id,"eligible":True,
                "secondary_meets_limit":True,"primary_value":primary_value,
                "metric_name":metric_name_for_optimizer,"max_additional_usd":max_additional,
                "scope_cap_usd":scope_cap,"ad_cap_usd":ad_cap,"campaign_id":campaign_id,"confidence":1.0})

    comparisons, comparison_evidence = build_comparisons(request, deliveries, outcomes, ab_tests)
    creative_recommendations, creative_evidence = build_creative_recommendations(
        request, deliveries, list(ads.values()), video_segments
    )
    evidence.extend(comparison_evidence)
    evidence.extend(creative_evidence)
    proposed_test=propose_followup_test(request,creative_recommendations)
    if proposed_test:
        comparisons.append(proposed_test)
        if proposed_test.get("source_id"):
            evidence.append({"source_id":proposed_test["source_id"],
                             "detail":"Observed video segment used to design the proposed opening test."})

    unresolved=[]
    directives=intent["directives"]
    if directives["requires_visual_inspection"]: unresolved.append("visual creative inspection is not connected to the scored planner")
    if directives["requires_peer_benchmark"]: unresolved.append("peer benchmark retrieval is not implemented")
    if directives["requires_signed_booking_or_quote"]: unresolved.append("signed booking/quote reconciliation is not implemented")
    if directives["no_partial_blocks"]: unresolved.append("whole-block booking constraints are not implemented")
    if directives["one_full_budget_alternative"]: unresolved.append("single full-budget alternative constraint is not implemented")
    success_event=str(request.get("success_event") or "").lower()
    if directives["requires_return_window"] and not any(token in success_event for token in ("retained","return_window","kept")):
        unresolved.append("product return-window reconciliation is not explicit in the qualifying event")
    if directives["requires_reference_delivery_reconciliation"]:
        visible_ids={d["delivery_id"] for d in deliveries}
        missing_refs=set(intent["referenced_delivery_ids"])-visible_ids
        if missing_refs: unresolved.append("referenced delivery evidence unavailable by cutoff: "+", ".join(sorted(missing_refs)))
    if unresolved: candidates=[]
    optimizer_objective=("maximize_outcomes" if request.get("objective")=="max_confirmed_outcomes"
                          else request.get("objective") or "cost_per_outcome")
    if intent["signed_contribution_per_unit_usd_by_ad"] and request.get("objective")=="net_value":
        optimizer_objective="net_value"
    allocations,unallocated=allocate_budget(candidates,budget,objective=optimizer_objective,increment_usd=1.0)
    active_directives = [name for name, enabled in intent["directives"].items() if enabled]
    rationale=(f"Evidence-first plan as of {request['as_of']}: funded placements require an eligible campaign scope, "
        "a settled qualifying-outcome report, a confirmed secondary metric that passes the stated limit, "
        "and available scope/ad capacity. Unsupported or pending placements receive no budget. "
        f"Request-specific instructions detected: {', '.join(active_directives) if active_directives else 'none'}. "
        f"{'Client brief: ' + brief_path.name + '. ' if brief_path else 'Client brief not found. '}"
        f"{'Budget held unallocated because: ' + '; '.join(unresolved) + '.' if unresolved else ''}")
    return {"case_id":case_id,"allocations_json":json.dumps(allocations,separators=(",",":")),
        "unallocated_budget_usd":f"{unallocated:.2f}",
        "decision_metrics_json":json.dumps(metrics,separators=(",",":")),
        "creative_recommendations_json":json.dumps(creative_recommendations,separators=(",",":")),
        "comparisons_json":json.dumps(comparisons,separators=(",",":")),
        "evidence_refs_json":json.dumps(evidence,separators=(",",":")),"rationale":rationale}

def run_official(dataset_dir="dataset",output="output.csv"):
    root=Path(dataset_dir); requests=_load_requests(root/"marketing_requests.csv")
    plans=[build_plan(r,root) for r in requests]
    trace_path=Path(output).with_name(Path(output).stem+".traces.jsonl")
    trace_path.parent.mkdir(parents=True,exist_ok=True)
    with trace_path.open("w",encoding="utf-8",newline="\\n") as trace_file:
        for request, plan in zip(requests,plans):
            intent=parse_request_intent(request)
            trace={
                "case_id":request["case_id"],
                "steps":[
                    {"tool":"retrieve_campaign_brief","status":"retrieved" if any(
                        str(x.get("source_id","")).startswith("campaign-brief:") for x in json.loads(plan["evidence_refs_json"])
                    ) else "not_found"},
                    {"tool":"query_performance","evidence_refs":json.loads(plan["evidence_refs_json"])},
                    {"tool":"inspect_creative_metrics","recommendations":json.loads(plan["creative_recommendations_json"])},
                    {"tool":"compare_results","comparisons":json.loads(plan["comparisons_json"])},
                    {"tool":"build_campaign_plan","allocations":json.loads(plan["allocations_json"]),
                     "unallocated_budget_usd":plan["unallocated_budget_usd"],"rationale":plan["rationale"]}
                ],
                "request_intent":intent
            }
            trace_file.write(json.dumps(trace,separators=(",",":"))+"\\n")
    fields=["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json",
            "creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]
    target=Path(output); target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader(); writer.writerows(plans)
    return {"requests_processed":len(plans),"output":str(target),"trace_output":str(trace_path),
            "funded_placements":sum(len(json.loads(p["allocations_json"])) for p in plans),
            "status":"EVIDENCE_ADAPTER_BASELINE",
            "warning":"Creative recommendations use reported segment metrics only; visual asset inspection and statistical significance testing are not claimed."}
