import unittest
from campaigniq.request_intent import parse_request_intent

class RequestIntentTests(unittest.TestCase):
    def test_signed_contribution_and_product_instructions(self):
        row = {"case_id":"case_36","campaign_id":"campaign_02","question":
            "Use signed contribution per qualifying unit: $22 for ad_09 and $25 for ad_11. Count fulfilled units.",
            "objective":"net_value"}
        got = parse_request_intent(row)
        self.assertEqual(got["signed_contribution_per_unit_usd_by_ad"], {"ad_09":22.0,"ad_11":25.0})
        self.assertTrue(got["directives"]["requires_product_or_unit_level_value"])
        self.assertTrue(got["directives"]["requires_fulfillment_confirmation"])

    def test_block_and_reference_constraints(self):
        row = {"case_id":"case_54","question":
            "Use delivery_1963. Book at most one complete block. No partial blocks. Require at least 9 confirmed outcomes."}
        got = parse_request_intent(row)
        self.assertEqual(got["referenced_delivery_ids"], ["delivery_1963"])
        self.assertTrue(got["directives"]["no_partial_blocks"])
        self.assertEqual(got["minimum_confirmed_outcomes"], 9)

    def test_creative_test_and_peer_directives(self):
        row = {"case_id":"case_71","question":
            "Inspect actual clips and cite timestamp. Report both arms. Propose a follow-up test."}
        got = parse_request_intent(row)
        self.assertTrue(got["directives"]["requires_visual_inspection"])
        self.assertTrue(got["directives"]["requires_completed_ab_review"])
        self.assertTrue(got["directives"]["requires_future_test_proposal"])

if __name__ == "__main__":
    unittest.main()
