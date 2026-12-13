import unittest
from campaigniq.optimizer import allocate_budget
from campaigniq.metrics import cost_per_outcome, rate_percent

class OptimizerTests(unittest.TestCase):
    def test_guardrail_blocks_candidate(self):
        candidates = [
            {"ad_variant_id":"a1","scope_id":"s1","eligible":True,"secondary_meets_limit":False,
             "primary_value":2,"max_additional_usd":100},
            {"ad_variant_id":"a2","scope_id":"s1","eligible":True,"secondary_meets_limit":True,
             "primary_value":5,"max_additional_usd":30,"scope_cap_usd":30,"ad_cap_usd":30},
        ]
        allocations, left = allocate_budget(candidates, 50)
        self.assertEqual(allocations[0]["ad_variant_id"], "a2")
        self.assertEqual(allocations[0]["allocation_usd"], 30)
        self.assertEqual(left, 20)

    def test_unverified_candidates_are_not_funded(self):
        allocations, left = allocate_budget([{
            "ad_variant_id":"a","scope_id":"s","eligible":True,
            "secondary_meets_limit":None,"primary_value":3,"max_additional_usd":20
        }], 20)
        self.assertEqual(allocations, [])
        self.assertEqual(left, 20)

    def test_metric_helpers(self):
        self.assertEqual(cost_per_outcome(100, 20), 5.0)
        self.assertEqual(rate_percent(2, 20), 10.0)

if __name__ == "__main__": unittest.main()
