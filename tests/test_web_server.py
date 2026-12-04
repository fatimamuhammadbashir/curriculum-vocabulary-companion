"""Tests for the Wordbank JSON API, feedback route, and static hosting."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from src.cli import build_parser
from src.glossary import load_glossary
from src.service import VocabularyService
from src.web_server import create_web_server
from tests.helpers import SAMPLE_GLOSSARY_PATH, make_config


def request(url: str, headers: dict | None = None, data: bytes | None = None):
    try:
        with urlopen(
            Request(url, headers=headers or {}, data=data), timeout=10
        ) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def request_json(url: str, headers: dict | None = None, data: bytes | None = None):
    status, response_headers, body = request(url, headers=headers, data=data)
    return status, response_headers, json.loads(body.decode("utf-8"))


def post_json(url: str, payload: dict | str, headers: dict | None = None):
    body = (
        payload.encode("utf-8")
        if isinstance(payload, str)
        else json.dumps(payload).encode("utf-8")
    )
    merged = {"Content-Type": "application/json"}
    merged.update(headers or {})
    return request_json(url, headers=merged, data=body)


class WebServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.feedback_dir = root / "feedback"
        self.static_dir = root / "dist"
        self.static_dir.mkdir()
        (self.static_dir / "index.html").write_text(
            '<!doctype html><html><body><div id="root">Wordbank app</div></body></html>',
            encoding="utf-8",
        )
        assets = self.static_dir / "assets"
        assets.mkdir()
        (assets / "app.js").write_text(
            "console.log('wordbank')", encoding="utf-8"
        )

        self.config = make_config()
        self.glossary = load_glossary(SAMPLE_GLOSSARY_PATH, self.config)
        self.service = VocabularyService(
            self.glossary,
            self.config,
            feedback_dir=self.feedback_dir,
        )
        self.server = create_web_server(
            self.service,
            host="127.0.0.1",
            port=0,
            static_dir=self.static_dir,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def get(self, path: str, params: dict | None = None, headers: dict | None = None):
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        return request_json(url, headers=headers)

    def test_health_reports_real_glossary_and_feedback_counts(self) -> None:
        status, headers, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["app"], "Wordbank")
        self.assertEqual(payload["service"], "curriculum-vocabulary-companion")
        self.assertEqual(payload["term_count"], 12)
        self.assertEqual(payload["feedback_records"], 0)
        self.assertTrue(payload["glossary_ready"])
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_meta_describes_config_course_and_privacy(self) -> None:
        status, _, payload = self.get("/api/meta")
        self.assertEqual(status, 200)
        self.assertEqual(payload["app"], "Wordbank")
        self.assertEqual(payload["course"]["title"], "Foundations of Computing")
        self.assertEqual(payload["course"]["review_status"], "reviewed")
        self.assertEqual(payload["levels"], ["beginner", "intermediate", "advanced"])
        self.assertEqual(payload["default_level"], "beginner")
        self.assertEqual(payload["counts"]["terms"], 12)
        self.assertEqual(payload["counts"]["examples"], 12)
        self.assertEqual(payload["counts"]["levels"], 3)
        self.assertEqual(payload["readability"]["beginner"]["max_words"], 28)
        self.assertEqual(payload["feedback"]["max_comment_characters"], 500)
        self.assertEqual(payload["feedback"]["ratings"], ["helpful", "not_helpful"])
        self.assertTrue(payload["privacy"]["local_only"])
        self.assertFalse(payload["privacy"]["external_network_calls"])
        self.assertFalse(payload["privacy"]["definition_text_stored_in_feedback"])
        self.assertNotIn("terms", payload)

    def test_glossary_contains_all_reviewed_terms_and_definitions(self) -> None:
        status, _, payload = self.get("/api/glossary")
        self.assertEqual(status, 200)
        self.assertEqual(payload["term_count"], 12)
        self.assertEqual(payload["level"], "beginner")
        terms = {term["term_id"]: term for term in payload["terms"]}
        self.assertEqual(len(terms), 12)
        algorithm = terms["T001"]
        self.assertEqual(algorithm["term"], "algorithm")
        self.assertEqual(
            algorithm["definition"]["text"],
            "An algorithm is a finite set of clear steps. "
            "It solves a problem or completes a task.",
        )
        self.assertEqual(algorithm["definition"]["level"], "beginner")
        self.assertEqual(set(algorithm["definitions"]), {"beginner", "intermediate", "advanced"})
        self.assertEqual(algorithm["example_count"], 1)
        self.assertIn("Trace the steps", algorithm["learning_hint"])
        self.assertEqual(payload["review"]["status"], "reviewed")

    def test_glossary_level_selects_reviewed_definition(self) -> None:
        status, _, payload = self.get("/api/glossary", {"level": "intermediate"})
        self.assertEqual(status, 200)
        algorithm = next(
            term for term in payload["terms"] if term["term_id"] == "T001"
        )
        self.assertEqual(algorithm["definition"]["level"], "intermediate")
        self.assertIn("unambiguous steps", algorithm["definition"]["text"])

    def test_glossary_rejects_invalid_level(self) -> None:
        status, _, payload = self.get("/api/glossary", {"level": "expert"})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")
        self.assertEqual(payload["error"]["field"], "level")
        self.assertIn("beginner, intermediate, advanced", payload["error"]["message"])

    def test_term_detail_includes_examples_related_terms_and_provenance(self) -> None:
        status, _, payload = self.get("/api/terms/T001", {"level": "advanced"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["term"], "algorithm")
        self.assertEqual(payload["term_id"], "T001")
        self.assertEqual(payload["definition"]["level"], "advanced")
        self.assertTrue(payload["worked_examples"])
        example = payload["worked_examples"][0]
        self.assertEqual(example["title"], "Sorting three numbers")
        self.assertGreaterEqual(len(example["steps"]), 3)
        self.assertEqual(
            [term["term"] for term in payload["related"]],
            ["program", "function", "recursion"],
        )
        self.assertEqual(payload["related"][0]["term_id"], "T002")
        self.assertTrue(payload["common_misconceptions"])
        self.assertEqual(payload["source"], "Course review panel, 2026-11-20")
        self.assertEqual(payload["review"]["reviewed_by"], "Curriculum review panel (two instructors)")
        self.assertEqual(payload["course"]["version"], "1.0.0")

    def test_term_detail_accepts_a_canonical_term_name(self) -> None:
        status, _, payload = self.get("/api/terms/API")
        self.assertEqual(status, 200)
        self.assertEqual(payload["term_id"], "T009")

    def test_term_detail_unknown_returns_json_404(self) -> None:
        status, _, payload = self.get("/api/terms/T999")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["type"], "not_found")
        self.assertEqual(payload["error"]["field"], "term_id")
        self.assertIn("No definition was generated", payload["error"]["message"])

    def test_lookup_found_and_alias(self) -> None:
        status, _, payload = self.get(
            "/api/lookup", {"q": "algorithm", "level": "beginner"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "found")
        self.assertEqual(payload["term_id"], "T001")
        self.assertEqual(payload["definition"]["level"], "beginner")
        self.assertTrue(payload["definition"]["text"].startswith("An algorithm"))
        self.assertEqual(payload["related"][0]["term"], "program")
        self.assertTrue(payload["study_prompt"])

        status, _, payload = self.get(
            "/api/lookup",
            {"q": "application programming interface", "level": "intermediate"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "found")
        self.assertEqual(payload["term"], "API")
        self.assertEqual(payload["term_id"], "T009")
        self.assertEqual(payload["definition"]["level"], "intermediate")

    def test_lookup_unknown_returns_not_found_with_reviewed_suggestions(self) -> None:
        status, _, payload = self.get(
            "/api/lookup", {"q": "algoritm", "level": "beginner"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "not_found")
        self.assertIsNone(payload["definition"])
        self.assertIn("No definition was generated", payload["message"])
        self.assertIn("algorithm", payload["suggestions"])
        suggestion = next(
            item for item in payload["suggestion_terms"] if item["label"] == "algorithm"
        )
        self.assertEqual(suggestion["term_id"], "T001")
        self.assertEqual(suggestion["term"], "algorithm")

    def test_lookup_validates_query_and_level(self) -> None:
        status, _, payload = self.get("/api/lookup")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "invalid_request")
        self.assertIn("'q'", payload["error"]["message"])

        status, _, payload = self.get("/api/lookup", {"q": "   "})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "invalid_request")

        status, _, payload = self.get(
            "/api/lookup", {"q": "algorithm", "level": "expert"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")
        self.assertEqual(payload["error"]["field"], "level")

    def test_feedback_success_is_local_and_omits_definition_text(self) -> None:
        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {
                "term": "algorithm",
                "rating": "helpful",
                "comment": "The worked example made the steps clear.",
                "level": "beginner",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["status"], "stored")
        record = payload["feedback"]
        self.assertTrue(record["feedback_id"].startswith("fb_"))
        self.assertEqual(record["term"], "algorithm")
        self.assertEqual(record["term_status"], "found")
        self.assertEqual(record["term_id"], "T001")
        self.assertEqual(record["rating"], "helpful")
        self.assertEqual(record["requested_level"], "beginner")
        self.assertEqual(record["definition_level"], "beginner")
        self.assertTrue(record["privacy"]["local_only"])
        self.assertFalse(record["privacy"]["definition_text_stored"])
        self.assertEqual(payload["feedback_records"], 1)

        path = self.feedback_dir / "feedback.jsonl"
        self.assertTrue(path.is_file())
        stored = path.read_text(encoding="utf-8")
        self.assertNotIn("An algorithm is", stored)
        self.assertNotIn('"definition":', stored)
        self.assertIn('"definition_text_stored":false', stored)

        status, _, health = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["feedback_records"], 1)

    def test_feedback_accepts_an_unknown_term(self) -> None:
        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {
                "term": "quantum compiler",
                "rating": "not_helpful",
                "comment": "I could not find this term.",
            },
        )
        self.assertEqual(status, 201)
        record = payload["feedback"]
        self.assertEqual(record["term_status"], "not_found")
        self.assertIsNone(record["term_id"])
        self.assertIsNone(record["definition_level"])

    def test_feedback_validates_rating_term_and_comment(self) -> None:
        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {"term": "algorithm", "rating": "maybe"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")
        self.assertEqual(payload["error"]["field"], "rating")
        self.assertIn("helpful", payload["error"]["message"])

        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {"rating": "helpful"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "term")

        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {
                "term": "algorithm",
                "rating": "helpful",
                "comment": "x" * 501,
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "comment")

        status, _, payload = post_json(
            self.base_url + "/api/feedback",
            {"term": "algorithm", "rating": "helpful", "level": "expert"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["field"], "level")

    def test_feedback_rejects_malformed_or_unsupported_bodies(self) -> None:
        status, _, payload = post_json(self.base_url + "/api/feedback", "{oops")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "invalid_request")

        status, _, payload = request_json(
            self.base_url + "/api/feedback",
            headers={"Content-Type": "text/plain"},
            data=b"hello",
        )
        self.assertEqual(status, 415)
        self.assertEqual(payload["error"]["type"], "unsupported_media_type")

        status, _, payload = post_json(
            self.base_url + "/api/feedback", {"term": "x" * (66 * 1024)}
        )
        self.assertEqual(status, 413)
        self.assertEqual(payload["error"]["type"], "payload_too_large")

    def test_unknown_api_route_and_method(self) -> None:
        status, _, payload = self.get("/api/unknown")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["type"], "not_found")

        status, _, payload = request_json(
            self.base_url + "/api/feedback",
            headers={"Content-Type": "application/json"},
            data=b"{}",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")

        status, _, payload = request_json(
            self.base_url + "/api/meta",
            headers={"Content-Type": "application/json"},
            data=b"{}",
        )
        self.assertEqual(status, 404)

    def test_static_hosting_spa_fallback_and_csp(self) -> None:
        status, headers, body = request(self.base_url + "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Wordbank app", body)
        self.assertIn("default-src 'self'", headers.get("Content-Security-Policy", ""))
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")

        status, headers, body = request(self.base_url + "/glossary")
        self.assertEqual(status, 200)
        self.assertIn(b"Wordbank app", body)
        self.assertIn("text/html", headers.get("Content-Type", ""))

        status, headers, body = request(self.base_url + "/assets/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers.get("Content-Type", ""))
        self.assertIn(b"wordbank", body)

        status, _, payload = request_json(self.base_url + "/assets/missing.js")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["type"], "not_found")

    def test_cors_allows_only_the_vite_dev_origin(self) -> None:
        status, headers, _ = self.get(
            "/api/health", headers={"Origin": "http://localhost:5178"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            headers.get("Access-Control-Allow-Origin"), "http://localhost:5178"
        )
        self.assertEqual(headers.get("Vary"), "Origin")

        status, headers, _ = self.get(
            "/api/health", headers={"Origin": "http://127.0.0.1:5178"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            headers.get("Access-Control-Allow-Origin"), "http://127.0.0.1:5178"
        )

        status, headers, _ = self.get(
            "/api/health", headers={"Origin": "https://example.com"}
        )
        self.assertEqual(status, 200)
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_options_preflight(self) -> None:
        preflight = Request(
            self.base_url + "/api/feedback",
            method="OPTIONS",
            headers={"Origin": "http://localhost:5178"},
        )
        with urlopen(preflight, timeout=10) as response:
            self.assertEqual(response.status, 204)
            self.assertEqual(
                response.headers.get("Access-Control-Allow-Origin"),
                "http://localhost:5178",
            )
            self.assertIn("POST", response.headers.get("Access-Control-Allow-Methods", ""))

    def test_cli_serve_ui_defaults_and_options(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["serve-ui"])
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 8000)
        self.assertIsNone(args.static_dir)

        args = parser.parse_args(
            [
                "serve-ui",
                "--host",
                "0.0.0.0",
                "--port",
                "8123",
                "--static-dir",
                "build",
            ]
        )
        self.assertEqual(args.host, "0.0.0.0")
        self.assertEqual(args.port, 8123)
        self.assertEqual(args.static_dir, "build")


if __name__ == "__main__":
    unittest.main()
