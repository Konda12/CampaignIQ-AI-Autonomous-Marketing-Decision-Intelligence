# CampaignIQ Competitive Execution Plan

**Goal:** build a robust, evidence-grounded submission for HackerRank Orchestrate December 2026. A Top-100 finish is an aspiration, not a result we can guarantee.

## Current verified repository state

The current `campaigniq.engine.run()` is explicitly a conservative scaffold: it emits one row per request, allocates no spend, leaves the full budget unallocated, and does not join the evidence databases. The metric helpers and constrained allocator operate on normalized rows, but there is not yet a source-specific adapter that creates those rows from the official SQLite files.

Do not describe the current output as a completed agent or claim a leaderboard position from synthetic unit tests.

## Official contract that must be satisfied

- Process all 500 rows in `dataset/marketing_requests.csv`, exactly once each.
- Emit the exact eight-column output contract in the official order.
- Every JSON column must parse as an array of objects.
- Reconcile allocations plus unallocated budget to each request budget.
- Use only evidence published by the request's `as_of` cutoff.
- Enforce campaign, scope, placement, ad, and fulfillment constraints.
- Optimize the requested primary outcome while protecting the secondary metric.
- Cite source IDs for metrics, creative observations, and comparisons.
- Use completed A/B tests correctly; propose a feasible future test only when it could change the decision.
- Inspect relevant image/video/copy evidence and cite exact visual details or timestamps when those details affect the recommendation.
- Include per-case evaluator verdicts and a measured full-run usage report in the code archive.
- Include the required development log and agent trace in the transcript archive.

## Implementation order

### P0 — Obtain and freeze the official data

Run from the repository root:

```bash
python download_dataset.py
python inspect_dataset.py --dataset dataset --output schema_report.json
```

Keep the generated schema report local until checked for sensitive information. Record file hashes and dataset version so every run can be reproduced. Do not commit credentials or private media.

### P1 — Build a source-specific evidence adapter

Implement a read-only adapter for every supplied database:
- request → campaign brief and case scope;
- scope → delivery segments;
- delivery ID → outcome and secondary reports;
- ad ID → ad catalog, creative variant, and media;
- ad/scope → ad and spend caps;
- A/B test → arm assignments and report records;
- video delivery → segment-level metrics.

The adapter must preserve original source IDs and report publication dates. Add schema assertions and explicit join-cardinality checks. Fail closed on missing or ambiguous joins instead of silently duplicating rows.

### P2 — Reconstruct metrics correctly

For each candidate, calculate metrics from the correct delivery/report grain. Avoid summing repeated snapshots as if they were independent deliveries. Respect reporting windows, denominator definitions, late-arriving reports, and the `as_of` cutoff.

Track evidence status explicitly:
- observed and mature;
- observed but immature;
- pending/not yet published;
- unavailable or conflicting.

Never turn pending or missing values into zero. Do not fund a candidate whose secondary guardrail cannot be checked.

### P3 — Create a robust candidate decision table

One row per eligible ad-variant × scope candidate should contain:
- campaign, case, ad variant, scope and source IDs;
- eligibility and exclusion reasons;
- delivery and outcome windows;
- spend to date and remaining spend capacity;
- primary metric with numerator, denominator, and uncertainty;
- secondary metric with numerator, denominator, limit, and status;
- creative evidence and A/B evidence;
- maximum additional allocation.

Keep candidate construction deterministic and inspectable. Do not let an LLM invent IDs, amounts, metrics, or evidence references.

### P4 — Optimize allocations under constraints

Use a deterministic constrained optimizer. Enforce all limits simultaneously: request budget, scope cap, ad cap, campaign cap, eligibility, and secondary-metric guardrail. Use integer cents for money.

Compare at least these baselines on held-out synthetic scenarios and official worked examples:
1. no-spend conservative baseline;
2. best historical eligible candidate;
3. greedy marginal allocation;
4. constrained portfolio allocation with diminishing returns and uncertainty-aware shrinkage.

Do not assume a single fixed score per candidate is enough: allocation quality should account for saturation, caps, evidence strength, and uncertainty. Keep a reason for every funded and excluded candidate.

### P5 — Use the model for bounded multimodal reasoning

Use Nova 2 Lite via Bedrock only for tasks that benefit from language or vision, such as:
- extracting observable creative attributes from supplied image/video assets;
- summarizing copy, visual scene, offer, CTA, and relevant timestamps;
- drafting a concise rationale and a creative test brief from verified facts.

Pass compact, structured evidence to the model. Require structured JSON output and validate it. The model must not calculate final financial totals, override eligibility, or create unsupported causal claims. Cache media/model results by content hash.

Benchmark alternative models on the same fixed test set, with a written rubric and blinded comparison. The previously reported model experiments ($0.90 final-output inference; about $2.89 total API spend; $0 evaluator cost) are historical experiment figures, not a guaranteed future run cost. Capture actual calls and token counts for the final 500-case run.

### P6 — Make the evaluator independent and adversarial

The evaluator must recompute, not trust the agent:
- exact case coverage and output schema;
- every allocation's ad/scope eligibility;
- budget arithmetic in cents;
- every applicable cap and secondary limit;
- report cutoff and maturity;
- metric calculations from raw source rows;
- evidence-reference existence and relevance;
- A/B arm reconstruction and whether the stated inference is supported;
- creative claims against source copy/media annotations;
- proposed-test cost, delivery/reporting timeline, and remaining rollout budget.

Produce one verdict per case with issue codes, severity, and traceable source IDs. Add aggregate rates by campaign, objective, and failure category. Treat visual/semantic checks as separately graded if they cannot be independently verified; do not compare those pass rates with fully independent checks.

### P7 — Robustness and leakage tests

Add adversarial tests for:
- post-cutoff reports;
- duplicate deliveries and repeated snapshots;
- zero or missing denominators;
- pending outcomes;
- conflicting secondary reports;
- ineligible placements;
- caps smaller than the allocation increment;
- multiple caps binding at once;
- currencies/rounding and budget edge cases;
- A/B arms with mismatched audiences or placements;
- peer ads with non-comparable goals/windows;
- missing, corrupt, or irrelevant media;
- model output with unknown IDs or malformed JSON.

Use the 37 worked sample plans as regression references, not as a substitute for held-out testing. Keep synthetic fixtures clearly labeled as synthetic.

## Required run artifacts

Before submission, generate and verify:
- `output.csv` — exactly 500 valid scored plans;
- `code/evaluation/evaluation.md` — one verdict per case;
- `code/evaluation/usage_report.md` — measured model calls, input/output tokens, total/average tokens, and cost for the exact run that created output.csv;
- `code.zip` — runnable code, evaluator, tools, prompts, dependency/config templates, README, traces, and evaluation reports;
- `chat_transcript.zip` — append-only `log.txt` plus the required exported agent traces.

Run unit tests, the independent full evaluator, output validation, and a clean-environment reproduction before packaging. Preserve the raw run logs and a manifest linking output.csv to the code commit and dataset hashes.

## Go / no-go checklist

Do not call the submission competitive until all are true:
- [ ] Official SQLite schemas inspected and adapter joins validated.
- [ ] Full 500-case run completes without missing or duplicate cases.
- [ ] Independent evaluator reports zero hard constraint violations.
- [ ] All funded allocations have cutoff-valid primary and secondary evidence.
- [ ] Budget and caps reconcile exactly in cents.
- [ ] Sample plans and adversarial regression tests pass.
- [ ] Creative/comparison claims are traceable and appropriately qualified.
- [ ] Final-run usage report is measured, not estimated from an earlier experiment.
- [ ] All three required submission artifacts are packaged and reproducible.

A high score depends on the official evaluator and other submissions. This plan is designed to improve correctness and evidence quality; it cannot promise a rank.
