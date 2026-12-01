"""Tests for stable machine-readable application errors."""

from __future__ import annotations

import unittest

from src.errors import (
    ConfigError,
    FeedbackError,
    GlossaryError,
    InputError,
    VocabCompanionError,
)


class ErrorTests(unittest.TestCase):
    def test_error_payload_contains_code_and_message(self) -> None:
        error = VocabCompanionError("Something failed.", field="thing")
        self.assertEqual(
            error.to_dict(),
            {
                "error": "vocab_companion_error",
                "message": "Something failed.",
                "field": "thing",
            },
        )

    def test_error_details_are_included(self) -> None:
        error = InputError("Bad value.", details={"value": 1})
        payload = error.to_dict()
        self.assertEqual(payload["error"], "input_error")
        self.assertEqual(payload["details"], {"value": 1})

    def test_subclasses_have_stable_codes(self) -> None:
        self.assertEqual(ConfigError("x").code, "config_error")
        self.assertEqual(GlossaryError("x").code, "glossary_error")
        self.assertEqual(FeedbackError("x").code, "feedback_error")
        self.assertEqual(InputError("x").code, "input_error")


if __name__ == "__main__":
    unittest.main()
