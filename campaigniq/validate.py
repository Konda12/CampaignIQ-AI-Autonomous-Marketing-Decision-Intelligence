"""Submission CSV contract and budget-safety validator."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
FIELDS = ["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json",
          "creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]
ARRAY_COLUMNS = ["allocations_json","decision_metrics_json","creative_recommendations_json",
                 "comparisons_json","evidence_refs_json"]

def validate_output(requests_csv, output_csv):
    requests = {}
    with Path(requests_csv).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            requests[row["case_id"]] = float(row["budget_usd"])
    issues, seen = [], set()
    with Path(output_csv).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            issues.append(f"Header mismatch: expected {FIELDS}, got {reader.fieldnames}")
        for line, row in enumerate(reader, 2):
            case = row.get("case_id")
            if case not in requests: issues.append(f"Line {line}: unknown case_id {case}"); continue
            if case in seen: issues.append(f"Line {line}: duplicate case_id {case}")
            seen.add(case)
            parsed = {}
            for col in ARRAY_COLUMNS:
                try:
                    parsed[col] = json.loads(row[col])
                    if not isinstance(parsed[col], list): raise ValueError("not a JSON array")
                except Exception as exc: issues.append(f"Line {line}: invalid {col}: {exc}")
            try:
                unallocated = float(row["unallocated_budget_usd"])
                spent = sum(float(x["allocation_usd"]) for x in parsed.get("allocations_json", []))
                if spent < -1e-6 or unallocated < -1e-6: issues.append(f"Line {line}: negative money")
                if abs(spent + unallocated - requests[case]) > 0.011:
                    issues.append(f"Line {line}: budget mismatch; allocated={spent:.2f}, unallocated={unallocated:.2f}, budget={requests[case]:.2f}")
            except Exception as exc: issues.append(f"Line {line}: budget parse error: {exc}")
    missing = set(requests)-seen
    if missing: issues.append(f"Missing {len(missing)} cases: {sorted(missing)[:10]}")
    return {"passed": not issues, "request_count": len(requests), "output_count": len(seen),
            "issue_count": len(issues), "issues": issues}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--requests", default="dataset/marketing_requests.csv")
    p.add_argument("--output", default="output.csv")
    args=p.parse_args()
    result=validate_output(args.requests,args.output)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)

if __name__ == "__main__": main()
