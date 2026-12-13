import argparse, json
from campaigniq.engine import run

if __name__ == "__main__":
    p=argparse.ArgumentParser(description="Run CampaignIQ evidence-first baseline")
    p.add_argument("--dataset", default="dataset")
    p.add_argument("--output", default="output.csv")
    a=p.parse_args()
    print(json.dumps(run(a.dataset,a.output), indent=2))
