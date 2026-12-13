# CampaignIQ AI — Marketing Decision Intelligence

Working implementation for HackerRank Orchestrate December 2026, "Are the Campaigns Working?"

## Status

**Foundation stage — not a final/competitive submission yet.** This repository includes public-dataset download and SQLite schema-inspection utilities, plus a conservative CSV generator. The generator intentionally leaves budgets unallocated because it does not yet reconcile briefs, eligible scopes, ad limits, delivery, outcome reports, secondary metrics, A/B tests and creative evidence. Do not submit its output as a completed solution.

## Quick start

Python 3.10+:

```bash
python download_dataset.py
python inspect_dataset.py --dataset dataset --output schema_report.json
python run.py --dataset dataset --output output.csv
```

The downloader retrieves the official challenge CSV, SQLite databases and campaign brief markdown files. If downloading is unavailable, place the official `dataset/` folder beside these scripts.

## Output

The first-pass runner writes one schema-valid row per request with all budget held unallocated. This verifies the CSV pipeline, not campaign decisions. Next: implement verified joins and cutoff-aware metric reconstruction from the schema report, then constrained optimization and case-level evaluation.

## Files

- `download_dataset.py` — downloads official public data.
- `inspect_dataset.py` — prints and saves CSV/SQLite schema and sample rows.
- `campaigniq/inspect.py` — reusable read-only SQLite inspection.
- `campaigniq/engine.py` — conservative first-pass CSV generator.
- `run.py` — command-line entry point.

Never commit API keys, credentials, virtual environments, downloaded challenge data, or private files.
