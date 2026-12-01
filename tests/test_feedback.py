"""Tests for local, privacy-preserving feedback capture."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from src.errors import FeedbackError, InputError
from src.feedback import (
    capture_feedback,
    feedback_file_path,
    load_feedback_records,
)
from src.retrieval import lookup_term
from tests.helpers import load_sample_glossary, make_config, make_glossary, raw_term

FIXED_NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)


class FeedbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.config = make_config()
        self.glossary = load_sample_glossary()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _capture(self, term: str, rating: str = "helpful", **kwargs):
        return capture_feedback(
            self.glossary,
            term,
            rating,
            config=self.config,
            storage_dir=self.root / "feedback",
            now=FIXED_NOW,
            **kwargs,
        )

    def test_known_term_record(self) -> None:
        record = self._capture(
            "algorithm",
            comment="The example was clear.",
            level="beginner",
        )
        self.assertTrue(record["feedback_id"].startswith("fb_"))
        self.assertEqual(record["created_at"], "2026-12-01T12:00:00Z")
        self.assertEqual(record["term"], "algorithm")
        self.assertEqual(record["term_status"], "found")
        self.assertEqual(record["term_id"], "T001")
        self.assertEqual(record["requested_level"], "beginner")
        self.assertEqual(record["definition_level"], "beginner")
        self.assertEqual(record["definition_selection"], "exact")
        self.assertEqual(record["rating"], "helpful")
        self.assertEqual(record["comment"], "The example was clear.")
        self.assertEqual(record["glossary"]["course_id"], "CS-FOUND-101")
        self.assertTrue(record["privacy"]["local_only"])
        self.assertFalse(record["privacy"]["definition_text_stored"])
        self.assertNotIn("definition", record)

    def test_unknown_term_record_is_accepted(self) -> None:
        record = self._capture(
            "quantum compiler",
            rating="not_helpful",
            comment="I could not find this term.",
        )
        self.assertEqual(record["term_status"], "not_found")
        self.assertIsNone(record["term_id"])
        self.assertIsNone(record["definition_level"])
        self.assertIsNone(record["definition_selection"])
        self.assertEqual(record["term"], "quantum compiler")

    def test_alias_is_canonicalized_in_record(self) -> None:
        record = self._capture("application programming interface")
        self.assertEqual(record["term"], "API")
        self.assertEqual(record["term_id"], "T009")

    def test_comment_is_normalized(self) -> None:
        record = self._capture("algorithm", comment="  first\n second  ")
        self.assertEqual(record["comment"], "first second")

    def test_empty_comment_is_stored_as_null(self) -> None:
        record = self._capture("algorithm", comment="   ")
        self.assertIsNone(record["comment"])

    def test_advanced_selection_metadata(self) -> None:
        record = self._capture("algorithm", level="advanced")
        self.assertEqual(record["definition_level"], "advanced")
        self.assertEqual(record["definition_selection"], "exact")

    def test_definition_unavailable_still_records_term_status(self) -> None:
        glossary = make_glossary(
            [raw_term(definitions={"advanced": "A short advanced definition."})]
        )
        record = capture_feedback(
            glossary,
            "alpha",
            "helpful",
            level="beginner",
            config=self.config,
            storage_dir=self.root / "feedback",
            now=FIXED_NOW,
        )
        self.assertEqual(record["term_status"], "found")
        self.assertEqual(record["term_id"], "T001")
        self.assertIsNone(record["definition_level"])
        self.assertIsNone(record["definition_selection"])

    def test_ambiguous_term_record(self) -> None:
        glossary = make_glossary(
            [
                raw_term(term_id="T001", term="alpha", aliases=["shared"]),
                raw_term(term_id="T002", term="beta", aliases=["shared"]),
            ]
        )
        record = capture_feedback(
            glossary,
            "shared",
            "helpful",
            config=self.config,
            storage_dir=self.root / "feedback",
            now=FIXED_NOW,
        )
        self.assertEqual(record["term_status"], "ambiguous")
        self.assertIsNone(record["term_id"])
        self.assertIsNone(record["definition_level"])

    def test_feedback_id_is_deterministic(self) -> None:
        first = self._capture("algorithm", comment="same")
        second = capture_feedback(
            self.glossary,
            "algorithm",
            "helpful",
            comment="same",
            config=self.config,
            storage_dir=self.root / "other-feedback",
            now=FIXED_NOW,
        )
        self.assertEqual(first["feedback_id"], second["feedback_id"])

    def test_feedback_id_changes_with_content(self) -> None:
        first = self._capture("algorithm", comment="one")
        second = capture_feedback(
            self.glossary,
            "algorithm",
            "helpful",
            comment="two",
            config=self.config,
            storage_dir=self.root / "other-feedback",
            now=FIXED_NOW,
        )
        self.assertNotEqual(first["feedback_id"], second["feedback_id"])

    def test_records_append_as_jsonl(self) -> None:
        self._capture("algorithm")
        self._capture("debugging", rating="not_helpful")
        path = feedback_file_path(
            self.config, storage_dir=self.root / "feedback"
        )
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertIsInstance(json.loads(line), dict)
        records = load_feedback_records(
            self.config, storage_dir=self.root / "feedback"
        )
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["term"], "algorithm")
        self.assertEqual(records[1]["term"], "debugging")

    def test_no_definition_text_is_stored(self) -> None:
        self._capture("algorithm")
        path = feedback_file_path(
            self.config, storage_dir=self.root / "feedback"
        )
        content = path.read_text(encoding="utf-8")
        self.assertNotIn("An algorithm is", content)
        self.assertNotIn('"definition":', content)
        self.assertIn('"definition_text_stored":false', content)

    def test_empty_term_is_rejected(self) -> None:
        with self.assertRaises(FeedbackError):
            self._capture("   ")

    def test_term_too_long_is_rejected(self) -> None:
        self.config["feedback"]["max_term_characters"] = 3
        with self.assertRaises(FeedbackError) as context:
            self._capture("algorithm")
        self.assertEqual(context.exception.field, "term")

    def test_invalid_rating_is_rejected(self) -> None:
        with self.assertRaises(FeedbackError) as context:
            self._capture("algorithm", rating="maybe")
        self.assertEqual(context.exception.field, "rating")

    def test_comment_too_long_is_rejected(self) -> None:
        self.config["feedback"]["max_comment_characters"] = 3
        with self.assertRaises(FeedbackError) as context:
            self._capture("algorithm", comment="longer")
        self.assertEqual(context.exception.field, "comment")

    def test_control_characters_are_rejected(self) -> None:
        with self.assertRaises(FeedbackError):
            self._capture("algorithm", comment="bad\x1bcomment")

    def test_invalid_level_is_rejected(self) -> None:
        with self.assertRaises(InputError):
            self._capture("algorithm", level="expert")

    def test_storage_error_is_reported(self) -> None:
        blocked = self.root / "blocked"
        blocked.write_text("not a directory", encoding="utf-8")
        with self.assertRaises(FeedbackError) as context:
            capture_feedback(
                self.glossary,
                "algorithm",
                "helpful",
                config=self.config,
                storage_dir=blocked,
                now=FIXED_NOW,
            )
        self.assertEqual(context.exception.field, "feedback_file")

    def test_feedback_file_path_default_config(self) -> None:
        self.config["storage"]["feedback_dir"] = str(self.root / "configured")
        path = feedback_file_path(self.config)
        self.assertEqual(path, self.root / "configured" / "feedback.jsonl")

    def test_feedback_file_path_relative_storage(self) -> None:
        path = feedback_file_path(
            self.config,
            storage_dir="relative-feedback",
            root=self.root,
        )
        self.assertEqual(path, self.root / "relative-feedback" / "feedback.jsonl")

    def test_load_missing_records_returns_empty_list(self) -> None:
        self.assertEqual(
            load_feedback_records(
                self.config, storage_dir=self.root / "missing"
            ),
            [],
        )

    def test_invalid_feedback_json_is_reported(self) -> None:
        path = feedback_file_path(
            self.config, storage_dir=self.root / "feedback"
        )
        path.parent.mkdir(parents=True)
        path.write_text("{bad json\n", encoding="utf-8")
        with self.assertRaises(FeedbackError) as context:
            load_feedback_records(
                self.config, storage_dir=self.root / "feedback"
            )
        self.assertEqual(context.exception.field, "feedback_file")


if __name__ == "__main__":
    unittest.main()
