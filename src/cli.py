"""Command line interface for the curriculum vocabulary companion."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .config import PROJECT_ROOT, load_config
from .errors import VocabCompanionError
from .feedback import capture_feedback, feedback_file_path
from .glossary import load_glossary, validate_glossary
from .render import (
    render_examples,
    render_feedback,
    render_glossary,
    render_lookup,
    render_validation,
    to_json,
)
from .retrieval import get_worked_examples, glossary_summary, lookup_term


def _port_number(value: str) -> int:
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("port must be a whole number") from None
    if port < 1 or port > 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def build_parser() -> argparse.ArgumentParser:
    """Build the command line parser."""

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        help="Path to a JSON configuration file (defaults to project config.json).",
    )
    common.add_argument(
        "--glossary",
        help="Path to a reviewed glossary JSON file (defaults to configured path).",
    )
    common.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print machine-readable JSON.",
    )

    parser = argparse.ArgumentParser(
        prog="vocab.py",
        description="Look up reviewed course vocabulary and capture local feedback.",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command")

    subparsers.add_parser(
        "glossary",
        parents=[common],
        help="List reviewed glossary terms.",
        description="List reviewed glossary terms.",
    )

    lookup_parser = subparsers.add_parser(
        "lookup",
        parents=[common],
        help="Look up a term and select a reviewed definition.",
        description="Look up a term and select a reviewed definition.",
    )
    lookup_parser.add_argument("term", help="Term or reviewed alias to look up.")
    lookup_parser.add_argument(
        "--level",
        help="Learner level: beginner, intermediate, or advanced.",
    )

    example_parser = subparsers.add_parser(
        "example",
        parents=[common],
        help="Show reviewed worked examples for a term.",
        description="Show reviewed worked examples for a term.",
    )
    example_parser.add_argument("term", help="Term or reviewed alias.")

    feedback_parser = subparsers.add_parser(
        "feedback",
        parents=[common],
        help="Capture local feedback for a known or unknown term.",
        description="Capture local feedback for a known or unknown term.",
    )
    feedback_parser.add_argument("term", help="Term the learner was looking up.")
    feedback_parser.add_argument(
        "--rating",
        required=True,
        help="Feedback rating, for example helpful or not_helpful.",
    )
    feedback_parser.add_argument("--comment", default="", help="Optional comment.")
    feedback_parser.add_argument(
        "--level",
        help="Learner level: beginner, intermediate, or advanced.",
    )
    feedback_parser.add_argument(
        "--feedback-dir",
        help="Local directory for feedback.jsonl (defaults to configured path).",
    )

    subparsers.add_parser(
        "validate",
        parents=[common],
        help="Validate the reviewed glossary.",
        description="Validate the reviewed glossary.",
    )

    serve_parser = subparsers.add_parser(
        "serve-ui",
        parents=[common],
        help="Serve the Wordbank browser app and local JSON API.",
        description=(
            "Serve the built React app and the read-only glossary API on the "
            "local machine. Feedback posted by the browser is written to the "
            "same local JSONL store as the CLI."
        ),
    )
    serve_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind address (default: 127.0.0.1).",
    )
    serve_parser.add_argument(
        "--port",
        type=_port_number,
        default=8000,
        help="Local port (default: 8000).",
    )
    serve_parser.add_argument(
        "--static-dir",
        help="Directory containing the built frontend (default: frontend/dist).",
    )
    serve_parser.add_argument(
        "--feedback-dir",
        help="Local feedback directory for the browser app (defaults to config).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one CLI command and return a process exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    try:
        config_path = Path(args.config) if args.config else _default_config_path()
        config = load_config(config_path)
        glossary = load_glossary(args.glossary, config)

        if args.command == "glossary":
            summary = glossary_summary(glossary)
            print(to_json(summary) if args.as_json else render_glossary(summary))
            return 0

        if args.command == "lookup":
            result = lookup_term(
                glossary,
                args.term,
                level=args.level,
                config=config,
            )
            print(to_json(result) if args.as_json else render_lookup(result))
            return 0 if result["status"] == "found" else 1

        if args.command == "example":
            result = get_worked_examples(glossary, args.term, config=config)
            print(to_json(result) if args.as_json else render_examples(result))
            return 0 if result["status"] == "found" else 1

        if args.command == "feedback":
            record = capture_feedback(
                glossary,
                args.term,
                args.rating,
                comment=args.comment,
                level=args.level,
                config=config,
                storage_dir=args.feedback_dir,
            )
            path = feedback_file_path(
                config,
                storage_dir=args.feedback_dir,
            )
            if args.as_json:
                print(
                    to_json(
                        {
                            "status": "stored",
                            "feedback": record,
                            "file": str(path),
                        }
                    )
                )
            else:
                print(render_feedback(record, path=path))
            return 0

        if args.command == "validate":
            report = validate_glossary(glossary, config)
            print(to_json(report) if args.as_json else render_validation(report))
            return 0 if report["ready"] else 1

        if args.command == "serve-ui":
            from .service import VocabularyService
            from .web_server import run_web_server

            service = VocabularyService(
                glossary,
                config,
                feedback_dir=args.feedback_dir,
            )
            try:
                return run_web_server(
                    service,
                    host=args.host,
                    port=args.port,
                    static_dir=args.static_dir,
                )
            except OSError as exc:
                print(f"Error: could not start server: {exc}", file=sys.stderr)
                return 2

        parser.error(f"Unknown command: {args.command}")
        return 2
    except VocabCompanionError as exc:
        if getattr(args, "as_json", False):
            print(to_json(exc.to_dict()))
        else:
            print(f"Error: {exc.message}", file=sys.stderr)
        return 2


def _default_config_path() -> Path | None:
    candidate = PROJECT_ROOT / "config.json"
    return candidate if candidate.is_file() else None


if __name__ == "__main__":
    raise SystemExit(main())
