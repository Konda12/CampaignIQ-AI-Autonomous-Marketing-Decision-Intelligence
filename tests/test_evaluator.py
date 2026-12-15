import csv, sqlite3, tempfile, unittest
from pathlib import Path
from campaigniq.evaluator import evaluate

class EvaluatorTests(unittest.TestCase):
    def test_missing_output_case_is_failed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for db, ddl in [
                ("case_scopes.sqlite","CREATE TABLE case_scopes (scope_id TEXT, case_id TEXT, eligible INTEGER, max_spend_usd REAL)"),
                ("ads.sqlite","CREATE TABLE ads (ad_id TEXT, ad_source TEXT, campaign_id TEXT)"),
                ("ad_limits.sqlite","CREATE TABLE ad_limits (scope_id TEXT, ad_id TEXT, effective_on TEXT, reported_on TEXT, max_spend_usd REAL)")
            ]:
                con=sqlite3.connect(root/db); con.execute(ddl); con.commit(); con.close()
            req=root/"requests.csv"; out=root/"out.csv"
            req.write_text("case_id,campaign_id,as_of,budget_usd\nc1,camp,2026-01-01,10\n")
            out.write_text("case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale\n")
            result=evaluate(req,out,root)
            self.assertEqual(result["fail"],1)
            self.assertEqual(result["missing"],1)

if __name__=="__main__": unittest.main()
