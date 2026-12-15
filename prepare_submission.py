"""One-command local runner for the CampaignIQ baseline.

Run from the repository root:
    python prepare_submission.py
This downloads the public challenge data, generates output.csv, and validates it.
The current engine is explicitly a conservative hold-allocation baseline, not the
completed evidence-based challenge agent.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_step(command: list[str], label: str) -> None:
    print(f"\n=== {label} ===", flush=True)
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare and validate CampaignIQ output")
    parser.add_argument("--dataset", default="dataset", help="Challenge dataset directory")
    parser.add_argument("--output", default="output.csv", help="Output CSV path")
    parser.add_argument("--no-download", action="store_true", help="Use an already downloaded dataset")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    dataset = Path(args.dataset)
    if not dataset.is_absolute():
        dataset = root / dataset
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output

    if not args.no_download:
        run_step(
            [sys.executable, str(root / "download_dataset.py"), "--out", str(dataset)],
            "Downloading official challenge data",
        )

    requests = dataset / "marketing_requests.csv"
    if not requests.exists():
        parser.error(f"Missing {requests}. Download the dataset or pass the correct --dataset path.")

    run_step(
        [sys.executable, str(root / "run.py"), "--dataset", str(dataset), "--output", str(output)],
        "Generating output CSV",
    )
    run_step(
        [
            sys.executable, "-m", "campaigniq.validate",
            "--requests", str(requests), "--output", str(output),
        ],
        "Validating output CSV",
    )

    run_step(
        [
            sys.executable, "-m", "campaigniq.evaluator",
            "--requests", str(requests), "--output", str(output),
            "--dataset", str(dataset),
            "--report", str(root / "evaluation" / "evaluation.md"),
        ],
        "Running independent per-case decision evaluation",
    )

    print("\nCreated and evaluated:", output)
    print("Review evaluation/evaluation.md for the per-case findings before submission.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
