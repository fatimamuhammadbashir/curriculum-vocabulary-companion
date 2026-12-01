"""Tests for term normalization and spelling suggestions."""

from __future__ import annotations

import unittest

from src.text import normalize_term, suggest_terms


class NormalizeTermTests(unittest.TestCase):
    def test_case_and_whitespace(self) -> None:
        self.assertEqual(normalize_term("  Algorithm  "), "algorithm")

    def test_hyphens_underscores_and_slashes_become_spaces(self) -> None:
        self.assertEqual(normalize_term("state-of-the-art"), "state of the art")
        self.assertEqual(normalize_term("data_store/API"), "data store api")

    def test_technical_symbols_are_preserved(self) -> None:
        self.assertEqual(normalize_term("C++"), "c++")
        self.assertEqual(normalize_term("C#"), "c#")
        self.assertEqual(normalize_term("3.14"), "3.14")

    def test_surrounding_punctuation_is_removed(self) -> None:
        self.assertEqual(normalize_term("  ...Hello!!! "), "hello")
        self.assertEqual(normalize_term("API."), "api")

    def test_unicode_is_normalized(self) -> None:
        self.assertEqual(normalize_term("ＡＰＩ"), "api")

    def test_non_string_values_return_empty_text(self) -> None:
        self.assertEqual(normalize_term(None), "")
        self.assertEqual(normalize_term(42), "")
        self.assertEqual(normalize_term(["algorithm"]), "")

    def test_only_punctuation_returns_empty_text(self) -> None:
        self.assertEqual(normalize_term("..."), "")


class SuggestTermsTests(unittest.TestCase):
    def test_close_spelling_is_suggested(self) -> None:
        self.assertEqual(
            suggest_terms("algoritm", ["algorithm", "array"]),
            ["algorithm"],
        )

    def test_limit_is_respected(self) -> None:
        suggestions = suggest_terms(
            "algo",
            ["algorithm", "algorithmic", "algebra"],
            limit=1,
        )
        self.assertEqual(len(suggestions), 1)

    def test_prefix_matches_are_used(self) -> None:
        self.assertIn(
            "algorithm",
            suggest_terms("algo", ["algorithm"]),
        )

    def test_no_match_returns_empty_list(self) -> None:
        self.assertEqual(suggest_terms("quantum", ["algorithm", "array"]), [])

    def test_empty_input_returns_empty_list(self) -> None:
        self.assertEqual(suggest_terms("", ["algorithm"]), [])
        self.assertEqual(suggest_terms("   ", ["algorithm"]), [])

    def test_non_positive_limit_returns_empty_list(self) -> None:
        self.assertEqual(suggest_terms("algoritm", ["algorithm"], limit=0), [])

    def test_display_text_is_preserved_and_duplicates_are_removed(self) -> None:
        suggestions = suggest_terms("api", ["API", "api", "application programming interface"])
        self.assertEqual(suggestions, ["API"])

    def test_candidates_are_deterministic(self) -> None:
        first = suggest_terms("algoritm", ["algorithm", "array", "program"])
        second = suggest_terms("algoritm", ["algorithm", "array", "program"])
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
