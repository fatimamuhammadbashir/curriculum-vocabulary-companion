"""Tests for the deterministic showcase demo."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import demo
from tests.helpers import PROJECT_ROOT


class DemoTests(unittest.TestCase):
    def test_transcript_is_deterministic(self) -> None:
        self.assertEqual(demo.build_demo_transcript(), demo.build_demo_transcript())

    def test_transcript_covers_core_flows(self) -> None:
        text = demo.build_demo_transcript()
        self.assertIn("## 1. Course glossary", text)
        self.assertIn("## 2. Glossary validation", text)
        self.assertIn("Validation: ready", text)
        self.assertIn("## 3. Definition retrieval", text)
        self.assertIn("## 4. Worked examples", text)
        self.assertIn("## 5. Unknown-term handling", text)
        self.assertIn("## 6. Local feedback capture", text)
        self.assertIn("Term: algorithm", text)
        self.assertIn("Status: found", text)
        self.assertIn("Fixing an off-by-one error", text)
        self.assertIn("Feedback stored:", text)

    def test_unknown_term_is_explicit_and_not_invented(self) -> None:
        text = demo.build_demo_transcript()
        self.assertIn("Term: algoritm", text)
        self.assertIn("Status: not_found", text)
        self.assertIn("Definition: not available (no definition was generated).", text)
        self.assertIn("Did you mean: algorithm?", text)
        self.assertNotIn("Definition (beginner, exact): An algoritm", text)

    def test_unknown_feedback_is_captured_without_definition(self) -> None:
        text = demo.build_demo_transcript()
        self.assertIn("Term: quantum compiler", text)
        self.assertIn("Term status: not_found", text)
        self.assertIn("no definition text was recorded", text)
        self.assertNotIn("quantum compiler is a", text)

    def test_write_transcript(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "nested" / "demo.md"
            written = demo.write_demo_transcript(path)
            self.assertEqual(written, path)
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_text(encoding="utf-8"), demo.build_demo_transcript())

    def test_demo_cleans_temporary_feedback_directory(self) -> None:
        before = set((PROJECT_ROOT / "var").glob("demo-feedback-*"))
        demo.build_demo_transcript()
        after = set((PROJECT_ROOT / "var").glob("demo-feedback-*"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
