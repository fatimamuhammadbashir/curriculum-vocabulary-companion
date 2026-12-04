"""Web-facing service for the Wordbank vocabulary companion.

The service is a thin adapter over the existing deterministic engine. It does
not retrieve, rewrite, or generate definitions: every definition and worked
example in its responses is copied from the reviewed glossary. Feedback is
still written through the privacy-preserving local JSONL store.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import __version__
from .config import PROJECT_ROOT, load_config
from .errors import FeedbackError, NotFoundError
from .feedback import capture_feedback, load_feedback_records
from .glossary import load_glossary, validate_glossary
from .readability import assess_readability, meets_readability
from .retrieval import (
    lookup_term,
    resolve_level,
    resolve_term,
    select_definition,
)
from .text import normalize_term

SERVICE_NAME = "curriculum-vocabulary-companion"
SERVICE_LABEL = "Wordbank"
APP_NAME = "Wordbank"
APP_TAGLINE = "Reviewed course vocabulary"


class VocabularyService:
    """Coordinate reviewed glossary data, lookup, and local feedback."""

    def __init__(
        self,
        glossary: dict[str, Any],
        config: dict[str, Any],
        *,
        feedback_dir: str | Path | None = None,
    ) -> None:
        self.glossary = glossary
        self.config = config
        self.feedback_dir = Path(feedback_dir) if feedback_dir is not None else None
        self.validation = validate_glossary(glossary, config)

    # ------------------------------------------------------------------
    # Metadata and counts
    # ------------------------------------------------------------------

    def counts(self) -> dict[str, int]:
        return {
            "terms": len(self.glossary.get("terms", [])),
            "examples": sum(
                len(term.get("worked_examples", []))
                for term in self.glossary.get("terms", [])
            ),
            "levels": len(self.config["glossary"]["levels"]),
            "feedback_records": self._feedback_count(),
        }

    def health(self) -> dict[str, Any]:
        counts = self.counts()
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "app": APP_NAME,
            "version": __version__,
            "term_count": counts["terms"],
            "levels": list(self.config["glossary"]["levels"]),
            "feedback_records": counts["feedback_records"],
            "glossary_ready": bool(self.validation.get("ready")),
        }

    def meta(self) -> dict[str, Any]:
        counts = self.counts()
        return {
            "service": SERVICE_NAME,
            "app": APP_NAME,
            "tagline": APP_TAGLINE,
            "version": __version__,
            "schema_version": self.glossary.get("schema_version", "1.0"),
            "course": self._course(),
            "review": self._review(),
            "source": self._source(),
            "levels": list(self.config["glossary"]["levels"]),
            "default_level": self.config["glossary"]["default_learner_level"],
            "readability": {
                level: dict(self.config["readability"][level])
                for level in self.config["glossary"]["levels"]
            },
            "feedback": {
                "max_comment_characters": self.config["feedback"][
                    "max_comment_characters"
                ],
                "max_term_characters": self.config["feedback"]["max_term_characters"],
                "ratings": list(self.config["feedback"]["ratings"]),
            },
            "counts": counts,
            "validation": {
                "ready": bool(self.validation.get("ready")),
                "critical_count": self.validation.get("critical_count", 0),
                "warning_count": self.validation.get("warning_count", 0),
                "requires_human_review": bool(
                    self.validation.get("requires_human_review", True)
                ),
            },
            "privacy": {
                "local_only": True,
                "external_network_calls": False,
                "api_keys": False,
                "analytics": False,
                "definition_text_stored_in_feedback": False,
            },
        }

    # ------------------------------------------------------------------
    # Glossary and term retrieval
    # ------------------------------------------------------------------

    def glossary_listing(self, level: str | None = None) -> dict[str, Any]:
        requested_level = resolve_level(level, self.config)
        terms = [
            self._term_payload(term, requested_level)
            for term in self.glossary.get("terms", [])
        ]
        return {
            "service": SERVICE_NAME,
            "app": APP_NAME,
            "level": requested_level,
            "levels": list(self.config["glossary"]["levels"]),
            "default_level": self.config["glossary"]["default_learner_level"],
            "term_count": len(terms),
            "course": self._course(),
            "review": self._review(),
            "source": self._source(),
            "terms": terms,
        }

    def term_detail(self, term_id: str, level: str | None = None) -> dict[str, Any]:
        requested_level = resolve_level(level, self.config)
        entry = self._find_entry(term_id)
        if entry is None:
            raise NotFoundError(
                f"No reviewed glossary entry matches '{term_id.strip()}'. "
                "No definition was generated.",
                field="term_id",
            )

        payload = self._term_payload(entry, requested_level, include_examples=True)
        payload.update(
            {
                "service": SERVICE_NAME,
                "app": APP_NAME,
                "requested_level": requested_level,
                "levels": list(self.config["glossary"]["levels"]),
                "default_level": self.config["glossary"]["default_learner_level"],
                "worked_examples": [
                    self._example_payload(example)
                    for example in entry.get("worked_examples", [])
                ],
                "related": self._related_entries(entry.get("related_terms", [])),
                "course": self._course(),
                "review": self._review(),
                "source": entry.get("source", ""),
                "glossary_source": self._source(),
            }
        )
        return payload

    def lookup(self, query: str, level: str | None = None) -> dict[str, Any]:
        requested_level = resolve_level(level, self.config)
        result = lookup_term(
            self.glossary,
            query,
            level=requested_level,
            config=self.config,
        )
        if result.get("status") == "found":
            entry = self._find_entry(result.get("term_id", ""))
            if entry is not None:
                result["related"] = self._related_entries(
                    entry.get("related_terms", [])
                )
                result["aliases"] = list(entry.get("aliases", []))
        elif result.get("status") == "not_found":
            result["suggestion_terms"] = self._suggestion_entries(
                result.get("suggestions", [])
            )
        return result

    # ------------------------------------------------------------------
    # Local feedback
    # ------------------------------------------------------------------

    def feedback(
        self,
        *,
        term: object,
        rating: object,
        comment: object = "",
        level: object = None,
    ) -> dict[str, Any]:
        if level is not None and not isinstance(level, str):
            from .errors import InputError

            raise InputError("Learner level must be text.", field="level")
        record = capture_feedback(
            self.glossary,
            term,  # type: ignore[arg-type]
            rating,  # type: ignore[arg-type]
            comment=comment,  # type: ignore[arg-type]
            level=level,  # type: ignore[arg-type]
            config=self.config,
            storage_dir=self.feedback_dir,
        )
        return {
            "status": "stored",
            "feedback": record,
            "feedback_records": self._feedback_count(),
        }

    # ------------------------------------------------------------------
    # Internal shaping
    # ------------------------------------------------------------------

    def _feedback_count(self) -> int:
        try:
            records = load_feedback_records(
                self.config, storage_dir=self.feedback_dir
            )
        except FeedbackError:
            return 0
        return len(records)

    def _course(self) -> dict[str, str]:
        course = self.glossary.get("course", {})
        return {
            "course_id": str(course.get("course_id", "")),
            "title": str(course.get("title", "")),
            "description": str(course.get("description", "")),
            "review_status": str(course.get("review_status", "")),
            "reviewed_by": str(course.get("reviewed_by", "")),
            "reviewed_at": str(course.get("reviewed_at", "")),
            "version": str(course.get("version", "")),
            "source": str(course.get("source", "")),
        }

    def _review(self) -> dict[str, str]:
        course = self.glossary.get("course", {})
        return {
            "status": str(course.get("review_status", "")),
            "reviewed_by": str(course.get("reviewed_by", "")),
            "reviewed_at": str(course.get("reviewed_at", "")),
            "source": str(course.get("source", "")),
        }

    def _source(self) -> dict[str, str]:
        source = self.glossary.get("source", {})
        return {
            "name": str(source.get("name", "")),
            "format": str(source.get("format", "json")),
        }

    def _definition_payload(self, text: str, level: str) -> dict[str, Any]:
        readability = assess_readability(text)
        thresholds = dict(self.config["readability"][level])
        return {
            "text": text,
            "level": level,
            "readability": readability,
            "thresholds": thresholds,
            "meets_readability_rule": meets_readability(readability, thresholds),
        }

    def _term_payload(
        self,
        entry: dict[str, Any],
        requested_level: str,
        *,
        include_examples: bool = False,
    ) -> dict[str, Any]:
        definitions = {
            level: self._definition_payload(text, level)
            for level, text in entry.get("definitions", {}).items()
            if text and level in self.config["glossary"]["levels"]
        }
        selection = select_definition(entry, requested_level, self.config)
        if selection is not None:
            definition = {
                "text": selection["text"],
                "level": selection["level"],
                "selection": selection["selection"],
                "note": selection["note"],
                "readability": selection["readability"],
                "thresholds": selection["thresholds"],
                "meets_readability_rule": selection["meets_readability_rule"],
            }
        else:
            definition = None

        payload: dict[str, Any] = {
            "term_id": str(entry.get("term_id", "")),
            "term": str(entry.get("term", "")),
            "aliases": list(entry.get("aliases", [])),
            "available_levels": list(entry.get("available_levels", [])),
            "definitions": definitions,
            "definition": definition,
            "learning_hint": entry.get("learning_hint") or None,
            "example_count": len(entry.get("worked_examples", [])),
            "related_terms": list(entry.get("related_terms", [])),
            "common_misconceptions": list(entry.get("common_misconceptions", [])),
            "source": str(entry.get("source", "")),
        }
        if include_examples:
            payload["related"] = self._related_entries(
                entry.get("related_terms", [])
            )
        return payload

    def _example_payload(self, example: dict[str, Any]) -> dict[str, Any]:
        return {
            "title": str(example.get("title", "")),
            "scenario": str(example.get("scenario", "")),
            "steps": [str(step) for step in example.get("steps", [])],
            "takeaway": str(example.get("takeaway", "")),
        }

    def _related_entries(self, names: list[str]) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for name in names:
            resolution = resolve_term(self.glossary, name)
            if resolution.get("status") != "found":
                entries.append(
                    {
                        "term_id": None,
                        "term": name,
                        "available_levels": [],
                    }
                )
                continue
            entry = resolution["entry"]
            entries.append(
                {
                    "term_id": entry.get("term_id", ""),
                    "term": entry.get("term", ""),
                    "available_levels": list(entry.get("available_levels", [])),
                }
            )
        return entries

    def _suggestion_entries(self, suggestions: list[str]) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for suggestion in suggestions:
            resolution = resolve_term(self.glossary, suggestion)
            if resolution.get("status") == "found":
                entry = resolution["entry"]
                entries.append(
                    {
                        "label": suggestion,
                        "term_id": entry.get("term_id", ""),
                        "term": entry.get("term", ""),
                    }
                )
            else:
                entries.append(
                    {"label": suggestion, "term_id": None, "term": suggestion}
                )
        return entries

    def _find_entry(self, term_id: str) -> dict[str, Any] | None:
        if not isinstance(term_id, str):
            return None
        cleaned = term_id.strip()
        if not cleaned:
            return None
        key = cleaned.casefold()
        for entry in self.glossary.get("terms", []):
            if str(entry.get("term_id", "")).casefold() == key:
                return entry

        # A canonical term name is also accepted so links can be written by
        # hand, but aliases are intentionally not used for term detail URLs.
        normalized = normalize_term(cleaned)
        positions = self.glossary.get("indexes", {}).get("term", {}).get(
            normalized, []
        )
        unique_positions = sorted(set(positions))
        if len(unique_positions) == 1:
            return self.glossary["terms"][unique_positions[0]]
        return None


def build_service(
    *,
    config_path: str | Path | None = None,
    glossary_path: str | Path | None = None,
    feedback_dir: str | Path | None = None,
) -> VocabularyService:
    """Build a service from local files, for the CLI and tests."""

    path = Path(config_path) if config_path is not None else PROJECT_ROOT / "config.json"
    config = load_config(path if path.is_file() else None)
    glossary = load_glossary(glossary_path, config)
    return VocabularyService(glossary, config, feedback_dir=feedback_dir)
