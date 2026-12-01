"""Tests for deterministic learner-facing prompt templates."""

from __future__ import annotations

import unittest

from src.prompts import build_study_prompt, build_unknown_term_message


class UnknownMessageTests(unittest.TestCase):
    def test_unknown_message_is_explicit_without_suggestions(self) -> None:
        message = build_unknown_term_message("quantum compiler", [])
        self.assertIn("'quantum compiler' is not in the reviewed glossary", message)
        self.assertIn("No definition was generated", message)
        self.assertNotIn("Did you mean", message)

    def test_unknown_message_lists_suggestions(self) -> None:
        message = build_unknown_term_message("algoritm", ["algorithm"])
        self.assertIn("Did you mean: algorithm?", message)


class StudyPromptTests(unittest.TestCase):
    def test_prompt_includes_reviewed_scope_and_level(self) -> None:
        prompt = build_study_prompt("algorithm", "beginner")
        self.assertIn("reviewed glossary entry", prompt)
        self.assertIn("beginner learner", prompt)
        self.assertIn("Do not add facts", prompt)
        self.assertNotIn("worked example", prompt)

    def test_prompt_uses_correct_article(self) -> None:
        self.assertIn("a beginner learner", build_study_prompt("algorithm", "beginner"))
        self.assertIn("an intermediate learner", build_study_prompt("algorithm", "intermediate"))
        self.assertIn("an advanced learner", build_study_prompt("algorithm", "advanced"))

    def test_prompt_includes_reviewed_example_title(self) -> None:
        prompt = build_study_prompt("algorithm", "beginner", "Sorting three numbers")
        self.assertIn("reviewed example 'Sorting three numbers'", prompt)

    def test_prompt_is_deterministic(self) -> None:
        first = build_study_prompt("algorithm", "beginner", "Sorting three numbers")
        second = build_study_prompt("algorithm", "beginner", "Sorting three numbers")
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
