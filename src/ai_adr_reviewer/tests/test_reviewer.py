import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_adr_reviewer.cli import main, run_review
from ai_adr_reviewer.llm import OpenAICompatibleProvider
from ai_adr_reviewer.models import Severity
from ai_adr_reviewer.parsers import filter_and_truncate_diff, parse_adr_sections
from ai_adr_reviewer.reporter import render_json, render_markdown
from ai_adr_reviewer.rules import evaluate_adr, evaluate_diff


class TestParsersAndRules(unittest.TestCase):
    def test_parse_adr_sections_extracts_headings(self) -> None:
        md = "# ADR-0001\n## Context\nNeed async.\n## Decision\nUse SQS.\n## Consequences\nAt-least-once."
        sections = parse_adr_sections(md)
        self.assertIn("context", sections)
        self.assertIn("decision", sections)
        self.assertIn("consequences", sections)

    def test_evaluate_adr_flags_missing_required_sections_and_finops(self) -> None:
        md = "# ADR-0009\n## Context\nDeploy EKS on AWS."
        findings = evaluate_adr(md, "docs/adr/0009.md")
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("ADR-001", rule_ids)
        self.assertIn("ADR-003", rule_ids)

    def test_filter_and_truncate_diff_strips_lockfiles_and_respects_budget(self) -> None:
        diff = (
            "diff --git a/go.sum b/go.sum\n+some noisy hash\n"
            "diff --git a/src/app.py b/src/app.py\n+print('hello world')\n"
        )
        filtered, truncated = filter_and_truncate_diff(diff, max_chars=25)
        self.assertNotIn("go.sum", filtered)
        self.assertTrue(truncated)

    def test_evaluate_diff_detects_secret_and_wildcard_iam(self) -> None:
        diff = (
            "diff --git a/infra/main.tf b/infra/main.tf\n"
            "+++ b/infra/main.tf\n"
            "@@ -1,2 +1,6 @@\n"
            '+  api_key = "supersecret123"\n'
            '+  actions = ["*"]\n'
            '+  resources = ["*"]\n'
            '+  cidr_blocks = ["0.0.0.0/0"]\n'
        )
        findings = evaluate_diff(diff)
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("SEC-001", rule_ids)
        self.assertIn("SEC-002", rule_ids)
        self.assertIn("SEC-003", rule_ids)
        self.assertTrue(any(f.severity == Severity.CRITICAL for f in findings))


class TestCliAndReporters(unittest.TestCase):
    def test_run_review_mock_mode_and_reporters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            adr_file = Path(tmp) / "0001-test.md"
            adr_file.write_text(
                "# ADR\n## Context\nAWS SQS\n## Decision\nUse SQS ($1/mo)\n## Alternatives Considered\nKafka\n## Consequences\nSimple.",
                encoding="utf-8",
            )
            result = run_review([adr_file], diff_text="", mode="mock")
            self.assertEqual(result.critical_count, 0)
            self.assertGreater(result.estimated_tokens, 0)

            md_out = render_markdown(result)
            self.assertIn("## AI-ADR Architecture Review", md_out)

            json_out = json.loads(render_json(result))
            self.assertEqual(json_out["mode"], "mock")
            self.assertEqual(json_out["counts"]["critical"], 0)

    def test_cli_fail_on_critical_returns_exit_code_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            adr_file = Path(tmp) / "bad-adr.md"
            adr_file.write_text("# Bad ADR\nNo sections at all.", encoding="utf-8")
            out_file = Path(tmp) / "report.md"

            exit_code = main(
                ["--adr", str(adr_file), "--mode", "rules", "--output", str(out_file), "--fail-on-critical"]
            )
            self.assertEqual(exit_code, 2)
            self.assertTrue(out_file.is_file())

    def test_openai_compatible_provider_parses_valid_and_rejects_malformed_response(self) -> None:
        provider = OpenAICompatibleProvider(api_key="test-key")
        valid_payload = json.dumps(
            {
                "usage": {"total_tokens": 321},
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "summary": "Looks solid.",
                                    "findings": [
                                        {
                                            "rule_id": "AI-001",
                                            "severity": "WARNING",
                                            "dimension": "Observability",
                                            "title": "Add trace IDs",
                                            "detail": "Propagate X-Correlation-Id.",
                                        }
                                    ],
                                }
                            )
                        }
                    }
                ],
            }
        ).encode("utf-8")

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with patch("urllib.request.urlopen", return_value=_FakeResp(valid_payload)):
            findings, summary, tokens = provider.review("review this ADR")
            self.assertEqual(tokens, 321)
            self.assertEqual(summary, "Looks solid.")
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].severity, Severity.WARNING)

        with patch("urllib.request.urlopen", return_value=_FakeResp(b'{"choices": []}')):
            with self.assertRaises(RuntimeError):
                provider.review("review this ADR")


if __name__ == "__main__":
    unittest.main()
