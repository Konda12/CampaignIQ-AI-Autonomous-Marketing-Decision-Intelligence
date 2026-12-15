"""Print official challenge schemas, request fields, sample output and brief text."""
import csv
import json
from pathlib import Path
from campaigniq.sqlite_catalog import inspect_database

for path in sorted(Path("dataset").glob("*.sqlite")):
    report = inspect_database(path, sample_rows=3)
    print("\n### " + path.name)
    for table in report["tables"]:
        cols = [c["name"] for c in table["columns"]]
        print(json.dumps({"table": table["name"], "rows": table["row_count"],
                          "columns": cols, "samples": table["sample_rows"][:3]},
                         ensure_ascii=False, default=str))
for name in ["marketing_requests.csv", "sample_marketing_requests.csv", "sample_output.csv"]:
    path = Path("dataset") / name
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        print("\n### " + name)
        print(json.dumps({"columns": list(rows[0]) if rows else [], "row_count": len(rows),
                          "samples": rows[:2]}, ensure_ascii=False))
for path in sorted(Path("dataset/campaign_briefs").glob("*.md"))[:2]:
    print("\n### BRIEF " + path.name + "\n" + path.read_text(encoding="utf-8")[:3500])
