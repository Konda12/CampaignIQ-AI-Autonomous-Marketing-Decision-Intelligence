# CampaignIQ AI — Marketing Decision Intelligence

Working implementation for HackerRank Orchestrate December 2026, "Are the Campaigns Working?"

## Competitive execution plan

A prioritized, evidence-first plan for moving from the current scaffold toward a robust Orchestrate submission is documented in [docs/COMPETITIVE_EXECUTION_PLAN.md](docs/COMPETITIVE_EXECUTION_PLAN.md). It covers source-data joins, cutoff-aware metrics, constrained optimization, bounded multimodal model use, independent evaluation, adversarial testing, and the required submission artifacts. A Top-100 finish is a target, not a guaranteed outcome.

## Current implementation status

The planner joins official SQLite scope, delivery, ad, outcome, secondary-metric, ad-limit, A/B, and video-segment evidence using the request's `as_of` cutoff. It retrieves the campaign brief by its declared campaign ID and cites the brief and source records. A request-intent parser extracts case-specific constraints including signed per-ad contribution values, minimum confirmed outcomes, referenced delivery IDs, whole-block booking instructions, return-window requirements, peer benchmarks, and visual-inspection requests. Supported signed-value and minimum-outcome rules are applied; where a critical requirement is not implemented or cannot be reconciled, the planner leaves the budget unallocated rather than claiming compliance.

The creative layer reports observed A/B arm results without claiming significance or causal lift. It uses reported video-segment playback and CTA metrics and can propose a one-variable follow-up opening test when those metrics support one. It does not infer visual content from a media path. The independent evaluator checks all scored rows, output structure, budget reconciliation, case-scope and campaign-ad membership, scope/ad caps, funded-placement metric guardrails, and evidence-reference presence.

**Important:** Passing structural validation or unit tests is not proof of leaderboard performance. The evaluator is a conservative guardrail and does not yet fully verify every brief interpretation, campaign-specific attribution/fulfillment rule, peer benchmark, visual claim, or priced/deadlined test design. Inspect `evaluation/evaluation.md` and resolve failures before submission. The optional Bedrock creative-analysis CLI is not called by the scored runner.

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

- `campaigniq/sqlite_catalog.py` — read-only inventory of official SQLite schemas; `campaigniq/source_adapter.py` implements the documented case/scope/delivery/report/ad-limit joins.
- `campaigniq/nova_bedrock.py` — bounded Nova text/vision client using the Bedrock Converse API.
- `analyze_creative.py` — CLI for creative-image interpretation.
- `campaigniq/metrics.py` — cutoff-aware report visibility, CPA and rate calculations.
- `campaigniq/optimizer.py` — deterministic allocation over normalized, eligible, guardrail-passing placements with spend caps.\n- `campaigniq/creative_evidence.py` — cutoff-aware A/B arm comparisons and video-segment engagement recommendations.
- `campaigniq/validate.py` — output contract, case coverage, JSON-array and budget reconciliation checks.
- `campaigniq/engine.py` — runner wired to the official SQLite evidence adapter.
- `tests/` — unit tests; current synthetic tests do not establish official benchmark performance.

## Next required steps

Add visual-frame inspection with the permitted creative assets, campaign-specific reconciliation rules, and stronger A/B statistical methods where assignment and sample-size assumptions support them. Expand the independent evaluator beyond CSV structure and budget arithmetic to recompute every metric, cap, eligibility decision, evidence reference, comparison, and creative claim. The current successful CI run is a strong integration milestone, not proof of a Top-100 rank.

Never commit API keys, credentials, virtual environments, private files or data that competition rules prohibit publishing.
