import unittest

from campaigniq.optimizer import allocate_budget
from campaigniq.metrics import cost_per_outcome, rate_percent


def candidate(ad, scope, **kwargs):
    row = {
        "ad_variant_id": ad, "scope_id": scope, "eligible": True,
        "secondary_meets_limit": True, "primary_value": 2,
        "max_additional_usd": 100,
    }
    row.update(kwargs)
    return row


class OptimizerTests(unittest.TestCase):
    def test_guardrail_blocks_candidate(self):
        candidates = [
            candidate("a1", "s1", secondary_meets_limit=False),
            candidate("a2", "s1", primary_value=5, max_additional_usd=30,
                      scope_cap_usd=30, ad_cap_usd=30),
        ]
        allocations, left = allocate_budget(candidates, 50)
        self.assertEqual(allocations[0]["ad_variant_id"], "a2")
        self.assertEqual(allocations[0]["allocation_usd"], 30)
        self.assertEqual(left, 20)

    def test_unverified_guardrail_is_not_funded(self):
        allocations, left = allocate_budget(
            [candidate("a", "s", secondary_meets_limit=None)], 20
        )
        self.assertEqual(allocations, [])
        self.assertEqual(left, 20)

    def test_campaign_cap_is_enforced_across_scopes(self):
        rows = [
            candidate("a1", "s1", campaign_id="c1", campaign_cap_usd=7),
            candidate("a2", "s2", campaign_id="c1", campaign_cap_usd=7),
        ]
        allocations, left = allocate_budget(rows, 20, increment_usd=1)
        self.assertEqual(sum(x["allocation_usd"] for x in allocations), 7)
        self.assertEqual(left, 13)

    def test_scope_cap_is_shared_across_ads(self):
        rows = [
            candidate("a1", "s1", scope_cap_usd=5),
            candidate("a2", "s1", scope_cap_usd=5),
        ]
        allocations, left = allocate_budget(rows, 20, increment_usd=1)
        self.assertEqual(sum(x["allocation_usd"] for x in allocations), 5)
        self.assertEqual(left, 15)

    def test_uncertainty_shrinks_allocation_priority(self):
        rows = [
            candidate("uncertain", "s1", primary_value=1, confidence=0.1),
            candidate("reliable", "s2", primary_value=2, confidence=1.0),
        ]
        allocations, _ = allocate_budget(rows, 1, increment_usd=1,
                                         diminishing_returns=0)
        self.assertEqual(allocations[0]["ad_variant_id"], "reliable")

    def test_duplicate_candidate_fails_closed(self):
        rows = [candidate("a", "s"), candidate("a", "s")]
        with self.assertRaises(ValueError):
            allocate_budget(rows, 10)

    def test_money_inputs_reject_nan_and_negative_values(self):
        with self.assertRaises(ValueError):
            allocate_budget([candidate("a", "s")], float("nan"))
        with self.assertRaises(ValueError):
            allocate_budget([candidate("a", "s", max_additional_usd=-1)], 10)

    def test_metric_helpers(self):
        self.assertEqual(cost_per_outcome(100, 20), 5.0)
        self.assertEqual(rate_percent(2, 20), 10.0)


if __name__ == "__main__":
    unittest.main()
