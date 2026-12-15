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

# A concrete end-to-end case trace for join design.
import sqlite3
case_id = "case_01"
request_path = Path("dataset/sample_marketing_requests.csv")
with request_path.open(encoding="utf-8-sig", newline="") as handle:
    req = next(row for row in csv.DictReader(handle) if row["case_id"] == case_id)
print("\n### CASE TRACE " + case_id + " " + json.dumps(req))
def rows(db, sql, args=()):
    conn = sqlite3.connect(f"file:{Path('dataset') / db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()
scopes = rows("case_scopes.sqlite", "SELECT * FROM case_scopes WHERE case_id=?", (case_id,))
print("SCOPES " + json.dumps(scopes))
scope_ids = [r["scope_id"] for r in scopes]
if scope_ids:
    marks = ",".join("?" for _ in scope_ids)
    deliveries = rows("delivery_report.sqlite", f"SELECT * FROM delivery_report WHERE scope_id IN ({marks})", scope_ids)
    print("DELIVERIES " + json.dumps(deliveries))
    delivery_ids = [r["delivery_id"] for r in deliveries]
    ad_ids = sorted({r["ad_id"] for r in deliveries})
    if delivery_ids:
        dmarks = ",".join("?" for _ in delivery_ids)
        for db, table in [("outcome_reports.sqlite","outcome_reports"),("secondary_reports.sqlite","secondary_reports"),("video_segment_metrics.sqlite","video_segment_metrics")]:
            print(table.upper() + " " + json.dumps(rows(db, f"SELECT * FROM {table} WHERE delivery_id IN ({dmarks})", delivery_ids)))
    if ad_ids:
        amarks = ",".join("?" for _ in ad_ids)
        print("ADS " + json.dumps(rows("ads.sqlite", f"SELECT * FROM ads WHERE ad_id IN ({amarks})", ad_ids)))
        print("AD_LIMITS " + json.dumps(rows("ad_limits.sqlite", f"SELECT * FROM ad_limits WHERE scope_id IN ({marks}) AND ad_id IN ({amarks})", scope_ids + ad_ids)))
