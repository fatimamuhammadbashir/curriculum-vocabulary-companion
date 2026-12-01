"""Tests for configuration loading and path resolution."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from src.config import (
    DEFAULT_CONFIG,
    PROJECT_ROOT,
    ConfigError,
    default_glossary_path,
    load_config,
    resolve_config_path,
)
from tests.helpers import CONFIG_PATH, write_json


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_default_config_is_valid(self) -> None:
        config = load_config()
        self.assertEqual(config["glossary"]["levels"], ["beginner", "intermediate", "advanced"])
        self.assertEqual(config["glossary"]["default_learner_level"], "beginner")
        self.assertEqual(config["readability"]["beginner"]["max_words"], 28)
        self.assertEqual(config["feedback"]["ratings"], ["helpful", "not_helpful"])
        self.assertEqual(config["storage"]["feedback_dir"], "var/feedback")

    def test_project_config_loads(self) -> None:
        config = load_config(CONFIG_PATH)
        self.assertEqual(config["version"], "1.0")
        self.assertEqual(config["glossary"]["default_path"], "data/glossary/course_glossary.json")

    def test_partial_override_merges_over_defaults(self) -> None:
        path = write_json(
            self.root / "partial.json",
            {"version": "2.0", "feedback": {"max_comment_characters": 12}},
        )
        config = load_config(path)
        self.assertEqual(config["version"], "2.0")
        self.assertEqual(config["feedback"]["max_comment_characters"], 12)
        self.assertEqual(config["feedback"]["max_term_characters"], 120)
        self.assertEqual(config["feedback"]["ratings"], ["helpful", "not_helpful"])

    def test_missing_config_file_raises(self) -> None:
        with self.assertRaises(ConfigError) as context:
            load_config(self.root / "missing.json")
        self.assertEqual(context.exception.code, "config_error")
        self.assertEqual(context.exception.field, "config")

    def test_invalid_json_raises(self) -> None:
        path = self.root / "bad.json"
        path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_config(path)

    def test_non_object_root_raises(self) -> None:
        path = write_json(self.root / "list.json", [])
        with self.assertRaises(ConfigError):
            load_config(path)

    def test_empty_version_raises(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["version"] = ""
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "version")

    def test_duplicate_levels_raise(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["glossary"]["levels"] = ["beginner", "Beginner"]
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "glossary.levels")

    def test_default_level_must_be_configured(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["glossary"]["default_learner_level"] = "expert"
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "glossary.default_learner_level")

    def test_readability_level_must_be_object(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["readability"]["advanced"] = None
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "readability.advanced")

    def test_invalid_max_words_raises(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["readability"]["beginner"]["max_words"] = 0
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "readability.beginner.max_words")

    def test_invalid_max_average_raises(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["readability"]["beginner"]["max_average_sentence_words"] = 0
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(
            context.exception.field,
            "readability.beginner.max_average_sentence_words",
        )

    def test_duplicate_ratings_raise(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["feedback"]["ratings"] = ["helpful", "Helpful"]
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "feedback.ratings")

    def test_invalid_storage_raises(self) -> None:
        payload = copy.deepcopy(DEFAULT_CONFIG)
        payload["storage"]["feedback_dir"] = ""
        path = write_json(self.root / "config.json", payload)
        with self.assertRaises(ConfigError) as context:
            load_config(path)
        self.assertEqual(context.exception.field, "storage.feedback_dir")

    def test_resolve_config_path_relative(self) -> None:
        config = load_config(CONFIG_PATH)
        expected = (PROJECT_ROOT / "var" / "feedback").resolve()
        self.assertEqual(resolve_config_path(config, "feedback_dir"), expected)

    def test_resolve_config_path_absolute(self) -> None:
        config = load_config(CONFIG_PATH)
        absolute = self.root / "feedback"
        config["storage"]["feedback_dir"] = str(absolute)
        self.assertEqual(resolve_config_path(config, "feedback_dir"), absolute)

    def test_default_glossary_path(self) -> None:
        config = load_config(CONFIG_PATH)
        expected = (PROJECT_ROOT / "data" / "glossary" / "course_glossary.json").resolve()
        self.assertEqual(default_glossary_path(config), expected)

    def test_config_is_not_mutated_across_loads(self) -> None:
        first = load_config()
        first["glossary"]["levels"].append("expert")
        second = load_config()
        self.assertNotIn("expert", second["glossary"]["levels"])


if __name__ == "__main__":
    unittest.main()
