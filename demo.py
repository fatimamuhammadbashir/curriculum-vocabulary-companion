"""Deterministic demonstration of the curriculum vocabulary companion."""

from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.config import PROJECT_ROOT, load_config
from src.feedback import capture_feedback, load_feedback_records
from src.glossary import load_glossary, validate_glossary
from src.render import (
    render_examples,
    render_feedback,
    render_glossary,
    render_lookup,
    render_validation,
)
from src.retrieval import get_worked_examples, glossary_summary, lookup_term

DEMO_TIMESTAMP = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs" / "demo_transcript.md"


def build_demo_transcript() -> str:
    """Build a short, repeatable transcript using reviewed sample data."""

    config = load_config(PROJECT_ROOT / "config.json")
    glossary = load_glossary(config=config)
    summary = glossary_summary(glossary)
    validation = validate_glossary(glossary, config)

    sections: list[str] = [
        "# Curriculum Vocabulary Companion - Deterministic Demo",
        (
            "This transcript uses the reviewed sample glossary. It is "
            "repeatable: the feedback timestamp is fixed and feedback is stored "
            "in a temporary local directory that is removed after the run."
        ),
        "## 1. Course glossary",
        render_glossary(summary),
        "## 2. Glossary validation",
        render_validation(validation),
        "## 3. Definition retrieval and learner-level selection",
        render_lookup(
            lookup_term(glossary, "algorithm", level="beginner", config=config)
        ),
        render_lookup(
            lookup_term(
                glossary,
                "application programming interface",
                level="intermediate",
                config=config,
            )
        ),
        "## 4. Worked examples",
        render_examples(
            get_worked_examples(glossary, "debugging", config=config)
        ),
        "## 5. Unknown-term handling",
        render_lookup(
            lookup_term(glossary, "algoritm", level="beginner", config=config)
        ),
    ]

    runtime_root = PROJECT_ROOT / "var"
    runtime_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="demo-feedback-", dir=runtime_root
    ) as temporary_feedback:
        known = capture_feedback(
            glossary,
            "algorithm",
            "helpful",
            comment="The worked example made the steps clear.",
            level="beginner",
            config=config,
            storage_dir=temporary_feedback,
            now=DEMO_TIMESTAMP,
        )
        unknown = capture_feedback(
            glossary,
            "quantum compiler",
            "not_helpful",
            comment="I could not find this term in the glossary.",
            level="beginner",
            config=config,
            storage_dir=temporary_feedback,
            now=DEMO_TIMESTAMP,
        )
        records = load_feedback_records(
            config, storage_dir=temporary_feedback
        )
        sections.extend(
            [
                "## 6. Local feedback capture",
                render_feedback(known),
                render_feedback(unknown),
                (
                    f"Temporary local feedback records read back: {len(records)}. "
                    "The temporary directory was removed after the demo."
                ),
            ]
        )
    try:
        runtime_root.rmdir()
    except OSError:
        pass

    return "\n\n".join(sections) + "\n"


def write_demo_transcript(output_path: str | Path | None = None) -> Path:
    """Write the deterministic transcript and return its path."""

    path = Path(output_path) if output_path is not None else DEFAULT_OUTPUT
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(build_demo_transcript())
    return path


def main() -> int:
    path = write_demo_transcript()
    print(f"Wrote demo transcript to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
