import unittest
from datetime import datetime

from alarm import Alarm, AlarmStatus, parse_time


def fixed_now():
    return datetime(2026, 12, 31, 7, 15, 30, 123456)


class AlarmTests(unittest.TestCase):
    def test_new_alarm_is_pending(self):
        alarm = Alarm(1, fixed_now())
        self.assertEqual(alarm.id, 1)
        self.assertEqual(alarm.trigger_time, fixed_now())
        self.assertIs(alarm.status, AlarmStatus.PENDING)

    def test_misspelled_status_is_rejected(self):
        with self.assertRaises(TypeError):
            Alarm(1, fixed_now(), status="ringin")


class ParseTimeTests(unittest.TestCase):
    def test_24_hour_formats(self):
        for value, hour, minute in [
            ("7:30", 7, 30), ("07:30", 7, 30), ("14:30", 14, 30), ("23:59", 23, 59)
        ]:
            with self.subTest(value=value):
                self.assertEqual(parse_time(value, fixed_now), datetime(2026, 12, 31, hour, minute))

    def test_past_time_rolls_into_next_year(self):
        self.assertEqual(parse_time("00:00", fixed_now), datetime(2027, 1, 1))

    def test_current_minute_has_already_started(self):
        self.assertEqual(parse_time("7:15", fixed_now), datetime(2027, 1, 1, 7, 15))

    def test_exact_match_is_due_now(self):
        current = datetime(2026, 12, 31, 7, 15)
        self.assertEqual(parse_time("7:15", lambda: current), current)

    def test_relative_delay_preserves_seconds_and_microseconds(self):
        self.assertEqual(parse_time("in 15m", fixed_now), datetime(2026, 12, 31, 7, 30, 30, 123456))

    def test_relative_delay_crosses_midnight(self):
        late = datetime(2026, 12, 31, 23, 50)
        self.assertEqual(parse_time("in 15m", lambda: late), datetime(2027, 1, 1, 0, 5))

    def test_invalid_times(self):
        for value in ("", "24:00", "7:60", "7:3", "12:30:00", "7:30 AM", "2:30pm",
                      "in 0m", "in -1m", "in 1.5m", "in 2h", "15m", "in 999999999999m"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_time(value, fixed_now)
