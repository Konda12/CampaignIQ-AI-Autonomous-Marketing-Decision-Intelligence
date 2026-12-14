# CampaignIQ AI — Marketing Decision Intelligence

Working implementation for HackerRank Orchestrate December 2026, "Are the Campaigns Working?"

## Competitive execution plan

A prioritized, evidence-first plan for moving from the current scaffold toward a robust Orchestrate submission is documented in [`docs/COMPETITIVE_EXECUTION_PLAN.md`](docs/COMPETITIVE_EXECUTION_PLAN.md). It covers source-data joins, cutoff-aware metrics, constrained optimization, bounded multimodal model use, independent evaluation, adversarial testing, and the required submission artifacts. A Top-100 finish is a target, not a guaranteed outcome.

## Current implementation status

The repository now contains the data-download and SQLite-inspection tools, a conservative CSV pipeline, cutoff-aware metric helpers, a deterministic constrained allocator, structural output validation, unit tests, and GitHub Actions test automation.

**Important: this is not yet the completed 500-case decision agent.** The current runner intentionally holds all budgets because the source-specific joins between case scopes, deliveries, outcomes, secondary reports, ad limits, A/B tests and creative assets have not yet been verified against the official SQLite schemas. It does not invent allocations or performance values. The one-command runner below makes the current baseline easy to execute, but does not turn it into a completed or competitive solution.

## Model experiments and evaluation methodology

The project’s model experiments used **Amazon Nova 2 Lite through AWS Bedrock Global Flex** for text and vision tasks. The following figures are the reported experiment costs:

| Item | Reported cost |
|---|---:|
| Inference associated with the final output | **$0.90** |
| Total API expenditure, including earlier runs and model experiments | **About $2.89** |
| Independent Python evaluator | **$0** |

The evaluator was implemented in Python and independently recomputed metrics, budget allocations, constraints and A/B comparisons from the source data. This kept evaluation independent of model-generated calculations and avoided additional model/API charges for those checks.

Additional model experiments included Nova with extended thinking, Qwen3 VL and Kimi K2.5 through Bedrock. On the synthetic tests used in these experiments, none performed better than Nova 2 Lite.

**Evaluation limitation:** the Python evaluator could not independently verify every visual or semantic claim. Therefore, pass rates from this evaluation should not be treated as directly comparable with evaluations that independently validate those dimensions. The reported synthetic-test results are limited to the test data and checks actually performed; they are not a claim of official HackerRank benchmark performance.

**Reproducibility note:** these are experiment notes, not a claim that the current checked-in baseline runner invokes Bedrock. The repository’s current implementation status remains as described above. The model integration and experiment scripts should be checked in and documented before treating the full model workflow as reproducible from this repository.

## Setup

Python 3.10+:

```bash
python download_dataset.py
python inspect_dataset.py --dataset dataset --output schema_report.json
python -m unittest discover -s tests -v
python run.py --dataset dataset --output output.csv
python -m campaigniq.validate --requests dataset/marketing_requests.csv --output output.csv
```

The downloader retrieves the public challenge CSV, SQLite databases and campaign brief markdown files. If downloading is unavailable, place the official `dataset/` folder beside these scripts.

## Architecture

- `campaigniq/inspect.py` — read-only SQLite schema and sample-row inspection.
- `campaigniq/metrics.py` — cutoff-aware report visibility, CPA and rate calculations.
- `campaigniq/optimizer.py` — deterministic budget allocation over normalized, eligible, guardrail-passing placements with spend caps.
- `campaigniq/validate.py` — checks the exact output contract, case coverage, JSON arrays and budget reconciliation.
- `campaigniq/engine.py` — conservative CSV pipeline until the source schema adapter is completed.
- `tests/` — unit tests for guardrails, allocation caps and metric helpers.
- `.github/workflows/tests.yml` — automated unit tests on pushes and pull requests.

## Synthetic regression tests

Original synthetic allocator scenarios are stored in `tests/fixtures/synthetic_campaign_cases.json` and documented in `evaluation/SYNTHETIC_TESTS.md`. Run them with:

```bash
python -m unittest discover -s tests -p 'test_synthetic_cases.py' -v
```

These tests are separate from the official HackerRank sample and scored requests. They test allocator behavior only; they do not validate source-data joins or the end-to-end agent.

## Next required step

Inspect the actual release databases and implement source-specific joins and field mappings. The schema report and sample rows are needed to do this safely. Only after that adapter is validated should the engine allocate money and generate final per-case rationales, creative recommendations and comparison findings.

Never commit API keys, credentials, virtual environments, downloaded challenge data, or private files.
