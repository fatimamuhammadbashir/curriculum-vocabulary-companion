"""Deterministic readability checks for reviewed glossary definitions."""

from __future__ import annotations

import re
from typing import Any


def split_sentences(text: str) -> list[str]:
    """Split text into sentence-like units without external libraries."""

    cleaned = " ".join(str(text).split())
    if not cleaned:
        return []
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", cleaned)
        if sentence.strip()
    ]
    return sentences or [cleaned]


def count_words(text: str) -> int:
    """Count word-like tokens in a short definition."""

    return len(re.findall(r"[A-Za-z0-9]+(?:[+#.'-][A-Za-z0-9]+)*", str(text)))


def count_syllables(word: str) -> int:
    """Estimate syllables with a deterministic vowel-group heuristic."""

    cleaned = re.sub(r"[^a-z]", "", word.casefold())
    if not cleaned:
        return 0
    groups = re.findall(r"[aeiouy]+", cleaned)
    count = len(groups)
    if cleaned.endswith("e") and count > 1 and not cleaned.endswith(("le", "ee")):
        count -= 1
    return max(1, count)


def assess_readability(text: str) -> dict[str, Any]:
    """Return word, sentence, syllable, and Flesch readability metrics."""

    words = re.findall(r"[A-Za-z0-9]+(?:[+#.'-][A-Za-z0-9]+)*", str(text))
    sentences = split_sentences(text)
    word_count = len(words)
    sentence_count = len(sentences)
    syllable_count = sum(count_syllables(word) for word in words)
    average_sentence_words = (
        round(word_count / sentence_count, 2) if sentence_count else 0.0
    )
    if word_count:
        flesch_ease = round(
            206.835
            - 1.015 * average_sentence_words
            - 84.6 * (syllable_count / word_count),
            2,
        )
        flesch_grade = round(
            0.39 * average_sentence_words
            + 11.8 * (syllable_count / word_count)
            - 15.59,
            2,
        )
    else:
        flesch_ease = 0.0
        flesch_grade = 0.0
    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "average_sentence_words": average_sentence_words,
        "long_word_count": sum(1 for word in words if len(word) >= 7),
        "syllable_count": syllable_count,
        "flesch_reading_ease": flesch_ease,
        "flesch_kincaid_grade": flesch_grade,
    }


def meets_readability(metrics: dict[str, Any], thresholds: dict[str, Any]) -> bool:
    """Check a definition against configured word and sentence limits."""

    return (
        int(metrics.get("word_count", 0)) <= int(thresholds["max_words"])
        and float(metrics.get("average_sentence_words", 0.0))
        <= float(thresholds["max_average_sentence_words"])
    )
