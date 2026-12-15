# Official case probe

`python -m campaigniq.probe_official --dataset dataset --case-id case_01` prints a compact read-only evidence trace for a selected scored case. It is used in CI to validate join keys and cutoff semantics before the production adapter consumes the data.
