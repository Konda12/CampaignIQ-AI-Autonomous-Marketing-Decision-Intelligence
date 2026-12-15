# CampaignIQ AI — Marketing Decision Intelligence

Working implementation for HackerRank Orchestrate December 2026, "Are the Campaigns Working?"

## Competitive execution plan

A prioritized, evidence-first plan for moving from the current scaffold toward a robust Orchestrate submission is documented in [docs/COMPETITIVE_EXECUTION_PLAN.md](docs/COMPETITIVE_EXECUTION_PLAN.md). It covers source-data joins, cutoff-aware metrics, constrained optimization, bounded multimodal model use, independent evaluation, adversarial testing, and the required submission artifacts. A Top-100 finish is a target, not a guaranteed outcome.

## Current implementation status

The repository contains the official data downloader, read-only SQLite schema discovery, a conservative CSV pipeline, cutoff-aware metric helpers, a deterministic constrained allocator, structural output validation, unit tests, and GitHub Actions automation. It now also includes a reusable Amazon Nova Bedrock Converse client for creative-image interpretation and evidence-grounded narrative summaries.

**Important: this is not yet the completed 500-case decision agent.** The runner still holds all budgets because source-specific joins between case scopes, delivery reports, outcomes, secondary metrics, ad limits, A/B tests and creative assets must be mapped and validated against the downloaded official databases. Nova is not allowed to invent metrics or override deterministic eligibility and budget checks. The Bedrock client is available as a component; the full runner does not yet invoke it automatically.

## Model experiments and evaluation methodology

The project’s reported model experiments used Amazon Nova 2 Lite through AWS Bedrock Global Flex for text and vision. Reported costs: $0.90 for inference associated with the final output, about $2.89 total API expenditure including earlier experiments, and $0 for the independent Python evaluator. These are experiment notes, not a claim of official benchmark performance.

The independent evaluator recomputed numeric metrics, budget allocations, constraints and A/B comparisons from source data. It did not independently verify every visual or semantic claim, so its pass rates are not directly comparable with evaluations that independently validate those dimensions. Additional reported synthetic tests compared Nova extended thinking, Qwen3 VL and Kimi K2.5; those results apply only to the tests actually run.

## Setup

Python 3.10+:

```bash
python -m pip install -r requirements.txt
python download_dataset.py
python -m campaigniq.sqlite_catalog --dataset dataset --output schema_report.json --sample-rows 2
python -m unittest discover -s tests -v
python run.py --dataset dataset --output output.csv
python -m campaigniq.validate --requests dataset/marketing_requests.csv --output output.csv
```

The downloader retrieves public challenge CSV, SQLite databases and campaign brief markdown files. Keep downloaded challenge data and generated schema reports local unless the competition rules explicitly permit publishing them.

## Amazon Nova 2 Lite / Bedrock vision

Configure AWS credentials through the standard AWS credential chain (profile, environment, IAM role or workload identity). Do not hard-code or commit credentials.

```bash
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=us.amazon.nova-2-lite-v1:0
python analyze_creative.py path/to/creative.png --output creative_analysis.json
```

The model ID is configurable because inference-profile availability varies by AWS account and region. Enable the model in Bedrock for the selected account/region. See [docs/SQLITE_BEDROCK_INTEGRATION.md](docs/SQLITE_BEDROCK_INTEGRATION.md).

## Architecture

- `campaigniq/sqlite_catalog.py` — read-only inventory of SQLite tables, columns, foreign keys, row counts and sample rows. It discovers schema; it does not guess business joins.
- `campaigniq/nova_bedrock.py` — bounded Nova text/vision client using the Bedrock Converse API.
- `analyze_creative.py` — CLI for creative-image interpretation.
- `campaigniq/metrics.py` — cutoff-aware report visibility, CPA and rate calculations.
- `campaigniq/optimizer.py` — deterministic allocation over normalized, eligible, guardrail-passing placements with spend caps.
- `campaigniq/validate.py` — output contract, case coverage, JSON-array and budget reconciliation checks.
- `campaigniq/engine.py` — conservative CSV pipeline pending official source adapter completion.
- `tests/` — unit tests; current synthetic tests do not establish official benchmark performance.

## Orchestrate engineering toolkit

CampaignIQ now includes a credited integration guide for Nitish R.G.’s MIT-licensed [Orchestrate Kit](https://github.com/NITISH-R-G/hackerrank-orchestrate-skills). It documents how to bring the complete upstream toolkit in as a Git submodule, install it, run its evaluator/self-tests, and apply its audit and interview workflows without weakening CampaignIQ’s deterministic budget and evidence rules. See [docs/ORCHESTRATE_KIT_INTEGRATION.md](docs/ORCHESTRATE_KIT_INTEGRATION.md). The upstream source remains attributed to its original maintainer; it has not been copied into this repository by this commit.

## Next required step

Run the SQLite inventory command and review `schema_report.json`. Use the actual table/column names, foreign keys, source IDs and row cardinalities to implement and test source-specific joins. Only after those joins and cutoff rules are independently verified should the runner allocate budget and generate final per-case recommendations.

Never commit API keys, credentials, virtual environments, private files or data that competition rules prohibit publishing.
