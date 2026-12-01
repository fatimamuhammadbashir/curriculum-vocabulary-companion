"""Tests for definition retrieval, level selection, and worked examples."""

from __future__ import annotations

import unittest

from src.errors import InputError
from src.retrieval import (
    get_worked_examples,
    glossary_summary,
    lookup_term,
    resolve_level,
    resolve_term,
    select_definition,
)
from tests.helpers import (
    LEVELS,
    load_sample_glossary,
    make_config,
    make_glossary,
    raw_example,
    raw_term,
)


class ResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_canonical_term_resolves_case_and_punctuation(self) -> None:
        result = resolve_term(self.glossary, "  Algorithm! ")
        self.assertEqual(result["status"], "found")
        self.assertEqual(result["entry"]["term_id"], "T001")

    def test_alias_resolves(self) -> None:
        result = resolve_term(self.glossary, "application programming interface")
        self.assertEqual(result["status"], "found")
        self.assertEqual(result["entry"]["term"], "API")

    def test_invalid_empty_term(self) -> None:
        result = resolve_term(self.glossary, "  ... ")
        self.assertEqual(result["status"], "invalid_term")
        self.assertIn("Enter a term", result["message"])

    def test_non_string_term_is_invalid(self) -> None:
        result = resolve_term(self.glossary, None)  # type: ignore[arg-type]
        self.assertEqual(result["status"], "invalid_term")

    def test_unknown_term_has_no_definition_or_prompt(self) -> None:
        result = lookup_term(self.glossary, "quantum compiler", config=self.config)
        self.assertEqual(result["status"], "not_found")
        self.assertIsNone(result["definition"])
        self.assertIsNone(result["study_prompt"])
        self.assertEqual(result["worked_examples"], [])
        self.assertIn("No definition was generated", result["message"])

    def test_unknown_term_suggests_reviewed_spelling(self) -> None:
        result = lookup_term(self.glossary, "algoritm", config=self.config)
        self.assertEqual(result["status"], "not_found")
        self.assertIn("algorithm", result["suggestions"])
        self.assertIsNone(result["definition"])

    def test_ambiguous_alias_returns_candidates_without_definition(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["shared"]),
                raw_term(term_id="T002", term="beta", aliases=["shared"]),
            ]
        )
        resolution = resolve_term(glossary, "shared")
        self.assertEqual(resolution["status"], "ambiguous")
        self.assertEqual(len(resolution["candidates"]), 2)
        result = lookup_term(glossary, "shared", config=make_config())
        self.assertEqual(result["status"], "ambiguous")
        self.assertIsNone(result["definition"])
        self.assertEqual(len(result["candidates"]), 2)

    def test_resolve_level_accepts_configured_levels(self) -> None:
        self.assertEqual(resolve_level("INTERMEDIATE", self.config), "intermediate")
        self.assertEqual(resolve_level(None, self.config), "beginner")

    def test_resolve_level_rejects_unknown_level(self) -> None:
        with self.assertRaises(InputError) as context:
            resolve_level("expert", self.config)
        self.assertEqual(context.exception.field, "level")

    def test_lookup_rejects_unknown_level(self) -> None:
        with self.assertRaises(InputError):
            lookup_term(self.glossary, "algorithm", level="expert", config=self.config)


class LevelSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_exact_beginner_definition_is_selected(self) -> None:
        result = lookup_term(self.glossary, "algorithm", level="beginner", config=self.config)
        self.assertEqual(result["status"], "found")
        self.assertEqual(result["definition"]["level"], "beginner")
        self.assertEqual(result["definition"]["selection"], "exact")
        self.assertTrue(result["definition"]["meets_readability_rule"])
        self.assertEqual(
            result["definition"]["text"],
            self.glossary["terms"][0]["definitions"]["beginner"],
        )

    def test_exact_intermediate_definition_is_selected(self) -> None:
        result = lookup_term(self.glossary, "algorithm", level="intermediate", config=self.config)
        self.assertEqual(result["definition"]["level"], "intermediate")
        self.assertEqual(result["definition"]["selection"], "exact")

    def test_exact_advanced_definition_is_selected(self) -> None:
        result = lookup_term(self.glossary, "algorithm", level="advanced", config=self.config)
        self.assertEqual(result["definition"]["level"], "advanced")
        self.assertEqual(result["definition"]["selection"], "exact")

    def test_missing_requested_level_falls_back_to_simpler_level(self) -> None:
        glossary = make_glossary(
            [
                raw_term(
                    definitions={
                        "beginner": "A short beginner definition.",
                        "advanced": "A short advanced definition.",
                    }
                )
            ]
        )
        result = lookup_term(glossary, "alpha", level="intermediate", config=self.config)
        self.assertEqual(result["status"], "found")
        self.assertEqual(result["definition"]["level"], "beginner")
        self.assertEqual(result["definition"]["selection"], "simpler_level")
        self.assertIn("No intermediate definition", result["definition"]["note"])

    def test_advanced_readability_failure_falls_back_to_intermediate(self) -> None:
        config = make_config()
        config["readability"]["advanced"]["max_words"] = 4
        glossary = make_glossary(
            [
                raw_term(
                    definitions={
                        "beginner": "A short beginner definition.",
                        "intermediate": "A short intermediate definition.",
                        "advanced": "This advanced definition is deliberately much too long for the configured limit.",
                    }
                )
            ],
            config=config,
        )
        result = lookup_term(glossary, "alpha", level="advanced", config=config)
        self.assertEqual(result["definition"]["level"], "intermediate")
        self.assertEqual(result["definition"]["selection"], "readability_fallback")
        self.assertEqual(
            result["definition"]["text"],
            "A short intermediate definition.",
        )
        self.assertIn("exceeds the configured readability rule", result["definition"]["note"])

    def test_readability_warning_keeps_original_text(self) -> None:
        config = make_config()
        config["readability"]["beginner"]["max_words"] = 2
        long_text = "This beginner definition has far too many words for the configured rule."
        glossary = make_glossary(
            [
                raw_term(
                    definitions={
                        "beginner": long_text,
                        "intermediate": "A short intermediate definition.",
                        "advanced": "A short advanced definition.",
                    }
                )
            ],
            config=config,
        )
        result = lookup_term(glossary, "alpha", level="beginner", config=config)
        self.assertEqual(result["definition"]["level"], "beginner")
        self.assertEqual(result["definition"]["selection"], "readability_warning")
        self.assertFalse(result["definition"]["meets_readability_rule"])
        self.assertEqual(result["definition"]["text"], long_text)
        self.assertIn("does not rewrite it", result["definition"]["note"])

    def test_missing_beginner_definition_is_unavailable(self) -> None:
        glossary = make_glossary(
            [raw_term(definitions={"advanced": "A short advanced definition."})]
        )
        result = lookup_term(glossary, "alpha", level="beginner", config=self.config)
        self.assertEqual(result["status"], "definition_unavailable")
        self.assertIsNone(result["definition"])
        self.assertEqual(result["available_levels"], ["advanced"])
        self.assertIn("No definition was generated", result["message"])

    def test_default_level_comes_from_config(self) -> None:
        config = make_config()
        config["glossary"]["default_learner_level"] = "advanced"
        result = lookup_term(self.glossary, "algorithm", config=config)
        self.assertEqual(result["requested_level"], "advanced")
        self.assertEqual(result["definition"]["level"], "advanced")

    def test_select_definition_returns_none_without_simpler_reviewed_text(self) -> None:
        glossary = make_glossary(
            [raw_term(definitions={"advanced": "A short advanced definition."})]
        )
        self.assertIsNone(
            select_definition(
                glossary["terms"][0],
                "beginner",
                self.config,
            )
        )


class ExampleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def test_worked_examples_are_returned(self) -> None:
        result = get_worked_examples(self.glossary, "debugging", config=self.config)
        self.assertEqual(result["status"], "found")
        self.assertEqual(len(result["worked_examples"]), 1)
        self.assertEqual(result["worked_examples"][0]["title"], "Fixing an off-by-one error")
        self.assertIn("1 reviewed worked example", result["message"])

    def test_missing_examples_are_explicit(self) -> None:
        glossary = make_glossary([raw_term(examples=[])])
        result = get_worked_examples(glossary, "alpha", config=self.config)
        self.assertEqual(result["status"], "examples_unavailable")
        self.assertEqual(result["worked_examples"], [])
        self.assertIn("will not invent one", result["message"])

    def test_unknown_examples_are_explicit(self) -> None:
        result = get_worked_examples(self.glossary, "quantum compiler", config=self.config)
        self.assertEqual(result["status"], "not_found")
        self.assertEqual(result["worked_examples"], [])
        self.assertIn("No definition was generated", result["message"])

    def test_multiple_examples_are_counted(self) -> None:
        glossary = make_glossary(
            [
                raw_term(
                    examples=[
                        raw_example(title="First"),
                        raw_example(title="Second"),
                    ]
                )
            ]
        )
        result = get_worked_examples(glossary, "alpha", config=self.config)
        self.assertEqual(result["status"], "found")
        self.assertIn("2 reviewed worked examples", result["message"])


class SummaryTests(unittest.TestCase):
    def test_glossary_summary_is_serializable_and_complete(self) -> None:
        summary = glossary_summary(load_sample_glossary())
        self.assertEqual(summary["term_count"], 12)
        self.assertEqual(summary["course"]["course_id"], "CS-FOUND-101")
        self.assertEqual(summary["review"]["status"], "reviewed")
        self.assertEqual(summary["source"]["format"], "json")
        self.assertEqual(summary["terms"][0]["term"], "algorithm")
        self.assertEqual(summary["terms"][0]["example_count"], 1)
        self.assertEqual(summary["terms"][0]["available_levels"], LEVELS)


if __name__ == "__main__":
    unittest.main()
