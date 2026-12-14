# Evidence-aware allocation update

This branch strengthens the deterministic allocator; it does not claim the
500-case submission is complete.

## Allocation behavior
- Only explicitly eligible candidates with a passing secondary guardrail receive funds.
- Candidate, scope, ad and total request budgets are capped.
- Optional marginal performance curves let spend move as marginal returns weaken.
- Duplicate ad/scope rows fail fast.
- Remaining funds are reported as unallocated.

## Required integration
The current campaigniq/engine.py still emits an all-unallocated baseline.
Do not feed it fabricated candidates. The source adapter must read official
SQLite files read-only and verify the challenge joins: request to case scope,
delivery, ad catalog, outcome and secondary reports, ad limits and A/B tests.
It must enforce each as_of cutoff and campaign brief before invoking the allocator.

The SQLite databases are binary and cannot be inspected through GitHub's
text-file API. Until they are available in a runnable environment, official
500-case allocations and end-to-end success must not be claimed.

## Tests
Run: python -m unittest discover -s tests -v

The added tests cover caps, guardrail gating, missing metrics, marginal returns,
duplicate candidates and budget reconciliation. They are unit tests, not the
official benchmark.
