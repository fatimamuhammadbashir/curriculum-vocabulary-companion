"""Tests for glossary loading, normalization, and review validation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.errors import GlossaryError
from src.glossary import load_glossary, normalize_glossary, validate_glossary
from tests.helpers import (
    LEVELS,
    SAMPLE_GLOSSARY_PATH,
    load_sample_glossary,
    make_config,
    make_glossary,
    raw_example,
    raw_term,
    write_json,
)


class SampleGlossaryTests(unittest.TestCase):
    def test_sample_glossary_loads(self) -> None:
        glossary = load_sample_glossary()
        self.assertEqual(len(glossary["terms"]), 12)
        self.assertEqual(glossary["course"]["review_status"], "reviewed")
        self.assertEqual(glossary["source"]["name"], SAMPLE_GLOSSARY_PATH.name)
        for term in glossary["terms"]:
            self.assertEqual(term["available_levels"], LEVELS)
            self.assertEqual(len(term["worked_examples"]), 1)
            self.assertTrue(term["learning_hint"])
            self.assertTrue(term["common_misconceptions"])

    def test_sample_glossary_validates_cleanly(self) -> None:
        report = validate_glossary(load_sample_glossary(), make_config())
        self.assertTrue(report["ready"])
        self.assertFalse(report["has_critical"])
        self.assertEqual(report["critical_count"], 0)
        self.assertEqual(report["warning_count"], 0)
        self.assertEqual(report["flags"], [])


class NormalizationTests(unittest.TestCase):
    def test_aliases_and_indexes_are_normalized(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["A-1", "a 1"]),
                raw_term(term_id="T002", term="beta"),
            ]
        )
        self.assertEqual(glossary["indexes"]["term"]["alpha"], [0])
        self.assertEqual(glossary["indexes"]["term"]["beta"], [1])
        self.assertEqual(glossary["indexes"]["alias"]["a 1"], [0])
        self.assertEqual(glossary["terms"][0]["normalized_aliases"], ["a 1"])
        self.assertEqual(glossary["terms"][0]["available_levels"], LEVELS)

    def test_alias_equal_to_term_is_ignored(self) -> None:
        glossary = make_glossary([raw_term(term="alpha", aliases=["Alpha"])])
        self.assertEqual(glossary["terms"][0]["normalized_aliases"], [])
        self.assertEqual(glossary["indexes"]["alias"], {})

    def test_string_alias_is_accepted(self) -> None:
        glossary = make_glossary([raw_term(term="alpha", aliases="first term")])
        self.assertEqual(glossary["terms"][0]["aliases"], ["first term"])

    def test_source_name_and_schema_are_preserved(self) -> None:
        glossary = make_glossary([raw_term()], schema_version="1.0")
        self.assertEqual(glossary["source"], {"name": "test_glossary.json", "format": "json"})
        self.assertEqual(glossary["schema_version"], "1.0")


class LoadErrorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(GlossaryError) as context:
            load_glossary(self.root / "missing.json")
        self.assertEqual(context.exception.field, "glossary_file")

    def test_wrong_extension_raises(self) -> None:
        path = self.root / "glossary.txt"
        path.write_text("{}", encoding="utf-8")
        with self.assertRaises(GlossaryError) as context:
            load_glossary(path)
        self.assertEqual(context.exception.field, "glossary_file")

    def test_oversized_file_raises(self) -> None:
        path = write_json(self.root / "glossary.json", {"course": {}, "terms": []})
        config = make_config()
        config["glossary"]["max_file_bytes"] = 5
        with self.assertRaises(GlossaryError) as context:
            load_glossary(path, config=config)
        self.assertEqual(context.exception.field, "glossary_file")

    def test_invalid_json_raises(self) -> None:
        path = self.root / "glossary.json"
        path.write_text("{bad json", encoding="utf-8")
        with self.assertRaises(GlossaryError) as context:
            load_glossary(path)
        self.assertEqual(context.exception.field, "glossary_file")

    def test_non_object_root_raises(self) -> None:
        path = write_json(self.root / "glossary.json", [])
        with self.assertRaises(GlossaryError):
            load_glossary(path)

    def test_missing_course_raises(self) -> None:
        with self.assertRaises(GlossaryError) as context:
            normalize_glossary({"terms": []}, config=make_config())
        self.assertEqual(context.exception.field, "course")

    def test_course_not_object_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary({"course": [], "terms": []}, config=make_config())

    def test_terms_not_list_raises(self) -> None:
        with self.assertRaises(GlossaryError) as context:
            normalize_glossary(
                {"course": {}, "terms": {}},
                config=make_config(),
            )
        self.assertEqual(context.exception.field, "terms")

    def test_term_not_object_raises(self) -> None:
        with self.assertRaises(GlossaryError) as context:
            normalize_glossary(
                {"course": {}, "terms": ["alpha"]},
                config=make_config(),
            )
        self.assertEqual(context.exception.field, "terms[1]")

    def test_definitions_not_object_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary(
                {
                    "course": {},
                    "terms": [{"term": "alpha", "definitions": []}],
                },
                config=make_config(),
            )

    def test_aliases_not_text_or_list_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary(
                {
                    "course": {},
                    "terms": [{"term": "alpha", "aliases": 3}],
                },
                config=make_config(),
            )

    def test_examples_not_list_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary(
                {
                    "course": {},
                    "terms": [{"term": "alpha", "worked_examples": {}}],
                },
                config=make_config(),
            )

    def test_example_not_object_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary(
                {
                    "course": {},
                    "terms": [{"term": "alpha", "worked_examples": ["bad"]}],
                },
                config=make_config(),
            )

    def test_non_text_step_raises(self) -> None:
        with self.assertRaises(GlossaryError):
            normalize_glossary(
                {
                    "course": {},
                    "terms": [
                        {
                            "term": "alpha",
                            "worked_examples": [
                                {"title": "T", "scenario": "S", "steps": [1]}
                            ],
                        }
                    ],
                },
                config=make_config(),
            )


class ValidationTests(unittest.TestCase):
    def test_unreviewed_glossary_is_critical(self) -> None:
        glossary = make_glossary(
            [raw_term()], course={"review_status": "draft"}
        )
        report = validate_glossary(glossary, make_config())
        self.assertTrue(report["has_critical"])
        self.assertIn("glossary_not_reviewed", report["flag_codes"])

    def test_empty_glossary_is_critical(self) -> None:
        glossary = make_glossary([])
        report = validate_glossary(glossary, make_config())
        self.assertIn("empty_glossary", report["flag_codes"])
        self.assertFalse(report["ready"])

    def test_missing_and_duplicate_term_ids(self) -> None:
        missing = make_glossary([raw_term(term_id="")])
        self.assertIn("missing_term_id", validate_glossary(missing, make_config())["flag_codes"])

        duplicate = make_glossary(
            [
                raw_term(term_id="T001", term="alpha"),
                raw_term(term_id="T001", term="beta"),
            ]
        )
        self.assertIn("duplicate_term_id", validate_glossary(duplicate, make_config())["flag_codes"])

    def test_duplicate_term_is_critical(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha"),
                raw_term(term_id="T002", term="Alpha"),
            ]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("duplicate_term", report["flag_codes"])

    def test_alias_conflict_with_canonical_term(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["beta"]),
                raw_term(term_id="T002", term="beta"),
            ]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("alias_conflicts_with_term", report["flag_codes"])

    def test_duplicate_alias(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["shared"]),
                raw_term(term_id="T002", term="beta", aliases=["shared"]),
            ]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("duplicate_alias", report["flag_codes"])

    def test_missing_definitions(self) -> None:
        glossary = make_glossary([raw_term(definitions={})])
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_definitions", report["flag_codes"])
        self.assertFalse(report["ready"])

    def test_missing_beginner_definition_is_critical(self) -> None:
        glossary = make_glossary(
            [
                raw_term(
                    definitions={
                        "intermediate": "A short intermediate definition.",
                        "advanced": "A short advanced definition.",
                    }
                )
            ]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_beginner_definition", report["flag_codes"])
        self.assertTrue(report["has_critical"])

    def test_missing_level_definition_is_warning(self) -> None:
        glossary = make_glossary(
            [raw_term(definitions={"beginner": "A short beginner definition."})]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_level_definition", report["flag_codes"])
        self.assertFalse(report["has_critical"])

    def test_definition_above_readability_is_warning(self) -> None:
        config = make_config()
        for level in LEVELS:
            config["readability"][level]["max_words"] = 2
        glossary = make_glossary([raw_term()], config=config)
        report = validate_glossary(glossary, config)
        self.assertIn("definition_above_readability", report["flag_codes"])
        self.assertFalse(report["has_critical"])
        self.assertTrue(report["ready"])

    def test_unknown_definition_level_is_warning(self) -> None:
        glossary = make_glossary(
            [
                raw_term(
                    definitions={
                        "beginner": "A short beginner definition.",
                        "intermediate": "A short intermediate definition.",
                        "advanced": "A short advanced definition.",
                        "expert": "An extra level definition.",
                    }
                )
            ]
        )
        report = validate_glossary(glossary, make_config())
        self.assertIn("unknown_definition_level", report["flag_codes"])

    def test_missing_learning_hint_is_warning(self) -> None:
        glossary = make_glossary([raw_term(learning_hint="")])
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_learning_hint", report["flag_codes"])

    def test_missing_worked_examples_is_critical(self) -> None:
        glossary = make_glossary([raw_term(examples=[])])
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_worked_examples", report["flag_codes"])
        self.assertFalse(report["ready"])

    def test_incomplete_worked_example_flags(self) -> None:
        glossary = make_glossary(
            [
                raw_term(
                    examples=[
                        raw_example(
                            title="",
                            scenario="",
                            steps=[],
                            takeaway="",
                        )
                    ]
                )
            ]
        )
        report = validate_glossary(glossary, make_config())
        for code in (
            "missing_example_title",
            "missing_example_scenario",
            "incomplete_worked_example",
            "missing_example_takeaway",
        ):
            self.assertIn(code, report["flag_codes"])

    def test_missing_source_is_warning(self) -> None:
        glossary = make_glossary([raw_term(source="")])
        report = validate_glossary(glossary, make_config())
        self.assertIn("missing_term_source", report["flag_codes"])

    def test_unknown_related_term_is_warning(self) -> None:
        glossary = make_glossary([raw_term(related_terms=["not-in-glossary"])])
        report = validate_glossary(glossary, make_config())
        self.assertIn("unknown_related_term", report["flag_codes"])

    def test_flags_are_sorted_with_critical_first(self) -> None:
        glossary = make_glossary(
            [raw_term(learning_hint="", examples=[])],
            course={"review_status": "draft"},
        )
        report = validate_glossary(glossary, make_config())
        severities = [flag["severity"] for flag in report["flags"]]
        self.assertEqual(severities, sorted(severities, key=lambda value: 0 if value == "critical" else 1))
        self.assertGreaterEqual(report["critical_count"], 1)
        self.assertGreaterEqual(report["warning_count"], 1)
        self.assertIn("summary", report)


if __name__ == "__main__":
    unittest.main()
