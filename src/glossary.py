"""Loading, normalization, and validation of reviewed course glossaries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import default_glossary_path, load_config
from .errors import GlossaryError
from .readability import assess_readability, meets_readability
from .text import normalize_term

_CRITICAL = "critical"
_WARNING = "warning"


def _text(value: Any, *, field: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise GlossaryError(f"`{field}` must be text.", field=field)
    return " ".join(value.split()).strip()


def _string_list(value: Any, *, field: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        values: list[Any] = [value]
    elif isinstance(value, list):
        values = value
    else:
        raise GlossaryError(
            f"`{field}` must be text or a list of text.", field=field
        )

    result: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(values, start=1):
        text = _text(item, field=f"{field}[{index}]")
        if not text:
            continue
        key = text.casefold()
        if key not in seen:
            seen.add(key)
            result.append(text)
    return result


def _normalize_definitions(value: Any, *, field: str) -> dict[str, str]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise GlossaryError(f"`{field}` must be an object.", field=field)
    definitions: dict[str, str] = {}
    for raw_level, raw_text in value.items():
        if not isinstance(raw_level, str) or not raw_level.strip():
            raise GlossaryError(
                f"`{field}` keys must be non-empty level names.", field=field
            )
        level = raw_level.strip().casefold()
        definitions[level] = _text(raw_text, field=f"{field}.{level}")
    return definitions


def _normalize_examples(value: Any, *, field: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise GlossaryError(f"`{field}` must be a list.", field=field)

    examples: list[dict[str, Any]] = []
    for index, raw in enumerate(value, start=1):
        item_field = f"{field}[{index}]"
        if not isinstance(raw, dict):
            raise GlossaryError(f"`{item_field}` must be an object.", field=item_field)
        examples.append(
            {
                "title": _text(raw.get("title"), field=f"{item_field}.title"),
                "scenario": _text(
                    raw.get("scenario"), field=f"{item_field}.scenario"
                ),
                "steps": _string_list(
                    raw.get("steps"), field=f"{item_field}.steps"
                ),
                "takeaway": _text(
                    raw.get("takeaway"), field=f"{item_field}.takeaway"
                ),
            }
        )
    return examples


def normalize_glossary(
    data: dict[str, Any],
    *,
    source_name: str = "",
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert a parsed glossary object into the internal reviewed shape."""

    if not isinstance(data, dict):
        raise GlossaryError("Glossary root must be an object.", field="glossary")

    cfg = config or load_config()
    levels = list(cfg["glossary"]["levels"])
    course_data = data.get("course")
    if course_data is None:
        raise GlossaryError("Glossary must include a `course` object.", field="course")
    if not isinstance(course_data, dict):
        raise GlossaryError("`course` must be an object.", field="course")

    terms_data = data.get("terms")
    if terms_data is None:
        terms_data = []
    if not isinstance(terms_data, list):
        raise GlossaryError("`terms` must be a list.", field="terms")

    course = {
        "course_id": _text(course_data.get("course_id"), field="course.course_id"),
        "title": _text(course_data.get("title"), field="course.title"),
        "description": _text(
            course_data.get("description"), field="course.description"
        ),
        "review_status": _text(
            course_data.get("review_status"), field="course.review_status"
        ),
        "reviewed_by": _text(
            course_data.get("reviewed_by"), field="course.reviewed_by"
        ),
        "reviewed_at": _text(
            course_data.get("reviewed_at"), field="course.reviewed_at"
        ),
        "version": _text(course_data.get("version"), field="course.version"),
        "source": _text(course_data.get("source"), field="course.source"),
    }

    terms: list[dict[str, Any]] = []
    for index, raw in enumerate(terms_data, start=1):
        field = f"terms[{index}]"
        if not isinstance(raw, dict):
            raise GlossaryError(f"`{field}` must be an object.", field=field)

        term_id = _text(
            raw.get("term_id", raw.get("id")), field=f"{field}.term_id"
        )
        term = _text(raw.get("term", raw.get("name")), field=f"{field}.term")
        aliases = _string_list(raw.get("aliases"), field=f"{field}.aliases")
        definitions = _normalize_definitions(
            raw.get("definitions"), field=f"{field}.definitions"
        )
        examples = _normalize_examples(
            raw.get("worked_examples"), field=f"{field}.worked_examples"
        )
        normalized_term = normalize_term(term)
        normalized_aliases: list[str] = []
        for alias in aliases:
            normalized_alias = normalize_term(alias)
            if (
                normalized_alias
                and normalized_alias != normalized_term
                and normalized_alias not in normalized_aliases
            ):
                normalized_aliases.append(normalized_alias)

        terms.append(
            {
                "index": index,
                "term_id": term_id,
                "term": term,
                "normalized_term": normalized_term,
                "aliases": aliases,
                "normalized_aliases": normalized_aliases,
                "definitions": definitions,
                "available_levels": [
                    level for level in levels if definitions.get(level)
                ],
                "learning_hint": _text(
                    raw.get("learning_hint"), field=f"{field}.learning_hint"
                ),
                "worked_examples": examples,
                "related_terms": _string_list(
                    raw.get("related_terms"), field=f"{field}.related_terms"
                ),
                "common_misconceptions": _string_list(
                    raw.get("common_misconceptions"),
                    field=f"{field}.common_misconceptions",
                ),
                "source": _text(raw.get("source"), field=f"{field}.source"),
            }
        )

    term_index: dict[str, list[int]] = {}
    alias_index: dict[str, list[int]] = {}
    for position, term in enumerate(terms):
        key = term["normalized_term"]
        if key:
            term_index.setdefault(key, []).append(position)
        for alias in term["normalized_aliases"]:
            alias_index.setdefault(alias, []).append(position)

    schema_version = _text(
        data.get("schema_version", "1.0"), field="schema_version"
    ) or "1.0"
    return {
        "schema_version": schema_version,
        "course": course,
        "terms": terms,
        "source": {"name": source_name, "format": "json"},
        "indexes": {"term": term_index, "alias": alias_index},
    }


def load_glossary(
    path: str | Path | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load a reviewed JSON glossary from disk."""

    cfg = config or load_config()
    glossary_path = Path(path) if path is not None else default_glossary_path(cfg)
    if not glossary_path.is_file():
        raise GlossaryError(
            f"Glossary file not found: {glossary_path}", field="glossary_file"
        )
    if glossary_path.suffix.casefold() != ".json":
        raise GlossaryError(
            "Glossary files must use the .json format.", field="glossary_file"
        )

    try:
        size = glossary_path.stat().st_size
    except OSError as exc:
        raise GlossaryError(
            f"Could not inspect glossary file: {exc}", field="glossary_file"
        ) from exc
    if size > cfg["glossary"]["max_file_bytes"]:
        raise GlossaryError(
            f"Glossary file is larger than the "
            f"{cfg['glossary']['max_file_bytes']}-byte limit.",
            field="glossary_file",
        )

    try:
        text = glossary_path.read_text(encoding="utf-8-sig")
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GlossaryError(
            f"Glossary JSON is invalid at line {exc.lineno}, column {exc.colno}: "
            f"{exc.msg}",
            field="glossary_file",
        ) from exc
    except (OSError, UnicodeError) as exc:
        raise GlossaryError(
            f"Glossary file must be readable UTF-8 text: {exc}",
            field="glossary_file",
        ) from exc

    return normalize_glossary(
        data, source_name=glossary_path.name, config=cfg
    )


def validate_glossary(
    glossary: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Check review metadata, structure, references, and readability."""

    cfg = config or load_config()
    levels = list(cfg["glossary"]["levels"])
    thresholds_by_level = cfg["readability"]
    course = glossary.get("course", {})
    terms = glossary.get("terms", [])
    flags: list[dict[str, Any]] = []

    def add(
        code: str,
        severity: str,
        message: str,
        *,
        scope: str = "course",
        term: dict[str, Any] | None = None,
        evidence: dict[str, Any] | None = None,
    ) -> None:
        flags.append(
            {
                "code": code,
                "severity": severity,
                "scope": scope,
                "term_id": term.get("term_id") if term else None,
                "term": term.get("term") if term else None,
                "message": message,
                "evidence": evidence or {},
                "requires_human_review": True,
            }
        )

    if not course.get("course_id"):
        add("missing_course_id", _WARNING, "The glossary has no course ID.")
    if not course.get("title"):
        add("missing_course_title", _WARNING, "The glossary has no course title.")
    if course.get("review_status") != "reviewed":
        add(
            "glossary_not_reviewed",
            _CRITICAL,
            "The glossary is not marked as reviewed. Unreviewed definitions "
            "must not be presented as course vocabulary.",
            evidence={"review_status": course.get("review_status")},
        )
    if not course.get("reviewed_by"):
        add(
            "missing_reviewer",
            _WARNING,
            "The glossary does not name the reviewer or review group.",
        )
    if not course.get("reviewed_at"):
        add(
            "missing_review_date",
            _WARNING,
            "The glossary does not record when it was reviewed.",
        )
    if not course.get("version"):
        add("missing_glossary_version", _WARNING, "The glossary has no version.")
    if not course.get("source"):
        add("missing_course_source", _WARNING, "The glossary has no source.")
    if glossary.get("schema_version") != "1.0":
        add(
            "unsupported_schema_version",
            _WARNING,
            "The glossary schema version is not the supported 1.0 version.",
            evidence={"schema_version": glossary.get("schema_version")},
        )

    if not terms:
        add(
            "empty_glossary",
            _CRITICAL,
            "The glossary contains no terms to retrieve.",
        )
        return _summarize(flags)

    canonical_positions: dict[str, int] = {}
    for position, term in enumerate(terms):
        key = term.get("normalized_term", "")
        if key and key not in canonical_positions:
            canonical_positions[key] = position

    seen_ids: dict[str, dict[str, Any]] = {}
    seen_terms: dict[str, dict[str, Any]] = {}
    seen_aliases: dict[str, dict[str, Any]] = {}

    for term in terms:
        term_id = term.get("term_id", "")
        term_text = term.get("term", "")
        normalized = term.get("normalized_term", "")
        definitions = term.get("definitions", {})
        examples = term.get("worked_examples", [])

        if not term_id:
            add(
                "missing_term_id",
                _CRITICAL,
                "The term has no ID, which makes review and feedback traceability "
                "incomplete.",
                scope="term",
                term=term,
            )
        else:
            id_key = term_id.casefold()
            if id_key in seen_ids:
                add(
                    "duplicate_term_id",
                    _CRITICAL,
                    f"Term ID `{term_id}` is also used by `{seen_ids[id_key]['term']}`.",
                    scope="term",
                    term=term,
                    evidence={"first_term": seen_ids[id_key]["term"]},
                )
            else:
                seen_ids[id_key] = term

        if not term_text:
            add(
                "missing_term",
                _CRITICAL,
                "The glossary entry has no term text.",
                scope="term",
                term=term,
            )
        elif normalized:
            if normalized in seen_terms:
                add(
                    "duplicate_term",
                    _CRITICAL,
                    f"Term `{term_text}` duplicates `{seen_terms[normalized]['term']}`.",
                    scope="term",
                    term=term,
                )
            else:
                seen_terms[normalized] = term

        for alias in term.get("normalized_aliases", []):
            if alias in canonical_positions and (
                terms[canonical_positions[alias]] is not term
            ):
                add(
                    "alias_conflicts_with_term",
                    _CRITICAL,
                    f"Alias `{alias}` is also a canonical term in the glossary.",
                    scope="term",
                    term=term,
                    evidence={"alias": alias},
                )
            if alias in seen_aliases and seen_aliases[alias] is not term:
                add(
                    "duplicate_alias",
                    _CRITICAL,
                    f"Alias `{alias}` is also used by `{seen_aliases[alias]['term']}`.",
                    scope="term",
                    term=term,
                    evidence={"alias": alias},
                )
            else:
                seen_aliases[alias] = term

        if not definitions:
            add(
                "missing_definitions",
                _CRITICAL,
                "The term has no definitions.",
                scope="term",
                term=term,
            )
        else:
            for level in levels:
                definition = definitions.get(level, "")
                if not definition:
                    severity = _CRITICAL if level == levels[0] else _WARNING
                    add(
                        "missing_beginner_definition"
                        if level == levels[0]
                        else "missing_level_definition",
                        severity,
                        f"The term has no {level} definition.",
                        scope="definition",
                        term=term,
                        evidence={"level": level},
                    )
                    continue
                metrics = assess_readability(definition)
                thresholds = thresholds_by_level[level]
                if not meets_readability(metrics, thresholds):
                    add(
                        "definition_above_readability",
                        _WARNING,
                        f"The {level} definition exceeds the configured readability "
                        "rule. It is shown unchanged; the assistant does not rewrite it.",
                        scope="definition",
                        term=term,
                        evidence={
                            "level": level,
                            "readability": metrics,
                            "thresholds": thresholds,
                        },
                    )
            for level in sorted(set(definitions) - set(levels)):
                add(
                    "unknown_definition_level",
                    _WARNING,
                    f"Definition level `{level}` is not configured.",
                    scope="definition",
                    term=term,
                    evidence={"level": level},
                )

        if not term.get("learning_hint"):
            add(
                "missing_learning_hint",
                _WARNING,
                "The term has no reviewed learning hint.",
                scope="term",
                term=term,
            )

        if not examples:
            add(
                "missing_worked_examples",
                _CRITICAL,
                "The term has no reviewed worked example. The assistant will not "
                "invent one.",
                scope="example",
                term=term,
            )
        else:
            for example_index, example in enumerate(examples, start=1):
                if not example.get("title"):
                    add(
                        "missing_example_title",
                        _WARNING,
                        f"Worked example {example_index} has no title.",
                        scope="example",
                        term=term,
                    )
                if not example.get("scenario"):
                    add(
                        "missing_example_scenario",
                        _WARNING,
                        f"Worked example {example_index} has no scenario.",
                        scope="example",
                        term=term,
                    )
                if not example.get("steps"):
                    add(
                        "incomplete_worked_example",
                        _CRITICAL,
                        f"Worked example {example_index} has no steps.",
                        scope="example",
                        term=term,
                    )
                if not example.get("takeaway"):
                    add(
                        "missing_example_takeaway",
                        _WARNING,
                        f"Worked example {example_index} has no takeaway.",
                        scope="example",
                        term=term,
                    )

        if not term.get("source"):
            add(
                "missing_term_source",
                _WARNING,
                "The term does not record its review source.",
                scope="term",
                term=term,
            )

        for related in term.get("related_terms", []):
            if normalize_term(related) not in canonical_positions:
                add(
                    "unknown_related_term",
                    _WARNING,
                    f"Related term `{related}` is not in the glossary.",
                    scope="term",
                    term=term,
                    evidence={"related_term": related},
                )

    return _summarize(flags)


def _summarize(flags: list[dict[str, Any]]) -> dict[str, Any]:
    severity_rank = {_CRITICAL: 0, _WARNING: 1}
    scope_rank = {"course": 0, "term": 1, "definition": 2, "example": 3}
    flags.sort(
        key=lambda flag: (
            severity_rank.get(flag["severity"], 2),
            scope_rank.get(flag["scope"], 4),
            flag.get("term_id") or "",
            flag["code"],
            flag["message"],
        )
    )
    critical_count = sum(1 for flag in flags if flag["severity"] == _CRITICAL)
    warning_count = sum(1 for flag in flags if flag["severity"] == _WARNING)
    codes = sorted({flag["code"] for flag in flags})
    return {
        "flags": flags,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "total_count": len(flags),
        "flag_codes": codes,
        "has_critical": critical_count > 0,
        "ready": critical_count == 0,
        "requires_human_review": True,
        "summary": (
            f"{critical_count} critical and {warning_count} warning"
            f"{'' if warning_count == 1 else 's'}."
        ),
    }
