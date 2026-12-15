"""Download public challenge data, using Actions token when available to avoid API rate limits."""
from __future__ import annotations
import argparse, json, os, urllib.request
from pathlib import Path

API = "https://api.github.com/repos/interviewstreet/hackerrank-orchestrate-december26/git/trees/main?recursive=1"
RAW = "https://raw.githubusercontent.com/interviewstreet/hackerrank-orchestrate-december26/main/"

def _headers():
    headers = {"User-Agent": "CampaignIQ-data-prep", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="dataset")
    a = p.parse_args()
    req = urllib.request.Request(API, headers=_headers())
    with urllib.request.urlopen(req, timeout=60) as response:
        tree = json.load(response)["tree"]
    wanted = []
    for item in tree:
        path = item["path"]
        if not path.startswith("dataset/") or item["type"] != "blob":
            continue
        if path.endswith((".sqlite", ".csv")) or (path.startswith("dataset/campaign_briefs/") and path.endswith(".md")):
            wanted.append(path)
    root = Path(a.out)
    for rel in wanted:
        target = Path(rel)
        local = root / target.relative_to("dataset")
        local.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(RAW + rel, headers=_headers())
        with urllib.request.urlopen(req, timeout=120) as response:
            local.write_bytes(response.read())
        print(f"Downloaded {rel} -> {local}")
    print(f"Downloaded {len(wanted)} files into {root.resolve()}")

if __name__ == "__main__":
    main()
