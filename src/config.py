"""Application configuration and path resolution."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_CONFIG: dict[str, Any] = {
    "version": "1.0",
    "glossary": {
        "default_path": "data/glossary/course_glossary.json",
        "max_file_bytes": 200000,
        "default_learner_level": "beginner",
        "levels": ["beginner", "intermediate", "advanced"],
    },
    "readability": {
        "beginner": {"max_words": 28, "max_average_sentence_words": 16},
        "intermediate": {"max_words": 45, "max_average_sentence_words": 22},
        "advanced": {"max_words": 70, "max_average_sentence_words": 30},
    },
    "feedback": {
        "max_comment_characters": 500,
        "max_term_characters": 120,
        "ratings": ["helpful", "not_helpful"],
    },
    "storage": {
        "feedback_dir": "var/feedback",
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate configuration, merging over safe defaults."""

    config = deepcopy(DEFAULT_CONFIG)
    if path is not None:
        config_path = Path(path)
        if not config_path.is_file():
            raise ConfigError(
                f"Configuration file not found: {config_path}", field="config"
            )
        try:
            payload = json.loads(config_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ConfigError(
                f"Configuration file is not valid UTF-8 JSON: {exc}", field="config"
            ) from exc
        if not isinstance(payload, dict):
            raise ConfigError(
                "Configuration root must be a JSON object.", field="config"
            )
        config = _deep_merge(config, payload)

    _validate_config(config)
    return config


def _validate_config(config: dict[str, Any]) -> None:
    if not isinstance(config.get("version"), str) or not config["version"].strip():
        raise ConfigError("`version` must be a non-empty string.", field="version")

    glossary = config.get("glossary")
    if not isinstance(glossary, dict):
        raise ConfigError("`glossary` must be an object.", field="glossary")
    default_path = glossary.get("default_path")
    if not isinstance(default_path, str) or not default_path.strip():
        raise ConfigError(
            "`glossary.default_path` must be a non-empty path string.",
            field="glossary.default_path",
        )
    max_bytes = glossary.get("max_file_bytes")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ConfigError(
            "`glossary.max_file_bytes` must be a positive integer.",
            field="glossary.max_file_bytes",
        )
    levels = glossary.get("levels")
    if not isinstance(levels, list) or not levels:
        raise ConfigError(
            "`glossary.levels` must be a non-empty list.",
            field="glossary.levels",
        )
    cleaned_levels: list[str] = []
    for level in levels:
        if not isinstance(level, str) or not level.strip():
            raise ConfigError(
                "Every glossary level must be a non-empty string.",
                field="glossary.levels",
            )
        normalized = level.strip().casefold()
        if normalized in cleaned_levels:
            raise ConfigError(
                "Glossary levels must be unique.",
                field="glossary.levels",
            )
        cleaned_levels.append(normalized)
    glossary["levels"] = cleaned_levels

    default_level = glossary.get("default_learner_level")
    if not isinstance(default_level, str):
        raise ConfigError(
            "`glossary.default_learner_level` must be a string.",
            field="glossary.default_learner_level",
        )
    default_level = default_level.strip().casefold()
    if default_level not in cleaned_levels:
        raise ConfigError(
            "`glossary.default_learner_level` must be one of the configured levels.",
            field="glossary.default_learner_level",
        )
    glossary["default_learner_level"] = default_level

    readability = config.get("readability")
    if not isinstance(readability, dict):
        raise ConfigError("`readability` must be an object.", field="readability")
    for level in cleaned_levels:
        thresholds = readability.get(level)
        if not isinstance(thresholds, dict):
            raise ConfigError(
                f"`readability.{level}` must be an object.",
                field=f"readability.{level}",
            )
        max_words = thresholds.get("max_words")
        if (
            isinstance(max_words, bool)
            or not isinstance(max_words, int)
            or max_words <= 0
        ):
            raise ConfigError(
                f"`readability.{level}.max_words` must be a positive integer.",
                field=f"readability.{level}.max_words",
            )
        max_average = thresholds.get("max_average_sentence_words")
        if (
            isinstance(max_average, bool)
            or not isinstance(max_average, (int, float))
            or max_average <= 0
        ):
            raise ConfigError(
                f"`readability.{level}.max_average_sentence_words` must be positive.",
                field=f"readability.{level}.max_average_sentence_words",
            )
        thresholds["max_average_sentence_words"] = float(max_average)

    feedback = config.get("feedback")
    if not isinstance(feedback, dict):
        raise ConfigError("`feedback` must be an object.", field="feedback")
    for key in ("max_comment_characters", "max_term_characters"):
        value = feedback.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ConfigError(
                f"`feedback.{key}` must be a positive integer.",
                field=f"feedback.{key}",
            )
    ratings = feedback.get("ratings")
    if not isinstance(ratings, list) or not ratings:
        raise ConfigError(
            "`feedback.ratings` must be a non-empty list.",
            field="feedback.ratings",
        )
    cleaned_ratings: list[str] = []
    for rating in ratings:
        if not isinstance(rating, str) or not rating.strip():
            raise ConfigError(
                "Every feedback rating must be a non-empty string.",
                field="feedback.ratings",
            )
        normalized = rating.strip().casefold()
        if normalized in cleaned_ratings:
            raise ConfigError(
                "Feedback ratings must be unique.", field="feedback.ratings"
            )
        cleaned_ratings.append(normalized)
    feedback["ratings"] = cleaned_ratings

    storage = config.get("storage")
    if not isinstance(storage, dict):
        raise ConfigError("`storage` must be an object.", field="storage")
    feedback_dir = storage.get("feedback_dir")
    if not isinstance(feedback_dir, str) or not feedback_dir.strip():
        raise ConfigError(
            "`storage.feedback_dir` must be a non-empty path string.",
            field="storage.feedback_dir",
        )


def resolve_config_path(
    config: dict[str, Any], key: str, *, root: str | Path | None = None
) -> Path:
    """Resolve a configured storage directory against the project or given root."""

    raw = config["storage"][key]
    path = Path(raw)
    if path.is_absolute():
        return path
    base = Path(root) if root is not None else PROJECT_ROOT
    return (base / path).resolve()


def default_glossary_path(config: dict[str, Any]) -> Path:
    """Resolve the configured default glossary path."""

    path = Path(config["glossary"]["default_path"])
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()
