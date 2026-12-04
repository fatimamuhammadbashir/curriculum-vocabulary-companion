"""Vercel serverless entry point for Wordbank."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.service import build_service  # noqa: E402
from src.web_server import WordbankHandler  # noqa: E402

RUNTIME_DIR = Path(os.environ.get("WORDBANK_RUNTIME", "/tmp/var"))
FEEDBACK_DIR = RUNTIME_DIR / "feedback"
FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
SERVICE = build_service(feedback_dir=FEEDBACK_DIR)

APP_SERVER = SimpleNamespace(
    service=SERVICE,
    static_dir=ROOT / "frontend" / "dist",
    cors_origins=set(),
)


class handler(WordbankHandler):
    """Expose the existing handler with a serverless app context."""

    @property
    def app_server(self) -> SimpleNamespace:
        return APP_SERVER

    def _restore_original_path(self) -> None:
        original = self.headers.get("X-Original-Path", "")
        if (
            original.startswith("/api/")
            and "\r" not in original
            and "\n" not in original
        ):
            self.path = original

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        self._restore_original_path()
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        self._restore_original_path()
        super().do_POST()

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib naming
        self._restore_original_path()
        super().do_OPTIONS()
