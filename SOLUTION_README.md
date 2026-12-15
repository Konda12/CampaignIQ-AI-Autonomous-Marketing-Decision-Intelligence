# CampaignIQ solution

## Reproduce the scored run

Use Python 3.10+ and install dependencies:

```bash
python -m pip install -r requirements.txt
python download_dataset.py --out dataset
python -m unittest discover -s tests -v
python run.py --dataset dataset --output output.csv
python -m campaigniq.validate --requests dataset/marketing_requests.csv --output output.csv
python -m campaigniq.evaluator --requests dataset/marketing_requests.csv --output output.csv --dataset dataset --report evaluation/evaluation.md
```

## Agent design

The deterministic planner retrieves the request's client brief by its declared campaign ID, joins case scopes to deliveries, ads, outcome reports, secondary-metric reports, ad limits, A/B assignments, and video-segment metrics, and applies the as_of reporting cutoff. It records source IDs in the output. It uses confirmed qualifying outcomes and secondary guardrails to determine candidate placements and uses a constrained allocator for budget and caps.

The request-intent parser extracts explicit requirements such as signed per-ad unit values, minimum confirmed outcomes, historical delivery references, whole-block booking language, return-window requirements, peer benchmarks, and visual-inspection requests. Where a critical requirement is not supported by the current implementation, the planner holds the budget unallocated rather than pretending the requirement was met. Signed per-ad contribution values are used for net-value objectives when present.

Completed A/B results are reported as observed arm comparisons; the system does not claim statistical significance or causal lift. Where segment-level video metrics are available and the client asks for a follow-up test, the agent can propose a one-variable opening-sequence experiment. Segment metrics do not establish what the video visually depicts; visual claims require a separate creative inspection.

## Evaluator

The independent Python evaluator checks scored-case coverage, output schema, JSON arrays, budget reconciliation, campaign-ad and case-scope membership, scope/ad caps, primary metric availability, secondary-limit status, and evidence-reference presence. It emits one verdict per case. These checks are a guardrail evaluation, not a complete semantic review of every creative claim, brief interpretation, attribution window, and test-cost/deadline calculation. Review failed verdicts before submission.

## Reproducibility and limitations

The scored runner makes no model calls, so model token use and inference cost for the final run are zero. Results are deterministic for a fixed dataset and code revision. The optional Bedrock creative-analysis CLI is separate and is not called by the scored runner. Do not claim leaderboard placement from structural validation alone.
