# Evaluation

Run unit tests with:

```bash
python -m unittest discover -s tests -v
```

Validate a generated output file with:

```bash
python -m campaigniq.validate --requests dataset/marketing_requests.csv --output output.csv
```

A passing structural check does not prove recommendation quality. The full case-level evaluator must also verify cutoff-aware source joins, eligibility, secondary-metric evidence, creative/comparison claims and spend limits.
