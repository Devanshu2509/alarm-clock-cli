import unittest
from datetime import datetime
from threading import Event
from unittest.mock import patch

from scheduler import AlarmWorker, Scheduler


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = Scheduler(now=lambda: datetime(2026, 12, 21, 7, 0))
        self.worker = AlarmWorker(self.scheduler)

    @patch("scheduler.sound.play_alert")
    def test_plays_each_due_alarm_outside_lock_and_stops(self, play):
        self.scheduler.add("7:00")
        self.scheduler.add("7:00")
        self.scheduler.add("7:01")
        lock_states = []
        play.side_effect = lambda: lock_states.append(self.scheduler._lock.locked())
        waiting = Event()
        real_wait = self.worker._stop_event.wait

        def observe_wait(timeout):
            waiting.set()
            return real_wait(timeout)

        with patch.object(self.worker._stop_event, "wait", side_effect=observe_wait) as wait:
            self.worker.start()
            try:
                self.assertTrue(waiting.wait(timeout=2))
            finally:
                self.worker.stop()
            wait.assert_called_once_with(1)
        self.assertFalse(self.worker.is_alive())
        self.assertEqual(play.call_count, 2)
        self.assertEqual(lock_states, [False, False])

    @patch("scheduler.sound.play_alert")
    def test_polls_again_without_playing_future_alarm(self, play):
        self.scheduler.add("7:01")
        with patch.object(self.worker._stop_event, "wait", side_effect=[False, True]) as wait:
            self.worker.run()
        self.assertEqual(wait.call_count, 2)
        play.assert_not_called()
