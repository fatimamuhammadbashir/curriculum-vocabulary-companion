"""Term normalization and deterministic spelling suggestions."""

from __future__ import annotations

import difflib
import re
import unicodedata
from typing import Iterable


def normalize_term(value: object) -> str:
    """Normalize a learner-supplied term for exact and alias matching.

    Case, surrounding punctuation, repeated spaces, hyphens, underscores, and
    slashes are normalized. Symbols that are part of technical names, such as
    ``+`` and ``#``, are preserved.
    """

    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKC", value).casefold()
    text = re.sub(r"[-_/]+", " ", text)
    text = re.sub(r"[^0-9a-z+#. ]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text


def suggest_terms(
    raw_term: str,
    candidates: Iterable[str],
    *,
    limit: int = 3,
) -> list[str]:
    """Return reviewed terms close to an unknown input, without inventing one."""

    normalized = normalize_term(raw_term)
    if not normalized or limit <= 0:
        return []

    by_key: dict[str, str] = {}
    for candidate in candidates:
        key = normalize_term(candidate)
        if key and key not in by_key:
            by_key[key] = candidate.strip()

    matches = difflib.get_close_matches(
        normalized, list(by_key), n=limit, cutoff=0.6
    )
    suggestions = [by_key[key] for key in matches]

    for key, display in by_key.items():
        if len(suggestions) >= limit:
            break
        if display in suggestions:
            continue
        if key.startswith(normalized) or normalized in key:
            suggestions.append(display)

    return suggestions[:limit]
