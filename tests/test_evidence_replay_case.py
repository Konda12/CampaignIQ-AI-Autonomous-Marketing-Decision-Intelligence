"""Regression case inspired by evidence-cutoff reconstruction patterns.

This adapts the *method* used in the October Ghost Data challenge (reconstruct
what was knowable at an audit cutoff) to CampaignIQ's separate campaign domain.
It does not import deletion-task data or claim to be an official challenge case.
"""
import unittest

from campaigniq.metrics import classify_report, cost_per_outcome
from campaigniq.optimizer import allocate_budget


class EvidenceReplayRegressionTests(unittest.TestCase):
    def test_future_better_performance_report_cannot_win_allocation(self):
        cutoff = "2026-12-13"
        reports = [
            {
                "report_id": "confirmed-before-cutoff",
                "ad_variant_id": "ad-verified",
                "scope_id": "scope-main",
                "published_at": "2026-12-12",
                "expected_at": "2026-12-12",
                "spend_usd": 100,
                "outcomes": 20,
            },
            {
                "report_id": "better-but-not-yet-published",
                "ad_variant_id": "ad-future",
                "scope_id": "scope-main",
                "published_at": None,
                "expected_at": "2026-12-15",
                "spend_usd": 10,
                "outcomes": 20,
            },
        ]

        visible, pending = classify_report(reports, cutoff)
        self.assertEqual(
            [row["report_id"] for row in visible],
            ["confirmed-before-cutoff"],
        )
        self.assertEqual(
            [row["report_id"] for row in pending],
            ["better-but-not-yet-published"],
        )

        # Build candidates only from evidence visible at the decision cutoff.
        candidates = []
        for report in visible:
            cpa = cost_per_outcome(report["spend_usd"], report["outcomes"])
            candidates.append({
                "ad_variant_id": report["ad_variant_id"],
                "scope_id": report["scope_id"],
                "eligible": True,
                "secondary_meets_limit": True,
                "primary_value": cpa,
                "max_additional_usd": 25,
                "scope_cap_usd": 25,
                "ad_cap_usd": 25,
                "confidence": 1.0,
            })

        allocations, unallocated = allocate_budget(
            candidates, 25, increment_usd=1, diminishing_returns=0
        )
        self.assertEqual(
            [item["ad_variant_id"] for item in allocations],
            ["ad-verified"],
        )
        self.assertEqual(allocations[0]["allocation_usd"], 25)
        self.assertEqual(unallocated, 0)
        self.assertNotIn("ad-future", [item["ad_variant_id"] for item in allocations])

    def test_no_visible_report_means_no_funding(self):
        reports = [{
            "report_id": "not-yet-published",
            "published_at": None,
            "expected_at": "2026-12-15",
            "spend_usd": 1,
            "outcomes": 10,
        }]
        visible, pending = classify_report(reports, "2026-12-13")
        self.assertEqual(visible, [])
        self.assertEqual(len(pending), 1)

        allocations, unallocated = allocate_budget([], 30)
        self.assertEqual(allocations, [])
        self.assertEqual(unallocated, 30)


if __name__ == "__main__":
    unittest.main()
