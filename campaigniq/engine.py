from __future__ import annotations
import csv, json
from pathlib import Path

FIELDS = ["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json",
          "creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]

def run(dataset_dir="dataset", output="output.csv"):
    """Create a conservative, schema-valid first-pass file for every scored request.

    This intentionally makes no media allocations: the evidence tables must be
    joined and validated before any spend can be recommended. It is a safe
    scaffold, not a competitive final decision agent.
    """
    root=Path(dataset_dir)
    requests=root/"marketing_requests.csv"
    if not requests.exists():
        raise FileNotFoundError(f"Missing {requests}. Run: python download_dataset.py")
    rows=[]
    with requests.open("r",encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        required={"case_id","budget_usd","campaign_id","as_of","objective","success_event"}
        missing=required-set(reader.fieldnames or [])
        if missing: raise ValueError(f"Input is missing columns: {sorted(missing)}")
        for request in reader:
            try: budget=round(float(request["budget_usd"]),2)
            except (TypeError,ValueError): budget=0.0
            case_id=request["case_id"]
            rows.append({
                "case_id":case_id,
                "allocations_json":"[]",
                "unallocated_budget_usd":f"{budget:.2f}",
                "decision_metrics_json":"[]",
                "creative_recommendations_json":"[]",
                "comparisons_json":"[]",
                "evidence_refs_json":json.dumps([{
                    "source_id":case_id,
                    "detail":"Request brief only; no spend was authorized because delivery, outcome, eligibility and secondary-metric evidence has not yet been reconciled."
                }],separators=(",",":")),
                "rationale":"Conservative hold: the request defines the objective and budget, but this baseline has not yet verified eligible placements, settled qualifying outcomes, secondary-metric limits, and spend caps by the evidence cutoff. Keep the full budget unallocated until those checks pass."
            })
    if not rows: raise ValueError("No scored requests found.")
    out=Path(output); out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    return {"requests_processed":len(rows),"output":str(out),"status":"CONSERVATIVE_BASELINE_NOT_FINAL",
            "warning":"This is a schema-valid hold-allocation baseline, not the completed evidence-based solution."}
