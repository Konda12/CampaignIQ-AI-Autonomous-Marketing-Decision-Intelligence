import csv
import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path


def load_tool(name):
    path = Path(__file__).parents[1] / "tools" / "orchestrate-kit" / (name + ".py")
    spec = importlib.util.spec_from_file_location("campaigniq_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit = load_tool("submission_audit").audit
FIELDS = load_tool("submission_audit").FIELDS
lint_text = load_tool("transcript_lint").lint_text
package = load_tool("package_submission").package


class OrchestrateKitTests(unittest.TestCase):
    def test_audit_flags_hold_all_scaffold_without_calling_it_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            requests = root / "requests.csv"
            output = root / "output.csv"
            with requests.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["case_id", "budget_usd"])
                writer.writeheader()
                writer.writerow({"case_id": "c1", "budget_usd": "100"})
            row = {
                "case_id": "c1", "allocations_json": "[]",
                "unallocated_budget_usd": "100", "decision_metrics_json": "[]",
                "creative_recommendations_json": "[]", "comparisons_json": "[]",
                "evidence_refs_json": '[{"source_id":"brief"}]', "rationale": "Hold pending evidence.",
            }
            with output.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow(row)
            result = audit(requests, output)
            self.assertTrue(result["passed_structural_checks"])
            self.assertEqual(result["empty_allocation_case_count"], 1)
            self.assertTrue(any("conservative scaffold" in w for w in result["warnings"]))

    def test_audit_detects_budget_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "r.csv").write_text("case_id,budget_usd\\nc1,100\\n")
            row = ["c1", '[{"allocation_usd":25}]', "80", "[]", "[]", "[]", "[]", "test"]
            with (root / "o.csv").open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(FIELDS)
                writer.writerow(row)
            result = audit(root / "r.csv", root / "o.csv")
            self.assertFalse(result["passed_structural_checks"])
            self.assertTrue(any("budget mismatch" in x for x in result["issues"]))

    def test_transcript_linter_detects_credential(self):
        result = lint_text("api_key = AKIA1234567890ABCDEF")
        self.assertFalse(result["passed"])

    def test_transcript_linter_warns_on_unsubstantiated_rank_claim(self):
        result = lint_text("We guarantee top 100")
        self.assertTrue(result["passed"])
        self.assertTrue(result["warnings"])

    def test_packager_requires_all_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = package(root, root / "bundle.zip")
            self.assertFalse(result["passed"])

    def test_packager_creates_only_expected_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("code.zip", "output.csv", "chat_transcript.zip",
                         "evaluation/evaluation.md", "evaluation/usage_report.md"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder")
            result = package(root, root / "submission_bundle.zip")
            self.assertTrue(result["passed"])
            with zipfile.ZipFile(root / "submission_bundle.zip") as archive:
                self.assertEqual(len(archive.namelist()), 5)


if __name__ == "__main__":
    unittest.main()
