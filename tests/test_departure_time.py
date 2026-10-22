"""
Run from the project folder with:
    python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from departure_time import (
    describe_offset,
    departure_offset,
    match_departure,
    parse_ride_departure,
)

# A fixed "now": Thursday 22 Oct 2026, 07:50
NOW = datetime(2026, 10, 22, 7, 50)
TODAY = "2026-10-22"


class ParseTests(unittest.TestCase):
    def test_text_values_sqlite_style(self):
        self.assertEqual(parse_ride_departure("2026-10-22", "08:00:00"),
                         datetime(2026, 10, 22, 8, 0))
        self.assertEqual(parse_ride_departure("2026-10-22", "08:05"),
                         datetime(2026, 10, 22, 8, 5))

    def test_object_values_postgres_style(self):
        self.assertEqual(parse_ride_departure(date(2026, 10, 22), time(8, 0)),
                         datetime(2026, 10, 22, 8, 0))
        self.assertEqual(
            parse_ride_departure(datetime(2026, 10, 22, 0, 0), time(8, 0)),
            datetime(2026, 10, 22, 8, 0))

    def test_timezone_aware_time_is_accepted(self):
        from datetime import timezone
        self.assertEqual(
            parse_ride_departure(date(2026, 10, 22),
                                 time(8, 0, tzinfo=timezone.utc)),
            datetime(2026, 10, 22, 8, 0))

    def test_garbage_gives_none(self):
        for bad in [(None, None), ("x", "y"), ("2026-10-22", ""),
                    ("2026-10-22", None), ("", "08:00")]:
            self.assertIsNone(parse_ride_departure(*bad), bad)


class MatchTests(unittest.TestCase):
    def test_exact_time_matches_with_zero_offset(self):
        self.assertEqual(
            match_departure(TODAY, "08:00:00", time(8, 0), NOW, 30), 0)

    def test_later_and_earlier_offsets_have_a_sign(self):
        self.assertEqual(
            match_departure(TODAY, "08:20:00", time(8, 0), NOW, 30), 20)
        self.assertEqual(
            match_departure(TODAY, "07:55:00", time(8, 0), NOW, 30), -5)

    def test_window_edge_is_inclusive_and_beyond_is_not(self):
        self.assertEqual(
            match_departure(TODAY, "08:30:00", time(8, 0), NOW, 30), 30)
        self.assertIsNone(
            match_departure(TODAY, "08:31:00", time(8, 0), NOW, 30))

    def test_bigger_window_accepts_more(self):
        self.assertIsNone(
            match_departure(TODAY, "09:00:00", time(8, 0), NOW, 30))
        self.assertEqual(
            match_departure(TODAY, "09:00:00", time(8, 0), NOW, 60), 60)

    def test_rides_that_already_left_never_match(self):
        # ride at 07:40 is within 30 min of 08:00 but left 10 min ago
        self.assertIsNone(
            match_departure(TODAY, "07:40:00", time(8, 0), NOW, 30))
        self.assertIsNone(departure_offset(TODAY, "07:40:00",
                                           time(8, 0), NOW))

    def test_ride_leaving_right_now_still_matches(self):
        self.assertEqual(
            match_departure(TODAY, "07:50:00", time(8, 0), NOW, 30), -10)

    def test_other_day_does_not_match_todays_time(self):
        # same clock time, but tomorrow
        self.assertIsNone(
            match_departure("2026-10-23", "08:00:00", time(8, 0), NOW, 30))

    def test_window_across_midnight(self):
        late = datetime(2026, 10, 22, 23, 30)
        self.assertEqual(
            match_departure("2026-10-23", "00:10:00", time(23, 50), late, 30),
            20)

    def test_unreadable_ride_is_skipped_not_crashed(self):
        self.assertIsNone(match_departure(None, None, time(8, 0), NOW, 30))

    def test_postgres_style_values(self):
        self.assertEqual(
            match_departure(date(2026, 10, 22), time(8, 10),
                            time(8, 0), NOW, 30), 10)


class DescribeTests(unittest.TestCase):
    def test_text(self):
        self.assertEqual(describe_offset(0), "Leaves at your preferred time")
        self.assertEqual(describe_offset(15),
                         "15 min later than your preferred time")
        self.assertEqual(describe_offset(-5),
                         "5 min earlier than your preferred time")
        self.assertEqual(describe_offset(60),
                         "1 h later than your preferred time")
        self.assertEqual(describe_offset(-90),
                         "1 h 30 min earlier than your preferred time")


if __name__ == "__main__":
    unittest.main()