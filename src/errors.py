"""Application error types with stable machine-readable codes."""

from __future__ import annotations

from typing import Any


class VocabCompanionError(Exception):
    """Base class for expected, user-facing failures."""

    code = "vocab_companion_error"

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.field = field
        self.code = code or self.code
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"error": self.code, "message": self.message}
        if self.field:
            payload["field"] = self.field
        if self.details:
            payload["details"] = self.details
        return payload


class ConfigError(VocabCompanionError):
    """The configuration file is missing or invalid."""

    code = "config_error"


class GlossaryError(VocabCompanionError):
    """The glossary file could not be read or structurally parsed."""

    code = "glossary_error"


class FeedbackError(VocabCompanionError):
    """A feedback record is invalid or could not be stored."""

    code = "feedback_error"


class InputError(VocabCompanionError):
    """A command input value is invalid."""

    code = "input_error"


class NotFoundError(VocabCompanionError):
    """A requested reviewed glossary entry does not exist."""

    code = "not_found"
