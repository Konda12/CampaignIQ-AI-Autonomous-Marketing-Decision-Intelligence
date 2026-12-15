# CampaignIQ Orchestrate Kit — Adapted Workflow

A task-specific workflow inspired by the public **orchestrate-kit** project. This is an adaptation for CampaignIQ's "Are the Campaigns Working?" challenge, not a claim that the original toolkit or its results are ours.

## Source and attribution

See [THIRD_PARTY_ATTRIBUTION.md](THIRD_PARTY_ATTRIBUTION.md) for the source repository, maintainer, license, and adaptation boundary.

## Goal

Produce a defensible campaign decision for every scored request. Every recommendation must be traceable to eligible, cutoff-visible evidence and independently reproducible calculations.

## Workflow

1. **Understand the request**
   - Read the campaign brief and its objective, budget, dates, geography, channel, audience, and KPI constraints.
   - Resolve the applicable scope and eligibility rules before considering spend.
   - Record missing or ambiguous inputs as unknown; do not invent defaults that affect eligibility.

2. **Build the evidence view**
   - Query the supplied SQLite data using read-only connections.
   - Join request → brief → scope/eligibility → placements/ads → delivery and outcome reports.
   - Apply the request's `as_of` cutoff to every evidence source, including publication timestamps.
   - Keep source IDs and query provenance alongside each derived metric.

3. **Calculate metrics independently**
   - Recompute spend, impressions, clicks, conversions, revenue, CPA, ROAS, CTR, and any brief-specific secondary metric from raw records.
   - Define denominator and zero-denominator behavior explicitly.
   - Separate observed values from estimates and unavailable values.
   - Never use post-cutoff evidence in a decision.

4. **Make constrained allocations**
   - Exclude ineligible inventory and creatives before optimization.
   - Enforce campaign budget, placement caps, ad limits, minimums, and secondary-metric constraints.
   - Explain each selected allocation using evidence and objective alignment.
   - Leave money unallocated when no eligible option can safely use it; explain why.

5. **Review creative evidence**
   - Inspect available image/video metadata and segment metrics where relevant.
   - Tie recommendations to specific creative IDs and observed evidence.
   - Do not infer visual performance from a filename or unsupported model opinion.

6. **Compare experiments**
   - Use completed A/B tests only when the test is valid for the request and visible by its cutoff.
   - Check sample size, metric definition, audience/placement comparability, and test status.
   - If no valid result exists, propose a test with a hypothesis, variants, primary metric, guardrails, and decision rule. Label it as a proposal, not a result.

7. **Validate the output**
   - Check exact CSV header and one row per scored case.
   - Parse every JSON-valued column.
   - Check allocations sum correctly and never exceed the budget or applicable caps.
   - Check all referenced evidence IDs exist and are cutoff-visible.
   - Check rationale agrees with the metrics, allocations, creative recommendations, and comparisons.

8. **Run an independent evaluator**
   - The evaluator must load source data independently rather than trusting agent-produced metrics.
   - Recompute budget arithmetic, eligibility, caps, metric values, evidence visibility, and experiment validity.
   - Include negative tests that deliberately inject an invalid allocation, a post-cutoff source, a missing evidence reference, malformed JSON, and a metric mismatch. Confirm each defect is detected.
   - Report case-level verdicts and aggregate counts. Do not describe synthetic tests as official leaderboard scores.

9. **Package only verified artifacts**
   - Include source, configuration templates without secrets, prompts, tests, evaluator output, usage/cost report, and required transcript artifacts.
   - Record the exact commit and command used for each full run.
   - Do not claim a full 500-case run passed unless it was actually executed and its artifacts were checked.

## CampaignIQ release gates

A run is not ready for submission unless all of these are true:

- [ ] Exactly 500 scored requests are represented once each.
- [ ] Every allocation is eligible and within every applicable cap.
- [ ] Every metric can be independently recomputed from cutoff-valid source rows.
- [ ] Every evidence reference resolves to a real source record.
- [ ] Completed comparisons are valid; proposed tests are clearly labeled.
- [ ] Output schema and JSON columns pass validation.
- [ ] Negative evaluator tests prove the evaluator can fail.
- [ ] Full-run usage and cost are recorded from actual measurements.
- [ ] Transcript and submission package pass the official format checks.

## Important limits

This workflow is an engineering checklist, not a winning strategy or a prediction of HackerRank's score. The original orchestrate-kit describes its scorer as an estimate and warns that it cannot guarantee a winning answer. CampaignIQ must optimize against the December challenge's own specification and dataset.


## Working utilities

The branch `feat/orchestrate-kit-working-tools` adds three runnable, CampaignIQ-specific utilities:

- `submission_audit.py`: independently checks case coverage, exact output columns, JSON-array structure, budget reconciliation, and flags empty decision sections. It deliberately distinguishes structural validity from evidence correctness.
- `transcript_lint.py`: scans a plain-text transcript for likely exposed credentials and unsupported leaderboard claims. It does not inspect ZIP contents or prove that tools ran.
- `package_submission.py`: creates a ZIP containing the five required top-level challenge artifacts only after checking they exist and that local-only/secret paths are absent.

Run from the repository root:

```bash
python tools/orchestrate-kit/submission_audit.py --requests dataset/marketing_requests.csv --output output.csv
python tools/orchestrate-kit/transcript_lint.py log.txt
python tools/orchestrate-kit/package_submission.py --root . --output submission_bundle.zip
python -m unittest discover -s tests -v
```

The audit is intentionally not an official-score estimator. A structurally valid CSV can still be wrong if joins, cutoff filtering, metric calculations, eligibility, evidence references, or A/B test validity are wrong. The current CampaignIQ runner remains a conservative hold-all baseline until those source-specific checks are implemented and verified.
