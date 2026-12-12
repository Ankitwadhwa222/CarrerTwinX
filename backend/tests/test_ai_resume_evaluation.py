import json
import unittest
from io import StringIO
from unittest.mock import patch

from app.core.ai_resume_evaluation import EVALUATION_CASES, main, run_evaluation
from app.core.ai_resume_extractor import AIProviderError


class FixtureProvider:
    model = "fixture-model"

    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.received_text = []

    def extract_resume_skills(self, text, _available_skills):
        self.received_text.append(text)
        output = next(self.outputs)
        if isinstance(output, Exception):
            raise output
        return output


class AIResumeEvaluationTests(unittest.TestCase):
    def test_reports_aggregate_metrics_without_emitting_resume_text(self):
        provider = FixtureProvider(
            [
                [{"id": "python"}, {"id": "sql_relational"}],
                [{"id": "linux_git"}, {"id": "docker"}],
                [],
                [{"id": "python"}],
            ]
        )

        report = run_evaluation(provider)

        self.assertEqual(len(provider.received_text), len(EVALUATION_CASES))
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(report["failed_case_count"], 0)
        self.assertEqual(report["counts"]["true_positive"], 4)
        self.assertEqual(report["counts"]["false_positive"], 1)
        self.assertEqual(report["counts"]["false_negative"], 0)
        self.assertEqual(report["precision"], 0.8)
        self.assertEqual(report["recall"], 1.0)
        self.assertEqual(report["f1"], 0.8889)
        self.assertNotIn("resume_text", report)
        self.assertNotIn("received_text", report)
        self.assertNotIn(provider.received_text[0], str(report))

    def test_command_reports_metrics_without_sending_resume_text_to_output(self):
        provider = FixtureProvider(
            [
                [{"id": "python"}, {"id": "sql_relational"}],
                [{"id": "linux_git"}, {"id": "docker"}],
                [],
                [],
            ]
        )
        output = StringIO()
        with patch(
            "app.core.ai_resume_evaluation.get_ai_provider", return_value=provider
        ), patch("sys.stdout", output):
            exit_code = main()

        report = json.loads(output.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(report["f1"], 1.0)
        self.assertNotIn("Built backend services", output.getvalue())

    def test_command_requires_a_configured_provider(self):
        error_output = StringIO()
        with patch("app.core.ai_resume_evaluation.get_ai_provider", return_value=None), patch(
            "sys.stderr", error_output
        ):
            exit_code = main()

        self.assertEqual(exit_code, 2)
        self.assertIn("CAREERTWIN_LLM_API_KEY", error_output.getvalue())

    def test_provider_errors_are_counted_without_storing_case_text(self):
        provider = FixtureProvider(
            [
                AIProviderError("Provider returned invalid evidence."),
                [],
                [],
                [],
            ]
        )

        report = run_evaluation(provider)

        self.assertEqual(report["failed_case_count"], 1)
        self.assertEqual(report["failures"][0]["case_id"], "explicit_backend_skills")
        self.assertEqual(report["counts"]["false_negative"], 4)
        self.assertEqual(report["recall"], 0.0)
        self.assertNotIn("Built backend services", str(report))


if __name__ == "__main__":
    unittest.main()
