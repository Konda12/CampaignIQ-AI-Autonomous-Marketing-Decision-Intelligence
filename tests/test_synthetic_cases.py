import json
import unittest
from pathlib import Path

from campaigniq.optimizer import allocate_budget


FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_campaign_cases.json"


class SyntheticCampaignRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]

    def test_all_synthetic_scenarios(self):
        for case in self.cases:
            with self.subTest(case_id=case["id"], scenario=case["name"]):
                allocations, unallocated = allocate_budget(
                    case["candidates"],
                    case["budget_usd"],
                    objective=case.get("objective", "cost_per_outcome"),
                    increment_usd=case.get("increment_usd", 1),
                )
                self.assertEqual(allocations, case["expected"])
                self.assertAlmostEqual(unallocated, case["unallocated_usd"], places=2)
                spent = sum(item["allocation_usd"] for item in allocations)
                self.assertAlmostEqual(
                    spent + unallocated, case["budget_usd"], places=2
                )

    def test_fixture_is_explicitly_synthetic(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertIn("not official", fixture["note"].lower())


if __name__ == "__main__":
    unittest.main()
