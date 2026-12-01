"""Deterministic glossary retrieval and learner-level definition selection."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .config import load_config
from .errors import InputError
from .prompts import build_study_prompt, build_unknown_term_message
from .readability import assess_readability, meets_readability
from .text import normalize_term, suggest_terms


def resolve_level(level: str | None, config: dict[str, Any]) -> str:
    """Resolve and validate a learner level."""

    levels = list(config["glossary"]["levels"])
    requested = level if level is not None else config["glossary"]["default_learner_level"]
    if not isinstance(requested, str):
        raise InputError("Learner level must be text.", field="level")
    normalized = requested.strip().casefold()
    if normalized not in levels:
        raise InputError(
            f"Learner level must be one of: {', '.join(levels)}.",
            field="level",
        )
    return normalized


def resolve_term(glossary: dict[str, Any], raw_term: str) -> dict[str, Any]:
    """Resolve a term by canonical name or reviewed alias.

    Resolution never generates a definition. Unknown and ambiguous inputs are
    returned explicitly so callers can tell the learner what happened.
    """

    if not isinstance(raw_term, str):
        return {
            "status": "invalid_term",
            "term": "",
            "message": "Enter a term to look up.",
            "suggestions": [],
        }

    normalized = normalize_term(raw_term)
    if not normalized:
        return {
            "status": "invalid_term",
            "term": raw_term.strip(),
            "message": "Enter a term to look up.",
            "suggestions": [],
        }

    indexes = glossary.get("indexes", {})
    for index_name in ("term", "alias"):
        positions = indexes.get(index_name, {}).get(normalized, [])
        unique_positions = sorted(set(positions))
        if not unique_positions:
            continue
        if len(unique_positions) > 1:
            candidates = [
                _public_term(glossary["terms"][position])
                for position in unique_positions
            ]
            return {
                "status": "ambiguous",
                "term": raw_term.strip(),
                "normalized_term": normalized,
                "message": (
                    f"'{raw_term.strip()}' matches more than one reviewed glossary "
                    "entry. Choose a more specific term."
                ),
                "candidates": candidates,
                "suggestions": [],
            }
        return {
            "status": "found",
            "term": raw_term.strip(),
            "normalized_term": normalized,
            "entry": glossary["terms"][unique_positions[0]],
        }

    candidates: list[str] = []
    for term in glossary.get("terms", []):
        if term.get("term"):
            candidates.append(term["term"])
        candidates.extend(term.get("aliases", []))

    suggestions = suggest_terms(raw_term, candidates)
    return {
        "status": "not_found",
        "term": raw_term.strip(),
        "normalized_term": normalized,
        "message": build_unknown_term_message(raw_term.strip(), suggestions),
        "suggestions": suggestions,
    }


def lookup_term(
    glossary: dict[str, Any],
    raw_term: str,
    *,
    level: str | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Look up a term and select the most appropriate reviewed definition."""

    cfg = config or load_config()
    requested_level = resolve_level(level, cfg)
    resolution = resolve_term(glossary, raw_term)

    if resolution["status"] != "found":
        return _not_found_result(glossary, resolution, requested_level)

    entry = resolution["entry"]
    selection = select_definition(entry, requested_level, cfg)
    if selection is None:
        return {
            "status": "definition_unavailable",
            "term": entry["term"],
            "term_id": entry["term_id"],
            "requested_level": requested_level,
            "available_levels": entry["available_levels"],
            "message": (
                "No reviewed definition at or below the requested learner level is "
                "available. No definition was generated."
            ),
            "definition": None,
            "learning_hint": entry.get("learning_hint") or None,
            "worked_examples": deepcopy(entry.get("worked_examples", [])),
            "related_terms": list(entry.get("related_terms", [])),
            "common_misconceptions": list(entry.get("common_misconceptions", [])),
            "source": entry.get("source", ""),
            "study_prompt": None,
            "course": _public_course(glossary),
            "review": _public_review(glossary),
        }

    examples = deepcopy(entry.get("worked_examples", []))
    example_title = examples[0].get("title") if examples else None
    return {
        "status": "found",
        "term": entry["term"],
        "term_id": entry["term_id"],
        "aliases": list(entry.get("aliases", [])),
        "requested_level": requested_level,
        "available_levels": entry["available_levels"],
        "definition": {
            "text": selection["text"],
            "level": selection["level"],
            "selection": selection["selection"],
            "note": selection["note"],
            "readability": selection["readability"],
            "thresholds": selection["thresholds"],
            "meets_readability_rule": selection["meets_readability_rule"],
        },
        "learning_hint": entry.get("learning_hint") or None,
        "worked_examples": examples,
        "related_terms": list(entry.get("related_terms", [])),
        "common_misconceptions": list(entry.get("common_misconceptions", [])),
        "source": entry.get("source", ""),
        "study_prompt": build_study_prompt(
            entry["term"], selection["level"], example_title
        ),
        "course": _public_course(glossary),
        "review": _public_review(glossary),
    }


def select_definition(
    entry: dict[str, Any],
    requested_level: str,
    config: dict[str, Any],
) -> dict[str, Any] | None:
    """Select a reviewed definition, falling back only to simpler levels."""

    levels = list(config["glossary"]["levels"])
    definitions = entry.get("definitions", {})
    requested_index = levels.index(requested_level)
    simpler_levels = [
        level
        for level in reversed(levels[:requested_index])
        if definitions.get(level)
    ]

    if definitions.get(requested_level):
        readability = assess_readability(definitions[requested_level])
        thresholds = config["readability"][requested_level]
        if meets_readability(readability, thresholds):
            return _selection(
                definitions[requested_level],
                requested_level,
                "exact",
                f"Using the reviewed {requested_level} definition.",
                readability,
                thresholds,
                True,
            )

        for level in simpler_levels:
            simpler_readability = assess_readability(definitions[level])
            simpler_thresholds = config["readability"][level]
            if meets_readability(simpler_readability, simpler_thresholds):
                return _selection(
                    definitions[level],
                    level,
                    "readability_fallback",
                    f"The {requested_level} definition exceeds the configured "
                    f"readability rule; showing the simpler reviewed {level} "
                    "definition.",
                    simpler_readability,
                    simpler_thresholds,
                    True,
                )

        return _warning_selection(
            entry, definitions, levels, requested_level, config
        )

    for level in simpler_levels:
        readability = assess_readability(definitions[level])
        thresholds = config["readability"][level]
        if meets_readability(readability, thresholds):
            return _selection(
                definitions[level],
                level,
                "simpler_level",
                f"No {requested_level} definition is available; showing the "
                f"reviewed {level} definition.",
                readability,
                thresholds,
                True,
            )

    if simpler_levels:
        return _warning_selection(
            entry, definitions, levels, requested_level, config
        )
    return None


def _warning_selection(
    entry: dict[str, Any],
    definitions: dict[str, str],
    levels: list[str],
    requested_level: str,
    config: dict[str, Any],
) -> dict[str, Any] | None:
    available = [level for level in levels if definitions.get(level)]
    if not available:
        return None
    selected_level = available[0]
    readability = assess_readability(definitions[selected_level])
    thresholds = config["readability"][selected_level]
    return _selection(
        definitions[selected_level],
        selected_level,
        "readability_warning",
        f"No reviewed {requested_level} definition meets the readability rule. "
        f"The {selected_level} definition is shown unchanged; the assistant "
        "does not rewrite it.",
        readability,
        thresholds,
        False,
    )


def _selection(
    text: str,
    level: str,
    selection: str,
    note: str,
    readability: dict[str, Any],
    thresholds: dict[str, Any],
    meets: bool,
) -> dict[str, Any]:
    return {
        "text": text,
        "level": level,
        "selection": selection,
        "note": note,
        "readability": readability,
        "thresholds": thresholds,
        "meets_readability_rule": meets,
    }


def get_worked_examples(
    glossary: dict[str, Any],
    raw_term: str,
    *,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return reviewed worked examples, or an explicit unavailable status."""

    cfg = config or load_config()
    resolution = resolve_term(glossary, raw_term)
    if resolution["status"] != "found":
        result = _not_found_result(
            glossary,
            resolution,
            resolve_level(None, cfg),
        )
        result["worked_examples"] = []
        result["message"] = (
            resolution.get("message", "")
            or "No reviewed worked example is available for this term."
        )
        return result

    entry = resolution["entry"]
    examples = deepcopy(entry.get("worked_examples", []))
    if not examples:
        return {
            "status": "examples_unavailable",
            "term": entry["term"],
            "term_id": entry["term_id"],
            "message": (
                "No reviewed worked example is available for this term. The "
                "assistant will not invent one."
            ),
            "worked_examples": [],
            "source": entry.get("source", ""),
            "course": _public_course(glossary),
            "review": _public_review(glossary),
        }

    return {
        "status": "found",
        "term": entry["term"],
        "term_id": entry["term_id"],
        "message": f"{len(examples)} reviewed worked example"
        f"{'' if len(examples) == 1 else 's'} available.",
        "worked_examples": examples,
        "source": entry.get("source", ""),
        "course": _public_course(glossary),
        "review": _public_review(glossary),
    }


def glossary_summary(glossary: dict[str, Any]) -> dict[str, Any]:
    """Return a compact, serializable glossary listing."""

    return {
        "course": _public_course(glossary),
        "term_count": len(glossary.get("terms", [])),
        "terms": [
            {
                "term_id": term["term_id"],
                "term": term["term"],
                "aliases": list(term.get("aliases", [])),
                "available_levels": list(term.get("available_levels", [])),
                "example_count": len(term.get("worked_examples", [])),
            }
            for term in glossary.get("terms", [])
        ],
        "source": glossary.get("source", {}),
        "review": _public_review(glossary),
    }


def _public_term(term: dict[str, Any]) -> dict[str, Any]:
    return {
        "term_id": term.get("term_id", ""),
        "term": term.get("term", ""),
        "available_levels": list(term.get("available_levels", [])),
    }


def _public_course(glossary: dict[str, Any]) -> dict[str, Any]:
    course = glossary.get("course", {})
    return {
        "course_id": course.get("course_id", ""),
        "title": course.get("title", ""),
        "version": course.get("version", ""),
    }


def _public_review(glossary: dict[str, Any]) -> dict[str, Any]:
    course = glossary.get("course", {})
    return {
        "status": course.get("review_status", ""),
        "reviewed_by": course.get("reviewed_by", ""),
        "reviewed_at": course.get("reviewed_at", ""),
    }


def _not_found_result(
    glossary: dict[str, Any],
    resolution: dict[str, Any],
    requested_level: str,
) -> dict[str, Any]:
    return {
        "status": resolution["status"],
        "term": resolution.get("term", ""),
        "requested_level": requested_level,
        "message": resolution.get("message", ""),
        "suggestions": list(resolution.get("suggestions", [])),
        "candidates": list(resolution.get("candidates", [])),
        "definition": None,
        "learning_hint": None,
        "worked_examples": [],
        "related_terms": [],
        "common_misconceptions": [],
        "study_prompt": None,
        "course": _public_course(glossary),
        "review": _public_review(glossary),
    }
