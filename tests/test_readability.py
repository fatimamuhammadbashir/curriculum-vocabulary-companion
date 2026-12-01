"""Tests for deterministic readability metrics and rules."""

from __future__ import annotations

import unittest

from src.readability import (
    assess_readability,
    count_syllables,
    count_words,
    meets_readability,
    split_sentences,
)


class SentenceAndWordTests(unittest.TestCase):
    def test_split_empty_text(self) -> None:
        self.assertEqual(split_sentences(""), [])

    def test_split_one_sentence(self) -> None:
        self.assertEqual(split_sentences("This is one sentence."), ["This is one sentence."])

    def test_split_multiple_sentences_and_whitespace(self) -> None:
        self.assertEqual(
            split_sentences("First sentence.  Second sentence!\nThird?"),
            ["First sentence.", "Second sentence!", "Third?"],
        )

    def test_count_words(self) -> None:
        self.assertEqual(count_words("A short test."), 3)
        self.assertEqual(count_words("C++ and C#."), 3)
        self.assertEqual(count_words("don't stop"), 2)
        self.assertEqual(count_words(""), 0)

    def test_count_syllables(self) -> None:
        self.assertEqual(count_syllables("cat"), 1)
        self.assertEqual(count_syllables("banana"), 3)
        self.assertEqual(count_syllables("make"), 1)
        self.assertEqual(count_syllables(""), 0)
        self.assertEqual(count_syllables("123"), 0)


class ReadabilityTests(unittest.TestCase):
    def test_empty_text_has_zero_metrics(self) -> None:
        metrics = assess_readability("")
        self.assertEqual(metrics["word_count"], 0)
        self.assertEqual(metrics["sentence_count"], 0)
        self.assertEqual(metrics["average_sentence_words"], 0.0)
        self.assertEqual(metrics["flesch_reading_ease"], 0.0)
        self.assertEqual(metrics["flesch_kincaid_grade"], 0.0)

    def test_short_text_metrics(self) -> None:
        metrics = assess_readability("This is a short sentence.")
        self.assertEqual(metrics["word_count"], 5)
        self.assertEqual(metrics["sentence_count"], 1)
        self.assertEqual(metrics["average_sentence_words"], 5.0)
        self.assertGreater(metrics["syllable_count"], 0)
        self.assertIsInstance(metrics["flesch_reading_ease"], float)
        self.assertIsInstance(metrics["flesch_kincaid_grade"], float)

    def test_average_sentence_words_uses_all_sentences(self) -> None:
        metrics = assess_readability("One two three. Four five.")
        self.assertEqual(metrics["word_count"], 5)
        self.assertEqual(metrics["sentence_count"], 2)
        self.assertEqual(metrics["average_sentence_words"], 2.5)

    def test_meets_readability_true(self) -> None:
        metrics = assess_readability("A short definition.")
        self.assertTrue(
            meets_readability(
                metrics,
                {"max_words": 10, "max_average_sentence_words": 10},
            )
        )

    def test_meets_readability_false_for_word_limit(self) -> None:
        metrics = assess_readability("A definition with several words.")
        self.assertFalse(
            meets_readability(
                metrics,
                {"max_words": 2, "max_average_sentence_words": 10},
            )
        )

    def test_meets_readability_false_for_sentence_limit(self) -> None:
        metrics = assess_readability("One two three four five.")
        self.assertFalse(
            meets_readability(
                metrics,
                {"max_words": 10, "max_average_sentence_words": 3},
            )
        )


if __name__ == "__main__":
    unittest.main()
