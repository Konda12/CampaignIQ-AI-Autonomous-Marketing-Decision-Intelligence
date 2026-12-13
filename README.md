# CampaignIQ AI — Evidence-First Campaign Strategist

## What this project is
CampaignIQ is a Python baseline for HackerRank Orchestrate December 2026. It reads the **actual structured request fields** (`case_id`, `campaign_id`, `as_of`, `budget_usd`, `objective`, `success_event`, and secondary-metric constraints), discovers the challenge SQLite tables, retrieves records related to each case/campaign, and writes the exact eight-column output schema.

It is intentionally conservative: it does **not** invent funded ads, scopes, metric values, completed A/B findings, or creative claims. Until the source database joins and metric semantics have been verified, it leaves the budget unallocated. This makes it a runnable schema/evidence baseline, **not yet a competitive final scored solution**.

## Setup
Keep this folder beside the official `dataset/` directory, or run from the official repository root.

```bash
python -m pip install -r requirements.txt
python run.py --dataset ../dataset --output output.csv
```

From the official repository root, if this folder is named `CampaignIQ_AI_Submission`:
```bash
python -m pip install -r CampaignIQ_AI_Submission/requirements.txt
python CampaignIQ_AI_Submission/run.py --dataset dataset --output output.csv
```

## Architecture
- Evidence loader: discovers SQLite databases and tables without assuming table names or columns.
- Case retriever: associates records with `case_id` and `campaign_id` and conservatively filters common report dates after `as_of`.
- Decision shell: reads structured budget, objective, success event, and case constraints from the request row.
- Output writer: writes the required schema and JSON arrays in compact form.
- Evaluator: checks exact columns, row count, case coverage, valid JSON arrays, and budget reconciliation.

## Challenge-specific next implementation step
Inspect the actual schemas in `case_scopes.sqlite`, `delivery_report.sqlite`, `outcome_reports.sqlite`, `secondary_reports.sqlite`, `ad_limits.sqlite`, and `ab_tests.sqlite`. Implement explicit joins:
1. `case_id` → eligible `scope_id` records.
2. `scope_id` + `ad_id` → delivery records.
3. `delivery_id` → outcome and secondary reports available by `as_of`.
4. `ad_id` → catalog creative and media details.
5. comparison IDs/arms → completed A/B evidence.
Then compute objective-specific primary metrics, secondary guardrails, ad/scope limits, and budget allocation. Run the evaluator on all 500 requests and create one verdict per case.

## Important
Do not upload this baseline as a finished competitive answer without completing and testing those joins. The included evaluation report clearly identifies that limitation. The package does not include the private/official challenge dataset or any API credentials.
