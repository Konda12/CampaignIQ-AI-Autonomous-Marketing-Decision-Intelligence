"""Analyze one creative image with Amazon Nova through Bedrock."""
import argparse, json
from campaigniq.nova_bedrock import NovaBedrockClient

def main():
    p=argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("--context")
    p.add_argument("--output",default="creative_analysis.json")
    p.add_argument("--model-id")
    p.add_argument("--region")
    a=p.parse_args()
    context=json.loads(open(a.context,encoding="utf-8").read()) if a.context else {}
    result=NovaBedrockClient(a.model_id,a.region).analyze_creative(a.image,context)
    with open(a.output,"w",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
    print(f"Wrote {a.output}")

if __name__=="__main__": main()
