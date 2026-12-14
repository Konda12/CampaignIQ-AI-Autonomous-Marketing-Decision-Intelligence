"""Read-only discovery and evidence inventory for official challenge SQLite files.

This module deliberately does not guess business joins. It records real table,
column, foreign-key and sample-value metadata for a source-specific adapter.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


def inspect_database(path: Path, sample_rows: int = 2) -> dict:
    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        tables = conn.execute(
            "SELECT name, type FROM sqlite_master "
            "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()
        result = {"database": path.name, "tables": []}
        for item in tables:
            name = item["name"]
            escaped = name.replace('"', '""')
            info = conn.execute(f'PRAGMA table_info("{escaped}")').fetchall()
            foreign_keys = conn.execute(f'PRAGMA foreign_key_list("{escaped}")').fetchall()
            count = conn.execute(f'SELECT COUNT(*) FROM "{escaped}"').fetchone()[0]
            samples = conn.execute(
                f'SELECT * FROM "{escaped}" LIMIT ?', (max(0, sample_rows),)
            ).fetchall()
            result["tables"].append({
                "name": name,
                "type": item["type"],
                "row_count": count,
                "columns": [
                    {"name": c["name"], "type": c["type"], "not_null": bool(c["notnull"]),
                     "primary_key_position": c["pk"]}
                    for c in info
                ],
                "foreign_keys": [dict(fk) for fk in foreign_keys],
                "sample_rows": [dict(row) for row in samples],
            })
        return result
    finally:
        conn.close()


def inspect_dataset(dataset_dir: str = "dataset", sample_rows: int = 2) -> dict:
    root = Path(dataset_dir)
    files = sorted(root.rglob("*.sqlite")) + sorted(root.rglob("*.db"))
    if not files:
        raise FileNotFoundError(f"No .sqlite or .db files found under {root.resolve()}")
    return {
        "dataset_dir": str(root.resolve()),
        "database_count": len(files),
        "databases": [inspect_database(p, sample_rows) for p in files],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--output", default="schema_report.json")
    parser.add_argument("--sample-rows", type=int, default=2)
    args = parser.parse_args()
    report = inspect_dataset(args.dataset, args.sample_rows)
    Path(args.output).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"Inspected {report['database_count']} SQLite database(s); wrote {args.output}")


if __name__ == "__main__":
    main()
