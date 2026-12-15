import unittest

from campaigniq.creative_evidence import build_comparisons, build_creative_recommendations, propose_followup_test


class CreativeEvidenceTests(unittest.TestCase):
    def test_randomized_ab_comparison_uses_only_cutoff_visible_outcomes(self):
        request = {"as_of": "2026-06-10", "success_event": "purchase", "objective": "cost_per_outcome"}
        deliveries = [
            {"delivery_id": "d1", "spend_usd": 100},
            {"delivery_id": "d2", "spend_usd": 80},
        ]
        ab_tests = [
            {"comparison_id": "cmp1", "arm_id": "A", "delivery_id": "d1",
             "assignment_method": "assigned randomly", "reported_on": "2026-06-01",
             "changed_element": "control", "held_fixed": "audience and placement"},
            {"comparison_id": "cmp1", "arm_id": "B", "delivery_id": "d2",
             "assignment_method": "randomized assignment", "reported_on": "2026-06-01",
             "changed_element": "treatment", "held_fixed": "audience and placement"},
            {"comparison_id": "cmp1", "arm_id": "C", "delivery_id": "d2",
             "assignment_method": "randomized assignment", "reported_on": "2026-06-11"},
        ]
        outcomes = [
            {"delivery_id": "d1", "event": "purchase", "stage": "outcome",
             "reported_on": "2026-06-05", "measurement_definition": "Final unique qualifying outcomes",
             "report_id": "r1", "count": 10},
            {"delivery_id": "d2", "event": "purchase", "stage": "outcome",
             "reported_on": "2026-06-05", "measurement_definition": "Final unique qualifying outcomes",
             "report_id": "r2", "count": 20},
            {"delivery_id": "d2", "event": "purchase", "stage": "outcome",
             "reported_on": "2026-06-12", "measurement_definition": "Final unique qualifying outcomes",
             "report_id": "future", "count": 200},
        ]
        comparisons, evidence = build_comparisons(request, deliveries, outcomes, ab_tests)
        self.assertEqual(len(comparisons), 1)
        result = comparisons[0]
        self.assertEqual([a["arm_id"] for a in result["arms"]], ["A", "B"])
        self.assertEqual(result["observed_winner_arm_id"], "B")
        self.assertEqual(result["arms"][1]["confirmed_outcomes"], 20)
        self.assertNotIn("future", str(evidence))
        self.assertEqual(result["statistical_significance"], "not_assessed")

    def test_video_recommendation_uses_reported_segment_metrics_and_cutoff(self):
        request = {"as_of": "2026-06-10"}
        deliveries = [{"delivery_id": "d1", "ad_id": "ad1"}]
        ads = [{"ad_id": "ad1", "brand": "Example", "media_path": "asset.mp4"}]
        segments = [
            {"segment_report_id": "s1", "delivery_id": "d1", "reported_on": "2026-06-01",
             "segment_start_ms": 0, "segment_end_ms": 3000,
             "playbacks_at_start": 1000, "playbacks_at_end": 500, "cta_clicks": 10},
            {"segment_report_id": "s2", "delivery_id": "d1", "reported_on": "2026-06-01",
             "segment_start_ms": 3000, "segment_end_ms": 4000,
             "playbacks_at_start": 500, "playbacks_at_end": 400, "cta_clicks": 25},
            {"segment_report_id": "future", "delivery_id": "d1", "reported_on": "2026-06-11",
             "segment_start_ms": 4000, "segment_end_ms": 5000,
             "playbacks_at_start": 400, "playbacks_at_end": 390, "cta_clicks": 100},
        ]
        recommendations, evidence = build_creative_recommendations(request, deliveries, ads, segments)
        self.assertEqual(len(recommendations), 1)
        self.assertEqual(recommendations[0]["best_observed_cta_segment"]["segment_report_id"], "s2")
        self.assertEqual(recommendations[0]["lowest_retention_segment"]["segment_report_id"], "s1")
        self.assertNotIn("future", str(evidence))
        self.assertIn("do not identify the visual content", recommendations[0]["recommendation"])


    def test_followup_proposal_uses_observed_segment_and_holds_other_factors_fixed(self):
        request={"question":"Propose a follow-up test","objective":"cost_per_outcome",
                 "secondary_metric":"return_rate","secondary_operator":"<=","secondary_limit_pct":8}
        recommendations=[{"best_observed_cta_segment":{"start_ms":3000,"end_ms":5000,
                           "segment_report_id":"segment_7"}}]
        got=propose_followup_test(request,recommendations)
        self.assertEqual(got["status"],"proposed")
        self.assertIn("3.0-5.0s",got["arms"][1])
        self.assertIn("audience",got["held_fixed"])
        self.assertEqual(got["source_id"],"segment_7")

if __name__ == "__main__":
    unittest.main()

