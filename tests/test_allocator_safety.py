import unittest
from campaigniq.optimizer import allocate_budget

class AllocatorSafetyTests(unittest.TestCase):
    def candidate(self, ad, scope, **extra):
        row={"ad_variant_id":ad,"scope_id":scope,"eligible":True,
             "secondary_meets_limit":True,"primary_value":5,
             "max_additional_usd":100,"scope_cap_usd":100,"ad_cap_usd":100}
        row.update(extra); return row

    def test_all_caps_and_reconciliation(self):
        rows=[self.candidate("a","north",primary_value=2,max_additional_usd=30,scope_cap_usd=25,ad_cap_usd=30),
              self.candidate("b","south",primary_value=4,max_additional_usd=40,scope_cap_usd=40,ad_cap_usd=40)]
        allocations,left=allocate_budget(rows,80,increment_usd=5)
        amounts={x["ad_variant_id"]:x["allocation_usd"] for x in allocations}
        self.assertEqual(amounts,{"a":25,"b":40}); self.assertEqual(left,15)
        self.assertAlmostEqual(sum(amounts.values())+left,80)

    def test_failed_or_unknown_guardrail_not_funded(self):
        rows=[self.candidate("fail","s",secondary_meets_limit=False),
              self.candidate("unknown","s",secondary_meets_limit=None),
              self.candidate("pass","s",primary_value=3,max_additional_usd=10,scope_cap_usd=10,ad_cap_usd=10)]
        allocations,left=allocate_budget(rows,30,increment_usd=5)
        self.assertEqual([x["ad_variant_id"] for x in allocations],["pass"]); self.assertEqual(left,20)

    def test_marginal_curve_changes_winner(self):
        rows=[self.candidate("a","s1",primary_value=2,max_additional_usd=20,scope_cap_usd=20,ad_cap_usd=20,marginal_primary_values=[2,2,20,20]),
              self.candidate("b","s2",primary_value=4,max_additional_usd=20,scope_cap_usd=20,ad_cap_usd=20,marginal_primary_values=[4,4,4,4])]
        allocations,left=allocate_budget(rows,40,increment_usd=10)
        self.assertEqual({x["ad_variant_id"]:x["allocation_usd"] for x in allocations},{"a":20,"b":20})
        self.assertEqual(left,0)

    def test_missing_metric_or_ineligible_not_funded(self):
        rows=[self.candidate("missing","s",primary_value=None),self.candidate("ineligible","s",eligible=False)]
        allocations,left=allocate_budget(rows,25)
        self.assertEqual(allocations,[]); self.assertEqual(left,25)

    def test_duplicate_pair_rejected(self):
        row=self.candidate("a","s")
        with self.assertRaises(ValueError): allocate_budget([row,row],20)

    def test_budget_remainder_below_minimum_increment_stays_unspent(self):
        row=self.candidate("a","s",max_additional_usd=7,scope_cap_usd=7,ad_cap_usd=7)
        allocations,left=allocate_budget([row],5,increment_usd=3)
        self.assertEqual(allocations[0]["allocation_usd"],3)
        self.assertEqual(left,2)

if __name__=="__main__": unittest.main()
