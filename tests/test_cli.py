"""Tests for the command line interface."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.cli import main
from tests.helpers import (
    SAMPLE_GLOSSARY_PATH,
    make_glossary,
    raw_term,
    write_json,
)


def run_cli(arguments: list[str]) -> tuple[int, str, str]:
    output = io.StringIO()
    errors = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        code = main(arguments)
    return code, output.getvalue(), errors.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_no_command_prints_help(self) -> None:
        code, output, errors = run_cli([])
        self.assertEqual(code, 0)
        self.assertIn("usage:", output)
        self.assertEqual(errors, "")

    def test_glossary_lists_terms(self) -> None:
        code, output, errors = run_cli(["glossary"])
        self.assertEqual(code, 0)
        self.assertIn("Terms: 12", output)
        self.assertIn("- algorithm [T001]", output)
        self.assertEqual(errors, "")

    def test_lookup_found_json(self) -> None:
        code, output, errors = run_cli(
            ["lookup", "algorithm", "--level", "beginner", "--json"]
        )
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["status"], "found")
        self.assertEqual(payload["definition"]["level"], "beginner")
        self.assertEqual(errors, "")

    def test_lookup_alias(self) -> None:
        code, output, _ = run_cli(
            ["lookup", "application programming interface", "--level", "intermediate"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Term: API", output)

    def test_lookup_unknown_exits_one_without_definition(self) -> None:
        code, output, _ = run_cli(
            ["lookup", "quantum compiler", "--level", "beginner", "--json"]
        )
        self.assertEqual(code, 1)
        payload = json.loads(output)
        self.assertEqual(payload["status"], "not_found")
        self.assertIsNone(payload["definition"])
        self.assertIn("No definition was generated", payload["message"])

    def test_lookup_invalid_level_exits_two(self) -> None:
        code, output, errors = run_cli(
            ["lookup", "algorithm", "--level", "expert"]
        )
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("Error:", errors)
        self.assertIn("Learner level", errors)

    def test_example_found(self) -> None:
        code, output, _ = run_cli(["example", "debugging"])
        self.assertEqual(code, 0)
        self.assertIn("Fixing an off-by-one error", output)
        self.assertIn("Steps:", output)

    def test_example_unknown_exits_one(self) -> None:
        code, output, _ = run_cli(["example", "quantum compiler"])
        self.assertEqual(code, 1)
        self.assertIn("none available", output)
        self.assertIn("none were generated", output)

    def test_feedback_known_term_is_stored_locally(self) -> None:
        code, output, errors = run_cli(
            [
                "feedback",
                "algorithm",
                "--rating",
                "helpful",
                "--comment",
                "Clear example.",
                "--feedback-dir",
                str(self.root / "feedback"),
                "--json",
            ]
        )
        self.assertEqual(code, 0)
        self.assertEqual(errors, "")
        payload = json.loads(output)
        self.assertEqual(payload["status"], "stored")
        self.assertEqual(payload["feedback"]["term_status"], "found")
        self.assertTrue((self.root / "feedback" / "feedback.jsonl").is_file())

    def test_feedback_unknown_term_is_stored_locally(self) -> None:
        code, output, _ = run_cli(
            [
                "feedback",
                "quantum compiler",
                "--rating",
                "not_helpful",
                "--feedback-dir",
                str(self.root / "feedback"),
                "--json",
            ]
        )
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["feedback"]["term_status"], "not_found")
        self.assertIsNone(payload["feedback"]["term_id"])

    def test_feedback_invalid_rating_exits_two(self) -> None:
        code, output, errors = run_cli(
            [
                "feedback",
                "algorithm",
                "--rating",
                "maybe",
                "--feedback-dir",
                str(self.root / "feedback"),
            ]
        )
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("rating", errors)

    def test_validate_clean_glossary(self) -> None:
        code, output, _ = run_cli(["validate"])
        self.assertEqual(code, 0)
        self.assertIn("Validation: ready", output)
        self.assertIn("No issues found.", output)

    def test_validate_unreviewed_glossary_exits_one(self) -> None:
        glossary = make_glossary(
            [raw_term()],
            course={"review_status": "draft"},
        )
        path = write_json(self.root / "draft.json", glossary)
        code, output, _ = run_cli(["validate", "--glossary", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("Validation: needs review", output)
        self.assertIn("glossary_not_reviewed", output)

    def test_missing_glossary_exits_two(self) -> None:
        code, output, errors = run_cli(
            ["glossary", "--glossary", str(self.root / "missing.json")]
        )
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("Glossary file not found", errors)

    def test_json_error_output(self) -> None:
        code, output, _ = run_cli(
            [
                "glossary",
                "--glossary",
                str(self.root / "missing.json"),
                "--json",
            ]
        )
        self.assertEqual(code, 2)
        payload = json.loads(output)
        self.assertEqual(payload["error"], "glossary_error")
        self.assertIn("message", payload)

    def test_custom_config_path(self) -> None:
        payload = {
            "glossary": {"default_path": str(SAMPLE_GLOSSARY_PATH)},
        }
        path = write_json(self.root / "config.json", payload)
        code, output, _ = run_cli(["glossary", "--config", str(path)])
        self.assertEqual(code, 0)
        self.assertIn("Terms: 12", output)


if __name__ == "__main__":
    unittest.main()
