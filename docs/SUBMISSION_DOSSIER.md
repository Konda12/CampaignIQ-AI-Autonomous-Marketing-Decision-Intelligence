# CampaignIQ AI — Orchestrate December 2026 Submission Dossier

**Owner:** Konda12  
**Status date:** 15 December 2026  
**Status:** Technical progress report — not a final scored submission.

## Official submission contract

The official December challenge requires three upload artifacts:

1. `code.zip`: runnable agent, evaluator, prompts, dependencies, traces, solution README and both evaluation reports.
2. `output.csv`: exactly one generated plan for each of 500 scored requests.
3. `chat_transcript.zip`: `log.txt` and `agent-trace.zip` at the archive root.

The CSV header must be exactly:

```text
case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale
```

The agent must respect each request's `as_of` cutoff, eligibility, budget and spend limits, optimize the requested primary outcome, protect the secondary metric, cite evidence, inspect relevant creative details, analyze completed A/B comparisons or propose feasible tests, and explain unsupported unallocated spend.

## Verified current implementation

The current main-branch engine is explicitly a conservative hold-allocation baseline. It creates rows but leaves the full budget unallocated because the official evidence joins are not yet implemented. The Nova Bedrock client is present for bounded text/vision work, but the main runner does not yet call it end-to-end. Existing optimizer and metric tests exercise normalized components; they are not a complete 500-case evaluation.

## Official dataset schema discovery

The public dataset was downloaded in GitHub Actions and its SQLite schemas inspected. The verified table inventory is:

| Source | Table / rows | Key fields |
|---|---:|---|
| Requests | 500 rows | case_id, campaign_id, as_of, budget_usd, objective, success_event, secondary_metric, secondary_limit_pct |
| case_scopes.sqlite | case_scopes / 1,239 | scope_id, case_id, eligibility, market/audience/platform dimensions, max_spend_usd |
| delivery_report.sqlite | delivery_report / 2,155 | delivery_id, scope_id, ad_id, delivery_date, impressions, clicks, interactions, video_starts, spend_usd |
| ads.sqlite | ads / 221 | ad_id, campaign_id, ad_copy, cta, media_path, ad_source, brand |
| outcome_reports.sqlite | outcome_reports / 4,571 | delivery_id, event, stage, count, reported_on, settles_on, measurement_definition |
| secondary_reports.sqlite | secondary_reports / 2,193 | delivery_id, metric, numerator, denominator, window_days, reported_on, settles_on |
| ad_limits.sqlite | ad_limits / 792 | scope_id, ad_id, max_spend_usd, remaining_capacity, effective_on, reported_on, reason |
| ab_tests.sqlite | ab_tests / 210 | comparison_id, arm_id, delivery_id, assignment_method, changed_element, held_fixed, reported_on |
| video_segment_metrics.sqlite | video_segment_metrics / 594 | delivery_id, segment_start_ms, segment_end_ms, playbacks_at_start/end, cta_clicks, reported_on |

The dataset inspection workflow is retained in `.github/workflows/inspect-official-schema.yml` and `tools/schema_probe.py` so the schema review can be repeated.

## Required agent architecture

1. **Evidence adapter:** request → case scopes → deliveries → ads; then delivery IDs → outcome, secondary and video reports; separately join ad limits, A/B assignments, campaign briefs and media.
2. **Cutoff and maturity handling:** select only reports published by `as_of`; account for `settles_on`, measurement windows and revised snapshots. Never turn missing or pending evidence into zero.
3. **Candidate table:** one eligible ad-variant × scope row with source IDs, objective metric, secondary numerator/denominator, capacity, exclusion reason and evidence status.
4. **Decision engine:** deterministic budget allocation in integer cents, enforcing request, scope, ad and fulfillment caps simultaneously. Fund only candidates with verified primary and secondary evidence.
5. **Bounded model use:** Nova may describe visible copy/image/video details and summarize supplied verified evidence. It must not invent IDs, calculate final financial totals or override deterministic constraints.
6. **Independent evaluator:** recompute coverage, evidence cutoff, metrics, eligibility, caps, budget arithmetic, secondary guardrails, references, A/B claims, creative claims and proposed-test feasibility. Produce one verdict per scored case.

## Release gate

The following are **not yet verified** and must not be represented as completed:

- Full source-specific joins and case-level end-to-end decision logic.
- Evidence-based 500-case `output.csv`.
- Independent verdict for every case.
- Measured token/cost report for the exact run that generated the submitted CSV.
- Complete coding-agent trace export from the actual development sessions.
- Final `code.zip` and `chat_transcript.zip` contents and clean-room reproduction.
- Official score or leaderboard rank.

The separate Orchestrate audit/transcript/package utilities have six passing GitHub Actions unit tests. Those tests validate the utilities only; they do not establish campaign decision quality.

## Go / no-go checklist

- [ ] Validate all source joins, row grain, report revisions and cutoff rules.
- [ ] Generate all 500 plans through the agent; never hand-edit the output.
- [ ] Run the independent evaluator and resolve hard constraint violations.
- [ ] Produce one case verdict and traceable evidence references per request.
- [ ] Record actual model calls, tokens and cost for the final full run.
- [ ] Export and inspect real agent traces; document unavailable exports honestly.
- [ ] Build, inspect and reproduce all three submission artifacts.
- [ ] Only then mark the package ready for submission.

## Official sources reviewed

- `interviewstreet/hackerrank-orchestrate-december26/README.md`
- `problem_statement.md`
- `SUBMISSION.md`
- `agent_trace_instructions.md`

This report records verified implementation status and release requirements. It is not a claim of an official score or a guaranteed leaderboard position.
