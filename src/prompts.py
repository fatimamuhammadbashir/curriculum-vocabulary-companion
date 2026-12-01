"""Deterministic learner-facing prompt templates.

These prompts never contain generated definitions. They only frame reviewed
glossary content for self-study or for a human tutor to use.
"""

from __future__ import annotations


def build_unknown_term_message(term: str, suggestions: list[str]) -> str:
    """Explain a miss without inventing a definition."""

    message = (
        f"'{term}' is not in the reviewed glossary. No definition was generated. "
        "Check the spelling or choose a term from the course glossary."
    )
    if suggestions:
        message += " Did you mean: " + ", ".join(suggestions) + "?"
    return message


def build_study_prompt(
    term: str,
    level: str,
    example_title: str | None = None,
) -> str:
    """Build a study prompt using only reviewed fields."""

    prompt = (
        f"Using only the reviewed glossary entry for '{term}', explain it in your "
        f"own words for {_article(level)} {level} learner. Include the learning hint"
    )
    if example_title:
        prompt += f" and walk through the reviewed example '{example_title}'"
    prompt += ". Do not add facts that are not in the glossary."
    return prompt


def _article(level: str) -> str:
    return "an" if level[:1].casefold() in "aeiou" else "a"
