from __future__ import annotations
import csv, json, sqlite3
from pathlib import Path

def inspect_dataset(dataset_dir: str | Path, output: str | Path = "schema_report.json") -> dict:
    root = Path(dataset_dir)
    report = {"dataset_dir": str(root), "csv_files": {}, "sqlite_databases": {}}
    for path in sorted(root.glob("*.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            sample = next(reader, None)
            report["csv_files"][path.name] = {
                "columns": reader.fieldnames or [],
                "sample_row": sample,
            }
    for path in sorted(root.rglob("*.sqlite")):
        db = {"tables": {}}
        try:
            con = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
            tables = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )]
            for table in tables:
                safe = table.replace('"', '""')
                cols = con.execute(f'PRAGMA table_info("{safe}")').fetchall()
                count = con.execute(f'SELECT COUNT(*) FROM "{safe}"').fetchone()[0]
                rows = con.execute(f'SELECT * FROM "{safe}" LIMIT 3').fetchall()
                names = [c[1] for c in cols]
                db["tables"][table] = {
                    "columns": [{"name": c[1], "type": c[2]} for c in cols],
                    "row_count": count,
                    "sample_rows": [dict(zip(names, row)) for row in rows],
                }
            con.close()
        except Exception as exc:
            db["error"] = str(exc)
        report["sqlite_databases"][str(path.relative_to(root))] = db
    out = Path(output)
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report
