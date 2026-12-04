"""Local JSON API and static hosting for the Wordbank browser application.

The existing deterministic glossary engine, feedback store, and validation
rules are reused unchanged. This module only adds a standard-library HTTP
surface, the local development CORS policy, safety headers, and SPA hosting for
the built React client.
"""

from __future__ import annotations

import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__
from .errors import (
    FeedbackError,
    InputError,
    NotFoundError,
    VocabCompanionError,
)
from .service import APP_NAME, SERVICE_NAME, VocabularyService

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATIC_DIR = PROJECT_ROOT / "frontend" / "dist"
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5178",
    "http://127.0.0.1:5178",
)
MAX_BODY_BYTES = 64 * 1024
# Oversized request bodies are drained when they are small enough that doing so
# cannot exhaust the local process. This lets the client receive a clean JSON
# 413 instead of a connection reset on platforms that abort unread request data.
MAX_DRAIN_BYTES = 1024 * 1024

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

STATIC_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'; "
    "frame-ancestors 'none'"
)


class HttpError(Exception):
    """An HTTP-layer error that should be returned as a JSON envelope."""

    def __init__(self, status: int, error_type: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.error_type = error_type
        self.message = message


class WordbankHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address: tuple[str, int],
        service: VocabularyService,
        *,
        static_dir: str | Path | None = None,
        cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS,
    ) -> None:
        super().__init__(address, WordbankHandler)
        self.service = service
        self.static_dir = Path(static_dir) if static_dir else DEFAULT_STATIC_DIR
        self.cors_origins = set(cors_origins)


class WordbankHandler(BaseHTTPRequestHandler):
    server_version = f"Wordbank/{__version__}"

    @property
    def app_server(self) -> WordbankHTTPServer:
        return self.server  # type: ignore[return-value]

    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        return

    # ------------------------------------------------------------------
    # HTTP methods
    # ------------------------------------------------------------------

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib naming
        self.send_response(204)
        self._cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        params = parse_qs(parsed.query, keep_blank_values=True)
        try:
            if path == "/api" or path.startswith("/api/"):
                api_path = path[4:].rstrip("/") or "/"
                self._handle_api_get(api_path, params)
                return
            self._serve_static(path)
        except HttpError as exc:
            self._error(exc.status, exc.error_type, exc.message)
        except NotFoundError as exc:
            self._error(404, "not_found", exc.message, field=exc.field)
        except (FeedbackError, InputError) as exc:
            self._validation_error(exc)
        except VocabCompanionError as exc:
            self._validation_error(exc)
        except ValueError as exc:
            self._error(400, "invalid_request", str(exc))
        except Exception as exc:  # pragma: no cover - defensive boundary
            print(f"Unexpected server error: {exc}", file=sys.stderr)
            self._error(500, "internal_error", "Unexpected server error.")

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if not (path == "/api" or path.startswith("/api/")):
                self._error(404, "not_found", "Unknown API endpoint.")
                return
            api_path = path[4:].rstrip("/") or "/"
            self._handle_api_post(api_path)
        except HttpError as exc:
            self._error(exc.status, exc.error_type, exc.message)
        except NotFoundError as exc:
            self._error(404, "not_found", exc.message, field=exc.field)
        except (FeedbackError, InputError) as exc:
            self._validation_error(exc)
        except VocabCompanionError as exc:
            self._validation_error(exc)
        except ValueError as exc:
            self._error(400, "invalid_request", str(exc))
        except Exception as exc:  # pragma: no cover - defensive boundary
            print(f"Unexpected server error: {exc}", file=sys.stderr)
            self._error(500, "internal_error", "Unexpected server error.")

    def do_PUT(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed()

    def do_PATCH(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed()

    def do_DELETE(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed()

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    def _handle_api_get(self, path: str, params: dict[str, list[str]]) -> None:
        service = self.app_server.service

        if path == "/health":
            self._send_json(200, service.health())
            return

        if path == "/meta":
            self._send_json(200, service.meta())
            return

        if path == "/glossary":
            level = _optional_param(params, "level")
            self._send_json(200, service.glossary_listing(level))
            return

        if path == "/lookup":
            query = _optional_param(params, "q")
            if query is None or not query.strip():
                raise HttpError(
                    400,
                    "invalid_request",
                    "The 'q' query parameter is required and must not be blank.",
                )
            level = _optional_param(params, "level")
            self._send_json(200, service.lookup(query, level))
            return

        if path.startswith("/terms/"):
            term_id = path[len("/terms/") :]
            if not term_id:
                raise HttpError(400, "invalid_request", "A term ID is required.")
            level = _optional_param(params, "level")
            self._send_json(200, service.term_detail(term_id, level))
            return

        self._error(404, "not_found", "Unknown API endpoint.")

    def _handle_api_post(self, path: str) -> None:
        service = self.app_server.service

        if path == "/feedback":
            payload = self._read_json()
            result = service.feedback(
                term=payload.get("term"),
                rating=payload.get("rating"),
                comment=payload.get("comment", ""),
                level=payload.get("level"),
            )
            self._send_json(201, result)
            return

        self._error(404, "not_found", "Unknown API endpoint.")

    def _read_json(self) -> dict:
        content_type = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if content_type != "application/json":
            raise HttpError(
                415,
                "unsupported_media_type",
                "Content-Type must be application/json.",
            )
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise HttpError(411, "length_required", "Content-Length is required.")
        try:
            length = int(raw_length)
        except ValueError:
            raise HttpError(400, "invalid_request", "Invalid Content-Length.") from None
        if length < 1:
            raise HttpError(400, "invalid_request", "Request body must not be empty.")
        if length > MAX_BODY_BYTES:
            if length <= MAX_DRAIN_BYTES:
                try:
                    self.rfile.read(length)
                except OSError:
                    pass
            raise HttpError(413, "payload_too_large", "Request body is too large.")
        body = self.rfile.read(length)
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            raise HttpError(400, "invalid_request", "Request body must be UTF-8.") from None
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            raise HttpError(400, "invalid_request", "Request body is not valid JSON.") from None
        if not isinstance(payload, dict):
            raise HttpError(400, "invalid_request", "Request body must be a JSON object.")
        return payload

    def _send_json(
        self,
        status: int,
        payload: dict,
        *,
        field: str | None = None,
    ) -> None:
        if status >= 400 and field:
            payload = dict(payload)
            error = dict(payload.get("error", {}))
            error["field"] = field
            payload["error"] = error
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _error(
        self,
        status: int,
        error_type: str,
        message: str,
        *,
        field: str | None = None,
    ) -> None:
        error: dict[str, str] = {"type": error_type, "message": message}
        if field:
            error["field"] = field
        self._send_json(status, {"error": error})

    def _validation_error(self, exc: VocabCompanionError) -> None:
        error_type = "validation_error"
        if isinstance(exc, NotFoundError):
            error_type = "not_found"
        self._error(400, error_type, exc.message, field=exc.field)

    def _method_not_allowed(self) -> None:
        self._error(
            405,
            "method_not_allowed",
            "This endpoint supports GET or POST only.",
        )

    # ------------------------------------------------------------------
    # Static hosting
    # ------------------------------------------------------------------

    def _serve_static(self, path: str) -> None:
        static_dir = self.app_server.static_dir
        index = static_dir / "index.html"
        if not index.exists():
            self._error(
                404,
                "frontend_not_built",
                (
                    "The Wordbank frontend build was not found. Run 'npm install' "
                    "and 'npm run build' inside frontend/, or use 'npm run dev'."
                ),
            )
            return

        relative = path.lstrip("/")
        candidate = (static_dir / relative).resolve() if relative else index.resolve()
        try:
            candidate.relative_to(static_dir.resolve())
        except ValueError:
            candidate = index.resolve()

        if candidate.is_file():
            self._send_file(candidate)
            return
        if Path(relative).suffix:
            self._error(404, "not_found", "Static file not found.")
            return
        self._send_file(index.resolve())

    def _send_file(self, path: Path) -> None:
        try:
            body = path.read_bytes()
        except OSError as exc:
            self._error(500, "static_error", str(exc))
            return
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {
            "application/javascript",
            "application/json",
            "image/svg+xml",
        }:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        if content_type.startswith("text/html"):
            self.send_header("Content-Security-Policy", STATIC_CSP)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _cors_headers(self) -> None:
        origin = self.headers.get("Origin")
        if origin and origin in self.app_server.cors_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")


def _optional_param(params: dict[str, list[str]], name: str) -> str | None:
    values = params.get(name)
    if not values:
        return None
    return values[0]


def create_web_server(
    service: VocabularyService,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: str | Path | None = None,
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS,
) -> WordbankHTTPServer:
    """Create a local Wordbank HTTP server without starting it."""

    return WordbankHTTPServer(
        (host, port),
        service,
        static_dir=static_dir,
        cors_origins=cors_origins,
    )


def run_web_server(
    service: VocabularyService,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: str | Path | None = None,
) -> int:
    """Serve the API and built React client until interrupted."""

    server = create_web_server(
        service,
        host=host,
        port=port,
        static_dir=static_dir,
    )
    actual_host, actual_port = server.server_address[:2]
    print(f"{APP_NAME} browser app: http://{actual_host}:{actual_port}")
    print(f"JSON API: http://{actual_host}:{actual_port}/api/health")
    print(f"Frontend build: {server.static_dir}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
    return 0
