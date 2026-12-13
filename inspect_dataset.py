import argparse, json
from campaigniq.inspect import inspect_dataset

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect official CampaignIQ CSV and SQLite data")
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--output", default="schema_report.json")
    args = parser.parse_args()
    report = inspect_dataset(args.dataset, args.output)
    print(json.dumps({
        "csv_files": list(report["csv_files"]),
        "databases": {
            name: {table: meta["row_count"] for table, meta in db.get("tables", {}).items()}
            for name, db in report["sqlite_databases"].items()
        },
        "saved_report": args.output,
    }, indent=2))
