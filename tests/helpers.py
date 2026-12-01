"""Shared fixtures for the vocabulary companion tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.config import load_config
from src.glossary import normalize_glossary

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.json"
SAMPLE_GLOSSARY_PATH = PROJECT_ROOT / "data" / "glossary" / "course_glossary.json"
LEVELS = ["beginner", "intermediate", "advanced"]


def make_config() -> dict[str, Any]:
    return load_config(CONFIG_PATH)


def raw_example(
    *,
    title: str = "A worked example",
    scenario: str = "A short scenario.",
    steps: list[str] | None = None,
    takeaway: str = "A short takeaway.",
) -> dict[str, Any]:
    return {
        "title": title,
        "scenario": scenario,
        "steps": ["First reviewed step.", "Second reviewed step."]
        if steps is None
        else steps,
        "takeaway": takeaway,
    }


def raw_term(
    *,
    term_id: str = "T001",
    term: str = "alpha",
    aliases: list[str] | str | None = None,
    definitions: dict[str, str] | None = None,
    learning_hint: str = "A short learning hint.",
    examples: list[dict[str, Any]] | None = None,
    related_terms: list[str] | None = None,
    misconceptions: list[str] | None = None,
    source: str = "Test review source",
) -> dict[str, Any]:
    if definitions is None:
        definitions = {
            level: f"{term.capitalize()} is a short reviewed test term."
            for level in LEVELS
        }
    if isinstance(aliases, str):
        alias_payload: list[str] | str = aliases
    else:
        alias_payload = list(aliases or [])
    return {
        "term_id": term_id,
        "term": term,
        "aliases": alias_payload,
        "definitions": dict(definitions),
        "learning_hint": learning_hint,
        "worked_examples": list(examples) if examples is not None else [raw_example()],
        "related_terms": list(related_terms or []),
        "common_misconceptions": list(misconceptions or []),
        "source": source,
    }


def make_glossary(
    terms: list[dict[str, Any]],
    *,
    course: dict[str, Any] | None = None,
    schema_version: str = "1.0",
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    course_payload: dict[str, Any] = {
        "course_id": "TEST-101",
        "title": "Test Course",
        "description": "A test course.",
        "review_status": "reviewed",
        "reviewed_by": "Test reviewer",
        "reviewed_at": "2026-01-01",
        "version": "1.0.0",
        "source": "Test source",
    }
    if course:
        course_payload.update(course)
    payload = {
        "schema_version": schema_version,
        "course": course_payload,
        "terms": terms,
    }
    return normalize_glossary(
        payload,
        source_name="test_glossary.json",
        config=config or make_config(),
    )


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def load_sample_glossary() -> dict[str, Any]:
    from src.glossary import load_glossary

    return load_glossary(SAMPLE_GLOSSARY_PATH, config=make_config())
