# Synthetic CampaignIQ Regression Cases

These fixtures are original, deterministic test inputs authored for this repository. They are **not** official HackerRank requests, campaign records, or scored cases.

Run them from the repository root:

```bash
python -m unittest tests.test_synthetic_cases -v
```

The scenarios exercise:

1. Cost-per-outcome ranking.
2. Net-value objective ranking.
3. Secondary-metric guardrail rejection.
4. Placement eligibility.
5. Missing primary evidence (fail closed).
6. A shared scope spend cap across ads.
7. A shared ad spend cap across scopes.
8. Budget smaller than the allocation increment.

These are unit/regression tests for the normalized allocator. They do not prove that the SQLite evidence joins, creative interpretation, A/B test analysis, or the full 500-case output are correct. Those require the official dataset and end-to-end evaluation.
