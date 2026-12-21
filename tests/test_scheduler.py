import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from alarm import AlarmStatus
from scheduler import Scheduler


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 7, 0)
        self.scheduler = Scheduler(now=lambda: self.now)

    def test_each_add_reads_the_injected_clock(self):
        first = self.scheduler.add("in 15m")
        self.now = datetime(2026, 12, 21, 8, 0)
        second = self.scheduler.add("7:30")
        self.assertEqual(first.trigger_time, datetime(2026, 12, 21, 7, 15))
        self.assertEqual(second.trigger_time, datetime(2026, 12, 22, 7, 30))

    def test_same_time_gets_unique_ids_in_creation_order(self):
        first = self.scheduler.add("7:15")
        second = self.scheduler.add("in 15m")
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(self.scheduler.list_alarms(), [first, second])

    def test_list_alarms_returns_independent_snapshot(self):
        alarm = self.scheduler.add("14:30")
        self.scheduler.list_alarms().clear()
        self.assertEqual(self.scheduler.list_alarms(), [alarm])

    def test_cancel_removes_only_selected_alarm_and_never_reuses_id(self):
        first = self.scheduler.add("7:30")
        second = self.scheduler.add("7:30")
        self.assertEqual(self.scheduler.cancel(second.id), second)
        self.assertEqual(self.scheduler.list_alarms(), [first])
        self.assertGreater(self.scheduler.add("8:00").id, second.id)

    def test_unknown_id_reports_id_and_preserves_list(self):
        alarm = self.scheduler.add("7:30")
        with self.assertRaisesRegex(ValueError, r"^No alarm found with ID 99\.$"):
            self.scheduler.cancel(99)
        self.assertEqual(self.scheduler.list_alarms(), [alarm])

    def test_bad_add_preserves_list_and_next_id(self):
        first = self.scheduler.add("7:30")
        with self.assertRaises(ValueError):
            self.scheduler.add("25:00")
        self.assertEqual(self.scheduler.list_alarms(), [first])
        self.assertEqual(self.scheduler.add("8:00").id, first.id + 1)

    def test_concurrent_adds_keep_all_alarms_with_unique_ids(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            alarms = list(pool.map(self.scheduler.add, ["7:30"] * 100))
        self.assertEqual(len({alarm.id for alarm in alarms}), 100)
        self.assertCountEqual(self.scheduler.list_alarms(), alarms)

    def test_simultaneous_alarms_ring_together(self):
        first = self.scheduler.add("7:01")
        second = self.scheduler.add("in 1m")
        self.scheduler.add("7:02")
        self.assertEqual(self.scheduler.check_due(), [])
        self.now += timedelta(minutes=1)
        alerts = self.scheduler.check_due()
        self.assertEqual([a.id for a in alerts], [first.id, second.id])
        for alarm in alerts:
            self.assertIs(alarm.status, AlarmStatus.RINGING)
            self.assertEqual(alarm.last_alert_at, self.now)
        self.assertEqual(self.scheduler.check_due(), [])

    def test_repeat_interval_is_per_alarm_even_after_late_check(self):
        first = self.scheduler.add("7:00")
        second = self.scheduler.add("7:01")
        self.now += timedelta(seconds=55)
        self.assertEqual([a.id for a in self.scheduler.check_due()], [first.id])
        self.now += timedelta(seconds=5)
        self.assertEqual([a.id for a in self.scheduler.check_due()], [second.id])
        self.now += timedelta(seconds=4)
        self.assertEqual(self.scheduler.check_due(), [])
        self.now += timedelta(seconds=1)
        self.assertEqual([a.id for a in self.scheduler.check_due()], [first.id])
        self.now += timedelta(seconds=5)
        self.assertEqual([a.id for a in self.scheduler.check_due()], [second.id])

    def test_snooze_retriggers_five_minutes_from_action(self):
        alarm = self.scheduler.add("7:00")
        self.scheduler.check_due()
        self.now += timedelta(seconds=7)
        pending = self.scheduler.snooze(alarm.id)
        self.assertIs(pending.status, AlarmStatus.PENDING)
        self.assertIsNone(pending.last_alert_at)
        self.assertEqual(pending.trigger_time, self.now + timedelta(minutes=5))
        self.now += timedelta(seconds=299)
        self.assertEqual(self.scheduler.check_due(), [])
        self.now += timedelta(seconds=1)
        ringing, = self.scheduler.check_due()
        self.assertEqual(ringing.id, alarm.id)
        self.assertIs(ringing.status, AlarmStatus.RINGING)

    def test_dismiss_stops_only_selected_alarm(self):
        first = self.scheduler.add("7:00")
        second = self.scheduler.add("7:00")
        self.scheduler.check_due()
        dismissed = self.scheduler.dismiss(first.id)
        self.assertIs(dismissed.status, AlarmStatus.DISMISSED)
        self.now += timedelta(minutes=1)
        self.assertEqual([a.id for a in self.scheduler.check_due()], [second.id])
        self.assertIn(dismissed, self.scheduler.list_alarms())

    def test_snooze_and_dismiss_reject_non_ringing_and_unknown_ids(self):
        alarm = self.scheduler.add("7:00")
        self.scheduler.check_due()
        self.scheduler.dismiss(alarm.id)
        pending = self.scheduler.add("7:30")
        before = self.scheduler.list_alarms()
        for action in (self.scheduler.snooze, self.scheduler.dismiss):
            for alarm_id in (alarm.id, pending.id, 99):
                with self.subTest(action=action.__name__, alarm_id=alarm_id):
                    message = "No alarm found with ID 99" if alarm_id == 99 else "not ringing"
                    with self.assertRaisesRegex(ValueError, message):
                        action(alarm_id)
                    self.assertEqual(self.scheduler.list_alarms(), before)
