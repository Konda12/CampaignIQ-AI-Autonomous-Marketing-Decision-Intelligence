import unittest

from campaigniq.metrics import (
    classify_report,
    cost_per_outcome,
    rate_percent,
    visible_by_cutoff,
)


class SyntheticEvidenceCutoffTests(unittest.TestCase):
    def test_future_published_report_is_not_visible(self):
        row = {"published_at": "2026-12-14", "expected_at": "2026-12-14"}
        self.assertFalse(visible_by_cutoff(row, "2026-12-13"))

    def test_published_on_cutoff_is_visible(self):
        row = {"published_at": "2026-12-13"}
        self.assertTrue(visible_by_cutoff(row, "2026-12-13"))

    def test_pending_report_is_separated_from_visible_evidence(self):
        rows = [
            {"id": "old", "published_at": "2026-12-12", "expected_at": "2026-12-12"},
            {"id": "future", "published_at": None, "expected_at": "2026-12-15"},
        ]
        visible, pending = classify_report(rows, "2026-12-13")
        self.assertEqual([r["id"] for r in visible], ["old"])
        self.assertEqual([r["id"] for r in pending], ["future"])

    def test_zero_outcomes_do_not_create_fake_cpa(self):
        self.assertIsNone(cost_per_outcome(100, 0))

    def test_zero_denominator_does_not_create_fake_rate(self):
        self.assertIsNone(rate_percent(3, 0))


if __name__ == "__main__":
    unittest.main()
