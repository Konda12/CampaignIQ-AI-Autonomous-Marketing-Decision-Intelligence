"""Independent structural and quality audit for CampaignIQ challenge outputs.

This is a diagnostic tool, not HackerRank's official evaluator or a score predictor.
It checks the submitted CSV against the request budgets and flags suspiciously
empty decisions so a schema-valid hold-all file is not mistaken for a finished agent.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

FIELDS = [
    "case_id", "allocations_json", "unallocated_budget_usd",
    "decision_metrics_json", "creative_recommendations_json",
    "comparisons_json", "evidence_refs_json", "rationale",
]
ARRAY_COLUMNS = FIELDS[1:2] + FIELDS[3:7]


def audit(requests_path: str | Path, output_path: str | Path) -> dict:
    with Path(requests_path).open(encoding="utf-8-sig", newline="") as handle:
        requests_rows = list(csv.DictReader(handle))
    budgets = {row["case_id"]: float(row["budget_usd"]) for row in requests_rows}
    issues: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()
    empty_allocations = empty_metrics = empty_creatives = empty_comparisons = 0
    funded_cases = 0

    with Path(output_path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            issues.append(f"Header mismatch: expected {FIELDS}; got {reader.fieldnames}")
        for line, row in enumerate(reader, start=2):
            case_id = row.get("case_id", "")
            if case_id not in budgets:
                issues.append(f"Line {line}: unknown case_id {case_id!r}")
                continue
            if case_id in seen:
                issues.append(f"Line {line}: duplicate case_id {case_id!r}")
            seen.add(case_id)
            parsed = {}
            for column in ARRAY_COLUMNS:
                try:
                    value = json.loads(row.get(column, ""))
                    if not isinstance(value, list):
                        raise ValueError("expected JSON array")
                    parsed[column] = value
                except (TypeError, ValueError, json.JSONDecodeError) as exc:
                    issues.append(f"Line {line}: invalid {column}: {exc}")
                    parsed[column] = []

            allocations = parsed.get("allocations_json", [])
            empty_allocations += not bool(allocations)
            empty_metrics += not bool(parsed.get("decision_metrics_json", []))
            empty_creatives += not bool(parsed.get("creative_recommendations_json", []))
            empty_comparisons += not bool(parsed.get("comparisons_json", []))
            if allocations:
                funded_cases += 1
            try:
                unallocated = float(row["unallocated_budget_usd"])
                spent = sum(float(item["allocation_usd"]) for item in allocations)
                if spent < -0.000001 or unallocated < -0.000001:
                    issues.append(f"Line {line}: negative allocated or unallocated amount")
                if abs(spent + unallocated - budgets[case_id]) > 0.011:
                    issues.append(
                        f"Line {line}: budget mismatch (allocated={spent:.2f}, "
                        f"unallocated={unallocated:.2f}, budget={budgets[case_id]:.2f})"
                    )
            except (KeyError, TypeError, ValueError) as exc:
                issues.append(f"Line {line}: invalid money fields: {exc}")
            if not row.get("rationale", "").strip():
                issues.append(f"Line {line}: missing rationale")
            if not parsed.get("evidence_refs_json"):
                warnings.append(f"Line {line}: no evidence references")

    missing = set(budgets) - seen
    extra = seen - set(budgets)
    if missing:
        issues.append(f"Missing {len(missing)} request cases")
    if extra:
        issues.append(f"Unexpected {len(extra)} output cases")
    total = len(budgets)
    if total and empty_allocations == total:
        warnings.append("All cases have empty allocations: output may be a conservative scaffold, not a completed decision agent.")
    if total and empty_metrics == total:
        warnings.append("All cases have empty decision_metrics_json.")
    if total and empty_creatives == total:
        warnings.append("All cases have empty creative_recommendations_json.")
    if total and empty_comparisons == total:
        warnings.append("All cases have empty comparisons_json; include valid comparisons or justified test proposals where applicable.")

    return {
        "passed_structural_checks": not issues,
        "request_count": total,
        "output_count": len(seen),
        "funded_case_count": funded_cases,
        "empty_allocation_case_count": int(empty_allocations),
        "empty_metrics_case_count": int(empty_metrics),
        "empty_creative_case_count": int(empty_creatives),
        "empty_comparison_case_count": int(empty_comparisons),
        "issue_count": len(issues),
        "warning_count": len(warnings),
        "issues": issues,
        "warnings": warnings,
        "scope_note": "Structural and heuristic audit only; it does not validate source joins, metric truth, cutoff correctness, eligibility, caps, A/B validity, or official leaderboard scoring.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", default="dataset/marketing_requests.csv")
    parser.add_argument("--output", default="output.csv")
    parser.add_argument("--report", default="evaluation/submission_audit.json")
    args = parser.parse_args()
    result = audit(args.requests, args.output)
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed_structural_checks"] else 1)


if __name__ == "__main__":
    main()
