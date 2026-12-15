import csv, json, unittest
from pathlib import Path
from campaigniq.source_adapter import build_plan

DATASET=Path("dataset")

@unittest.skipUnless((DATASET/"sample_marketing_requests.csv").exists(),"official dataset is downloaded in CI")
class OfficialSQLiteIntegrationTests(unittest.TestCase):
    def test_starbucks_case_01_matches_worked_sample_allocation(self):
        with (DATASET/"sample_marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
            request=next(r for r in csv.DictReader(f) if r["case_id"]=="case_01")
        plan=build_plan(request,DATASET)
        allocations=json.loads(plan["allocations_json"])
        actual={(x["ad_variant_id"],x["scope"]["scope_id"]):round(x["allocation_usd"],2) for x in allocations}
        self.assertEqual(actual,{("ad_12","scope_110"):55.0,("ad_13","scope_29"):110.0})
        self.assertEqual(float(plan["unallocated_budget_usd"]),15.0)
        metrics=json.loads(plan["decision_metrics_json"])
        by_key={(m["ad_variant_id"],m["scope"]["scope_id"]):m for m in metrics}
        self.assertFalse(by_key[("ad_13","scope_110")]["secondary"]["meets_limit"])
        self.assertEqual(by_key[("ad_12","scope_29")]["secondary"]["status"],"pending")
        comparisons=json.loads(plan["comparisons_json"])
        self.assertTrue(any(item["comparison_id"]=="ab-test_01" for item in comparisons))
        creative=json.loads(plan["creative_recommendations_json"])
        self.assertTrue(any(item["ad_id"]=="ad_13" for item in creative))

if __name__=="__main__":
    unittest.main()
