# SQLite + Amazon Nova integration

## SQLite evidence discovery
Run:
```bash
python download_dataset.py
python -m campaigniq.sqlite_catalog --dataset dataset --output schema_report.json --sample-rows 2
```
The inspector opens SQLite databases read-only and records tables, columns,
foreign keys, row counts and sample rows. Review this report before implementing
source-specific joins. Matching column names alone do not prove a valid join.

## Amazon Nova 2 Lite / Bedrock
Install dependencies and configure AWS credentials through an approved AWS
credential provider. Never commit keys.
```bash
pip install -r requirements.txt
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=us.amazon.nova-2-lite-v1:0
python analyze_creative.py path/to/creative.png --output creative_analysis.json
```
The model ID is configurable because Bedrock availability and inference profile
names vary by account and region. Enable the model in the selected AWS account.
The client uses Bedrock Converse for image interpretation and evidence-grounded
narrative summaries. Python remains authoritative for metrics, eligibility,
budget caps and allocation arithmetic.

## Current boundary
This adds reusable SQLite schema discovery and a bounded Nova client. It does
not yet implement official delivery/outcome/secondary-metric joins or wire Nova
into the 500-case runner. Those steps require review of the generated schema
report and mapping the actual source fields to the challenge definitions.
