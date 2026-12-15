"""Independent output and source-constraint evaluator for CampaignIQ."""
from __future__ import annotations
import argparse, csv, json, sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path
from .request_intent import parse_request_intent

FIELDS = ["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json",
          "creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]

def rows_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def table(root, db, name):
    p=Path(root)/db
    if not p.exists(): return []
    con=sqlite3.connect(f"file:{p.resolve()}?mode=ro",uri=True)
    con.row_factory=sqlite3.Row
    try: return [dict(x) for x in con.execute(f'SELECT * FROM "{name}"')]
    finally: con.close()

def day(x):
    return date.fromisoformat(str(x)[:10]) if x else None

def evaluate(requests_path, output_path, dataset):
    requests=rows_csv(requests_path); outputs=rows_csv(output_path)
    scopes=table(dataset,"case_scopes.sqlite","case_scopes")
    ads=table(dataset,"ads.sqlite","ads")
    limits=table(dataset,"ad_limits.sqlite","ad_limits")
    scope_map={x["scope_id"]:x for x in scopes}
    ad_map={x["ad_id"]:x for x in ads}
    req_map={x["case_id"]:x for x in requests}
    out_map={x.get("case_id"):x for x in outputs}
    verdicts=[]
    for cid, req in req_map.items():
        errors=[]; row=out_map.get(cid)
        if row is None:
            verdicts.append((cid,"FAIL",["missing output row"])); continue
        if list(row.keys()) != FIELDS:
            errors.append("output columns/order do not match contract")
        parsed={}
        for key in FIELDS[1:7]:
            try:
                parsed[key]=json.loads(row.get(key) or "null")
                if key.endswith("_json") and not isinstance(parsed[key],list):
                    errors.append(f"{key} must be a JSON array")
            except Exception:
                parsed[key]=[]
                errors.append(f"{key} is invalid JSON")
        allocs=parsed.get("allocations_json",[])
        metrics=parsed.get("decision_metrics_json",[])
        intent=parse_request_intent(req)
        directives=intent["directives"]
        unsupported=[]
        for key in ("requires_visual_inspection","requires_peer_benchmark",
                    "requires_signed_booking_or_quote","no_partial_blocks",
                    "one_full_budget_alternative"):
            if directives.get(key): unsupported.append(key)
        if directives.get("requires_return_window") and not any(
            token in str(req.get("success_event") or "").lower()
            for token in ("retained","return_window","kept")
        ):
            unsupported.append("requires_return_window")
        if allocs and unsupported:
            errors.append("funded despite unsupported critical instructions: "+", ".join(unsupported))
        refs=parsed.get("evidence_refs_json",[])
        if not isinstance(refs,list): refs=[]
        try: budget=round(float(req["budget_usd"])*100)
        except Exception: budget=0; errors.append("invalid request budget")
        try: unalloc=round(float(row["unallocated_budget_usd"])*100)
        except Exception: unalloc=-1; errors.append("invalid unallocated budget")
        total=0; used_scope=defaultdict(int); used_ad=defaultdict(int)
        metric_index={(m.get("ad_variant_id"),(m.get("scope") or {}).get("scope_id")):m for m in metrics if isinstance(m,dict)}
        evidence_ids={r.get("source_id") for r in refs if isinstance(r,dict)}
        cutoff=day(req.get("as_of"))
        for a in allocs:
            try:
                ad=a["ad_variant_id"]; sid=a["scope"]["scope_id"]
                cents=round(float(a["allocation_usd"])*100)
            except Exception:
                errors.append("malformed allocation object"); continue
            total+=cents; used_scope[sid]+=cents; used_ad[(ad,sid)]+=cents
            scope=scope_map.get(sid); adrow=ad_map.get(ad)
            if not scope or scope.get("case_id")!=cid:
                errors.append(f"{ad}/{sid}: scope does not belong to this case")
            elif not scope.get("eligible"):
                errors.append(f"{ad}/{sid}: ineligible scope funded")
            if not adrow or adrow.get("ad_source")!="campaign" or adrow.get("campaign_id")!=req.get("campaign_id"):
                errors.append(f"{ad}: not a client campaign ad")
            m=metric_index.get((ad,sid))
            if not m:
                errors.append(f"{ad}/{sid}: no supporting decision metric")
            else:
                sec=m.get("secondary") or {}; pri=m.get("primary") or {}
                if sec.get("status")!="confirmed" or sec.get("meets_limit") is not True:
                    errors.append(f"{ad}/{sid}: secondary limit not confirmed/passing")
                if pri.get("status")!="confirmed" or pri.get("value") is None:
                    errors.append(f"{ad}/{sid}: primary metric not confirmed")
                minimum=intent.get("minimum_confirmed_outcomes")
                if minimum is not None and int(m.get("qualifying_outcomes") or 0)<minimum:
                    errors.append(f"{ad}/{sid}: below minimum confirmed outcomes ({minimum})")
            if scope:
                cap=round(float(scope.get("max_spend_usd") or 0)*100)
                if used_scope[sid]>cap: errors.append(f"{sid}: scope cap exceeded")
            if cutoff:
                valid=[x for x in limits if x.get("scope_id")==sid and x.get("ad_id")==ad
                       and day(x.get("effective_on")) and day(x["effective_on"])<=cutoff
                       and day(x.get("reported_on")) and day(x["reported_on"])<=cutoff]
                if valid:
                    valid.sort(key=lambda x:(str(x.get("effective_on")),str(x.get("reported_on"))),reverse=True)
                    cap=round(float(valid[0]["max_spend_usd"])*100)
                    if used_ad[(ad,sid)]>cap: errors.append(f"{ad}/{sid}: ad cap exceeded")
        if total+unalloc!=budget: errors.append("allocations + unallocated budget do not reconcile")
        if total>budget: errors.append("total allocation exceeds budget")
        if any(not isinstance(r,dict) or not isinstance(r.get("source_id"),str) or not r.get("source_id").strip()
               for r in refs):
            errors.append("evidence references contain malformed source IDs")
        if allocs and not refs: errors.append("funded plan has no evidence references")
        verdicts.append((cid,"FAIL" if errors else "PASS",errors))
    extra=sorted(set(out_map)-set(req_map))
    if extra: verdicts.append(("EXTRA_CASES","FAIL",[f"unexpected case IDs: {extra[:10]}"]))
    missing=sorted(set(req_map)-set(out_map))
    summary={"requests":len(requests),"output_rows":len(outputs),
             "pass":sum(v=="PASS" for _,v,_ in verdicts),
             "fail":sum(v=="FAIL" for _,v,_ in verdicts),
             "missing":len(missing),"extra":len(extra),"verdicts":verdicts}
    return summary

def write_report(result, report_path):
    lines=["# CampaignIQ independent evaluation","",
           f"- Requests: {result['requests']}",
           f"- Output rows: {result['output_rows']}",
           f"- PASS: {result['pass']}",
           f"- FAIL: {result['fail']}",
           f"- Missing: {result['missing']}",
           f"- Extra: {result['extra']}","","## Per-case verdicts","",
           "| case_id | verdict | findings |","|---|---|---|"]
    for cid,status,errors in result["verdicts"]:
        lines.append(f"| {cid} | {status} | {'; '.join(errors) if errors else 'Contract, arithmetic, eligibility and funded-placement guardrails passed.'} |")
    Path(report_path).parent.mkdir(parents=True,exist_ok=True)
    Path(report_path).write_text("\n".join(lines)+"\n",encoding="utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--requests",required=True); p.add_argument("--output",required=True)
    p.add_argument("--dataset",required=True); p.add_argument("--report",default="evaluation/evaluation.md")
    a=p.parse_args()
    result=evaluate(a.requests,a.output,a.dataset); write_report(result,a.report)
    print(json.dumps({k:v for k,v in result.items() if k!="verdicts"},indent=2))
    for cid,status,errors in result["verdicts"]:
        if status=="FAIL":
            print(f"FAIL {cid}: {'; '.join(errors)}")
            if sum(1 for _,s,_ in result["verdicts"] if s=="FAIL") > 25 and cid not in [x[0] for x in result["verdicts"][:25]]:
                continue

if __name__=="__main__": main()
