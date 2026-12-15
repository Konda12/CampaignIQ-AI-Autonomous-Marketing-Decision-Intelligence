"""Print official SQLite schema and representative rows for adapter development."""
import json
from pathlib import Path
from campaigniq.sqlite_catalog import inspect_database

for path in sorted(Path("dataset").glob("*.sqlite")):
    report = inspect_database(path, sample_rows=1)
    print("\n### " + path.name)
    for table in report["tables"]:
        cols = [c["name"] for c in table["columns"]]
        print(json.dumps({"table": table["name"], "rows": table["row_count"],
                          "columns": cols, "sample": table["sample_rows"][:1]},
                         ensure_ascii=False, default=str))
