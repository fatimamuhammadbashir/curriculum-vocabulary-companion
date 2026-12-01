"""Markdown/text rendering for the vocabulary companion."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def to_json(payload: Any) -> str:
    """Render a machine-readable payload deterministically."""

    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)


def render_lookup(result: dict[str, Any]) -> str:
    """Render a lookup result, including explicit misses."""

    status = str(result.get("status", ""))
    lines = [
        f"Term: {result.get('term') or '(empty)'}",
        f"Status: {status}",
    ]
    course = result.get("course") or {}
    if course:
        title = course.get("title") or "Untitled course"
        course_id = course.get("course_id") or "no course ID"
        version = course.get("version") or "unversioned"
        lines.append(f"Course: {title} ({course_id}, v{version})")

    if status == "found":
        definition = result.get("definition") or {}
        lines.append(
            f"Definition ({definition.get('level', 'unknown')}, "
            f"{definition.get('selection', 'reviewed')}): "
            f"{definition.get('text', '')}"
        )
        _append_readability(lines, definition)
        note = definition.get("note")
        if note:
            lines.append(f"Selection note: {note}")
        if result.get("learning_hint"):
            lines.append(f"Learning hint: {result['learning_hint']}")
        if result.get("related_terms"):
            lines.append("Related terms: " + ", ".join(result["related_terms"]))
        if result.get("common_misconceptions"):
            lines.append("Common misconceptions:")
            for item in result["common_misconceptions"]:
                lines.append(f"- {item}")
        examples = result.get("worked_examples") or []
        if examples:
            titles = ", ".join(example.get("title", "Untitled") for example in examples)
            lines.append(f"Worked examples ({len(examples)}): {titles}")
        if result.get("study_prompt"):
            lines.append(f"Study prompt: {result['study_prompt']}")
        if result.get("source"):
            lines.append(f"Source: {result['source']}")
        _append_review(lines, result)
        return "\n".join(lines)

    lines.append("Definition: not available (no definition was generated).")
    if result.get("message"):
        lines.append(f"Message: {result['message']}")
    if result.get("suggestions"):
        lines.append("Suggestions: " + ", ".join(result["suggestions"]))
    if result.get("candidates"):
        lines.append("Candidate entries:")
        for candidate in result["candidates"]:
            levels = ", ".join(candidate.get("available_levels", []))
            lines.append(
                f"- {candidate.get('term', '')} "
                f"[{candidate.get('term_id', '')}] levels: {levels}"
            )
    if result.get("available_levels"):
        lines.append("Available reviewed levels: " + ", ".join(result["available_levels"]))
    if result.get("learning_hint"):
        lines.append(f"Learning hint: {result['learning_hint']}")
    if result.get("worked_examples"):
        lines.append(f"Reviewed worked examples: {len(result['worked_examples'])}")
    _append_review(lines, result)
    return "\n".join(lines)


def render_examples(result: dict[str, Any]) -> str:
    """Render reviewed worked examples or an explicit unavailable status."""

    status = str(result.get("status", ""))
    lines = [
        f"Term: {result.get('term') or '(empty)'}",
        f"Status: {status}",
    ]
    if result.get("message"):
        lines.append(f"Message: {result['message']}")
    examples = result.get("worked_examples") or []
    if not examples:
        lines.append("Worked examples: none available (none were generated).")
    for index, example in enumerate(examples, start=1):
        lines.append("")
        lines.append(f"Example {index}: {example.get('title') or 'Untitled'}")
        lines.append(f"Scenario: {example.get('scenario', '')}")
        lines.append("Steps:")
        for step_index, step in enumerate(example.get("steps", []), start=1):
            lines.append(f"  {step_index}. {step}")
        lines.append(f"Takeaway: {example.get('takeaway', '')}")
    if result.get("source"):
        lines.append(f"Source: {result['source']}")
    _append_review(lines, result)
    return "\n".join(lines)


def render_glossary(summary: dict[str, Any]) -> str:
    """Render the course glossary listing."""

    course = summary.get("course") or {}
    review = summary.get("review") or {}
    lines = [
        f"Course: {course.get('title') or 'Untitled course'} "
        f"({course.get('course_id') or 'no course ID'})",
        f"Version: {course.get('version') or 'unversioned'}",
        f"Review: {review.get('status') or 'unknown'} by "
        f"{review.get('reviewed_by') or 'unknown reviewer'} on "
        f"{review.get('reviewed_at') or 'unknown date'}",
        f"Terms: {summary.get('term_count', 0)}",
    ]
    terms = summary.get("terms") or []
    if terms:
        lines.append("")
        for term in terms:
            aliases = term.get("aliases") or []
            alias_text = f"; aliases: {', '.join(aliases)}" if aliases else ""
            levels = ", ".join(term.get("available_levels") or [])
            lines.append(
                f"- {term.get('term', '')} [{term.get('term_id', '')}] "
                f"levels: {levels}; examples: {term.get('example_count', 0)}"
                f"{alias_text}"
            )
    return "\n".join(lines)


def render_validation(report: dict[str, Any]) -> str:
    """Render glossary validation results and review flags."""

    ready = bool(report.get("ready"))
    lines = [
        f"Validation: {'ready' if ready else 'needs review'}",
        f"Critical: {report.get('critical_count', 0)}",
        f"Warnings: {report.get('warning_count', 0)}",
        f"Human review required: "
        f"{'yes' if report.get('requires_human_review') else 'no'}",
    ]
    flags = report.get("flags") or []
    if not flags:
        lines.append("No issues found.")
        return "\n".join(lines)
    lines.append("")
    for flag in flags:
        term = flag.get("term") or flag.get("scope") or "course"
        lines.append(
            f"[{flag.get('severity', 'unknown')}] {flag.get('code', '')} "
            f"({term}): {flag.get('message', '')}"
        )
    return "\n".join(lines)


def render_feedback(
    record: dict[str, Any],
    *,
    path: str | Path | None = None,
) -> str:
    """Render a stored feedback record without exposing definition text."""

    lines = [
        f"Feedback stored: {record.get('feedback_id', '')}",
        f"Term: {record.get('term', '')}",
        f"Term status: {record.get('term_status', '')}",
        f"Rating: {record.get('rating', '')}",
        f"Requested level: {record.get('requested_level', '')}",
    ]
    if record.get("term_id"):
        lines.append(f"Term ID: {record['term_id']}")
    if record.get("definition_level"):
        lines.append(f"Selected definition level: {record['definition_level']}")
    if record.get("comment"):
        lines.append(f"Comment: {record['comment']}")
    if path is not None:
        lines.append(f"File: {Path(path)}")
    lines.append(
        "Privacy: stored locally; no definition text was recorded."
    )
    return "\n".join(lines)


def _append_readability(
    lines: list[str], definition: dict[str, Any]
) -> None:
    metrics = definition.get("readability") or {}
    thresholds = definition.get("thresholds") or {}
    if not metrics:
        return
    lines.append(
        "Readability: "
        f"{metrics.get('word_count', 0)} words; "
        f"average sentence {metrics.get('average_sentence_words', 0)} words; "
        f"{'within' if definition.get('meets_readability_rule') else 'above'} "
        f"the {definition.get('level', 'selected')} rule "
        f"(max {thresholds.get('max_words', '?')} words, "
        f"max average {thresholds.get('max_average_sentence_words', '?')})."
    )


def _append_review(lines: list[str], result: dict[str, Any]) -> None:
    review = result.get("review") or {}
    if review:
        lines.append(
            f"Review: {review.get('status') or 'unknown'} by "
            f"{review.get('reviewed_by') or 'unknown reviewer'} on "
            f"{review.get('reviewed_at') or 'unknown date'}"
        )
