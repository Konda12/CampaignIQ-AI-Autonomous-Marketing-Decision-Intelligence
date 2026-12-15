"""CampaignIQ runner backed by the official SQLite evidence adapter."""
from __future__ import annotations
from .source_adapter import run_official

def run(dataset_dir="dataset", output="output.csv"):
    """Generate one evidence-grounded plan per scored marketing request."""
    return run_official(dataset_dir=dataset_dir, output=output)
