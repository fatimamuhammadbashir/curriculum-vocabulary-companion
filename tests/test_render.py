"""Tests for text and JSON rendering."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from src.feedback import capture_feedback
from src.render import (
    render_examples,
    render_feedback,
    render_glossary,
    render_lookup,
    render_validation,
    to_json,
)
from src.retrieval import (
    get_worked_examples,
    glossary_summary,
    lookup_term,
)
from tests.helpers import load_sample_glossary, make_config, make_glossary, raw_term


class LookupRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_found_lookup_renders_reviewed_content(self) -> None:
        result = lookup_term(self.glossary, "algorithm", level="beginner", config=self.config)
        text = render_lookup(result)
        self.assertIn("Term: algorithm", text)
        self.assertIn("Status: found", text)
        self.assertIn("Definition (beginner, exact)", text)
        self.assertIn("An algorithm is a finite set of clear steps.", text)
        self.assertIn("Learning hint:", text)
        self.assertIn("Sorting three numbers", text)
        self.assertIn("Study prompt:", text)
        self.assertIn("Review: reviewed by", text)

    def test_unknown_lookup_is_explicit_and_has_no_definition(self) -> None:
        result = lookup_term(self.glossary, "quantum compiler", config=self.config)
        text = render_lookup(result)
        self.assertIn("Status: not_found", text)
        self.assertIn("Definition: not available", text)
        self.assertIn("No definition was generated", text)
        self.assertNotIn("Definition (", text)

    def test_unknown_lookup_renders_suggestions(self) -> None:
        result = lookup_term(self.glossary, "algoritm", config=self.config)
        text = render_lookup(result)
        self.assertIn("Suggestions: algorithm", text)

    def test_ambiguous_lookup_renders_candidates(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["shared"]),
                raw_term(term_id="T002", term="beta", aliases=["shared"]),
            ]
        )
        result = lookup_term(glossary, "shared", config=self.config)
        text = render_lookup(result)
        self.assertIn("Status: ambiguous", text)
        self.assertIn("Candidate entries:", text)
        self.assertIn("alpha [T001]", text)

    def test_definition_unavailable_renders_hint(self) -> None:
        glossary = make_glossary(
            [raw_term(definitions={"advanced": "A short advanced definition."})]
        )
        result = lookup_term(glossary, "alpha", level="beginner", config=self.config)
        text = render_lookup(result)
        self.assertIn("Definition: not available", text)
        self.assertIn("Learning hint: A short learning hint.", text)


class ExampleRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_examples_render_steps(self) -> None:
        result = get_worked_examples(self.glossary, "debugging", config=self.config)
        text = render_examples(result)
        self.assertIn("Example 1: Fixing an off-by-one error", text)
        self.assertIn("Scenario:", text)
        self.assertIn("1. Reproduce the output", text)
        self.assertIn("Takeaway:", text)

    def test_unavailable_examples_are_explicit(self) -> None:
        glossary = make_glossary([raw_term(examples=[])])
        result = get_worked_examples(glossary, "alpha", config=self.config)
        text = render_examples(result)
        self.assertIn("Status: examples_unavailable", text)
        self.assertIn("Worked examples: none available", text)
        self.assertIn("none were generated", text)


class OtherRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_glossary_rendering(self) -> None:
        text = render_glossary(glossary_summary(self.glossary))
        self.assertIn("Course: Foundations of Computing", text)
        self.assertIn("Terms: 12", text)
        self.assertIn("- algorithm [T001]", text)

    def test_clean_validation_rendering(self) -> None:
        from src.glossary import validate_glossary

        text = render_validation(validate_glossary(self.glossary, self.config))
        self.assertIn("Validation: ready", text)
        self.assertIn("No issues found.", text)

    def test_validation_flags_rendering(self) -> None:
        from src.glossary import validate_glossary

        glossary = make_glossary(
            [raw_term(learning_hint="", examples=[])],
            course={"review_status": "draft"},
        )
        text = render_validation(validate_glossary(glossary, self.config))
        self.assertIn("Validation: needs review", text)
        self.assertIn("[critical]", text)
        self.assertIn("[warning]", text)

    def test_feedback_rendering_is_privacy_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            record = capture_feedback(
                self.glossary,
                "algorithm",
                "helpful",
                comment="Clear.",
                config=self.config,
                storage_dir=Path(temporary),
                now=datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc),
            )
        text = render_feedback(record)
        self.assertIn("Feedback stored:", text)
        self.assertIn("Term status: found", text)
        self.assertIn("Privacy: stored locally", text)
        self.assertIn("no definition text was recorded", text)

    def test_to_json_round_trip(self) -> None:
        payload = {"b": 2, "a": [1, 2]}
        text = to_json(payload)
        self.assertEqual(json.loads(text), payload)
        self.assertIn("\n", text)


if __name__ == "__main__":
    unittest.main()
