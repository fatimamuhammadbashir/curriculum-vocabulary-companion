"""Local, privacy-preserving feedback capture.

Feedback is appended to a local JSONL file. The record intentionally stores
only lookup metadata and the learner's rating/comment. It never stores the
reviewed definition text, so the feedback log is not a second glossary copy.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT, load_config, resolve_config_path
from .errors import FeedbackError
from .retrieval import resolve_level, resolve_term, select_definition
from .time_utils import utc_timestamp

FEEDBACK_FILENAME = "feedback.jsonl"
FEEDBACK_SCHEMA_VERSION = "1.0"


def feedback_file_path(
    config: dict[str, Any] | None = None,
    *,
    storage_dir: str | Path | None = None,
    root: str | Path | None = None,
) -> Path:
    """Return the JSONL path used for local feedback."""

    cfg = config or load_config()
    if storage_dir is not None:
        path = Path(storage_dir).expanduser()
        if not path.is_absolute():
            base = Path(root) if root is not None else PROJECT_ROOT
            path = base / path
    else:
        path = resolve_config_path(cfg, "feedback_dir", root=root)
    return path / FEEDBACK_FILENAME


def capture_feedback(
    glossary: dict[str, Any],
    term: str,
    rating: str,
    *,
    comment: str = "",
    level: str | None = None,
    config: dict[str, Any] | None = None,
    storage_dir: str | Path | None = None,
    root: str | Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Validate and append one local feedback record.

    Unknown and ambiguous terms are accepted on purpose: feedback about a
    missing term is useful evidence for the glossary review queue. No
    definition is generated or stored in either case.
    """

    cfg = config or load_config()
    clean_term = _clean_text(
        term,
        field="term",
        max_characters=cfg["feedback"]["max_term_characters"],
    )
    clean_comment = _clean_text(
        comment,
        field="comment",
        max_characters=cfg["feedback"]["max_comment_characters"],
        allow_empty=True,
    )
    rating_key = _normalize_rating(rating, cfg)
    requested_level = resolve_level(level, cfg)
    resolution = resolve_term(glossary, clean_term)

    term_status = resolution["status"]
    term_id: str | None = None
    canonical_term = clean_term
    definition_level: str | None = None
    definition_selection: str | None = None

    if term_status == "found":
        entry = resolution["entry"]
        term_id = entry["term_id"]
        canonical_term = entry["term"]
        selection = select_definition(entry, requested_level, cfg)
        if selection is not None:
            definition_level = selection["level"]
            definition_selection = selection["selection"]

    course = glossary.get("course", {})
    record: dict[str, Any] = {
        "schema_version": FEEDBACK_SCHEMA_VERSION,
        "feedback_id": "",
        "created_at": utc_timestamp(now),
        "term": canonical_term,
        "term_status": term_status,
        "term_id": term_id,
        "requested_level": requested_level,
        "definition_level": definition_level,
        "definition_selection": definition_selection,
        "rating": rating_key,
        "comment": clean_comment or None,
        "glossary": {
            "course_id": course.get("course_id", ""),
            "version": course.get("version", ""),
            "reviewed_at": course.get("reviewed_at", ""),
        },
        "privacy": {
            "local_only": True,
            "definition_text_stored": False,
        },
    }
    record["feedback_id"] = _feedback_id(record)

    path = feedback_file_path(cfg, storage_dir=storage_dir, root=root)
    _append_jsonl(path, record)
    return record


def load_feedback_records(
    config: dict[str, Any] | None = None,
    *,
    storage_dir: str | Path | None = None,
    root: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Read local feedback records for review and tests."""

    cfg = config or load_config()
    path = feedback_file_path(cfg, storage_dir=storage_dir, root=root)
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8-sig") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    payload = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise FeedbackError(
                        f"Feedback file has invalid JSON on line {line_number}.",
                        field="feedback_file",
                    ) from exc
                if not isinstance(payload, dict):
                    raise FeedbackError(
                        f"Feedback record on line {line_number} is not an object.",
                        field="feedback_file",
                    )
                records.append(payload)
    except OSError as exc:
        raise FeedbackError(
            f"Could not read the feedback file: {exc}", field="feedback_file"
        ) from exc
    return records


def _clean_text(
    value: object,
    *,
    field: str,
    max_characters: int,
    allow_empty: bool = False,
) -> str:
    if not isinstance(value, str):
        raise FeedbackError(f"`{field}` must be text.", field=field)
    cleaned = " ".join(value.split())
    if any(not character.isprintable() for character in cleaned):
        raise FeedbackError(
            f"`{field}` must not contain control characters.", field=field
        )
    if not cleaned and not allow_empty:
        raise FeedbackError(f"`{field}` must not be empty.", field=field)
    if len(cleaned) > max_characters:
        raise FeedbackError(
            f"`{field}` must be {max_characters} characters or fewer.",
            field=field,
        )
    return cleaned


def _normalize_rating(rating: object, config: dict[str, Any]) -> str:
    if not isinstance(rating, str):
        raise FeedbackError("`rating` must be text.", field="rating")
    normalized = rating.strip().casefold()
    allowed = list(config["feedback"]["ratings"])
    if normalized not in allowed:
        raise FeedbackError(
            f"`rating` must be one of: {', '.join(allowed)}.", field="rating"
        )
    return normalized


def _feedback_id(record: dict[str, Any]) -> str:
    """Derive a stable ID from the record content and timestamp."""

    identity = {
        "created_at": record["created_at"],
        "term": record["term"],
        "term_status": record["term_status"],
        "term_id": record["term_id"],
        "requested_level": record["requested_level"],
        "definition_level": record["definition_level"],
        "definition_selection": record["definition_selection"],
        "rating": record["rating"],
        "comment": record["comment"],
        "glossary": record["glossary"],
    }
    canonical = json.dumps(
        identity,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return f"fb_{digest}"


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    except OSError as exc:
        raise FeedbackError(
            f"Could not store feedback locally: {exc}", field="feedback_file"
        ) from exc
