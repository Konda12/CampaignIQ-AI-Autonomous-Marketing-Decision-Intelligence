# Orchestrate Kit integration

CampaignIQ uses the community toolkit maintained at
[NITISH-R-G/hackerrank-orchestrate-skills](https://github.com/NITISH-R-G/hackerrank-orchestrate-skills).

**Upstream source is not authored by CampaignIQ.** The upstream project is MIT-licensed.
Keep its copyright and license notice with any copied or redistributed portions.
This document records the integration point; it does not claim that upstream source
files have already been vendored into this repository.

## Bring the complete upstream toolkit into this checkout

From the CampaignIQ repository root, run the committed helper:

```bash
bash scripts/fetch_orchestrate_kit.sh
python -m pip install -e "tools/orchestrate-kit[dev]"
```

The helper clones the upstream project into `tools/orchestrate-kit/`, retains
its own Git history and license, and prints the exact revision fetched. That
directory is intentionally ignored by CampaignIQ so another developer can
fetch the upstream source without duplicating or misattributing it in this
repository. To pin a particular upstream revision, set
`ORCHESTRATE_KIT_REF` to a tag or commit before running the script.

## Local setup

The upstream toolkit requires Python 3.10+ and has no runtime dependencies.
Install its optional test dependencies in the active virtual environment:

```bash
python -m pip install -e "tools/orchestrate-kit[dev]"
python -m orchestrate_kit --help
python -m orchestrate_kit selftest
python -m pytest tools/orchestrate-kit/tests -q
```

Check the upstream README and skill index before using commands; the project is
an unofficial community toolkit and does not guarantee a HackerRank score.

## Planned CampaignIQ usage

Use the toolkit as an independent engineering-quality layer around CampaignIQ:

- **Build planning:** consult its build and phase-gate skills before changing the
  source-data adapters, metric definitions, or allocation logic.
- **Evidence and leakage audits:** run the evaluator against this repository and
  review every finding; do not treat an estimated score as an official grade.
- **Regression checks:** use its self-test and test guidance alongside CampaignIQ's
  own deterministic unit tests and source-data validation.
- **Interview preparation:** use the interview simulator to rehearse explanations
  of actual implementation choices, measurements, limitations, and rejected options.
- **Submission readiness:** use its packaging checklist, then independently verify
  the current Orchestrate challenge's required files and exact output schema.

## CampaignIQ-specific guardrails

The toolkit is generic. CampaignIQ's domain rules remain authoritative:

1. Derive metrics and budget allocations from the official challenge data and
   validated joins; never hard-code case-specific answers.
2. Keep the deterministic eligibility, budget, and constraint checks outside
   model-generated prose.
3. Treat Amazon Nova output as bounded creative interpretation or explanation,
   not as a source of campaign metrics.
4. Record test counts and benchmark results only after running the relevant
   commands on the current code and data.
5. Do not publish restricted challenge datasets, credentials, local database
   files, generated secrets, or private evaluation artifacts.

## Upstream reference

- Repository: https://github.com/NITISH-R-G/hackerrank-orchestrate-skills
- License: MIT (retain the upstream LICENSE and copyright notice)
- Upstream revision reviewed: `ccb175f8717f67fd084c57d853076f0b95636980`
