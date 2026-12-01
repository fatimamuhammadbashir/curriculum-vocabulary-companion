"""Tests for UTC timestamp helpers."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from src.time_utils import utc_timestamp


class TimeTests(unittest.TestCase):
    def test_naive_datetime_is_treated_as_utc(self) -> None:
        self.assertEqual(
            utc_timestamp(datetime(2026, 12, 1, 12, 0, 0)),
            "2026-12-01T12:00:00Z",
        )

    def test_aware_datetime_is_converted_to_utc(self) -> None:
        moment = datetime(
            2026,
            12,
            1,
            14,
            0,
            0,
            tzinfo=timezone(timedelta(hours=2)),
        )
        self.assertEqual(utc_timestamp(moment), "2026-12-01T12:00:00Z")

    def test_seconds_precision_is_stable(self) -> None:
        moment = datetime(
            2026,
            12,
            1,
            12,
            0,
            0,
            999999,
            tzinfo=timezone.utc,
        )
        self.assertEqual(utc_timestamp(moment), "2026-12-01T12:00:00Z")


if __name__ == "__main__":
    unittest.main()
