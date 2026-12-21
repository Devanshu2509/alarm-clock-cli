"""Thread-safe, in-memory alarm management."""

from dataclasses import replace
from datetime import datetime, timedelta
from threading import Event, Lock, Thread
from typing import Callable

import sound
from alarm import Alarm, AlarmStatus, parse_time


ALERT_INTERVAL = timedelta(seconds=10)
SNOOZE_DURATION = timedelta(minutes=5)


class Scheduler:
    def __init__(self, now: Callable[[], datetime] = datetime.now):
        self._now = now
        self._lock = Lock()
        self._alarms: list[Alarm] = []
        self._next_id = 1

    def add(self, value: str) -> Alarm:
        trigger_time = parse_time(value, self._now)
        with self._lock:
            alarm = Alarm(self._next_id, trigger_time)
            self._alarms.append(alarm)
            self._next_id += 1
            return alarm

    def list_alarms(self) -> list[Alarm]:
        """Return a snapshot in creation order."""
        with self._lock:
            return self._alarms.copy()

    def cancel(self, alarm_id: int) -> Alarm:
        with self._lock:
            return self._alarms.pop(self._find_index(alarm_id))

    def check_due(self) -> list[Alarm]:
        """Return all alerts for this tick so callers can play sound after unlocking."""
        alerts = []
        with self._lock:
            now = self._now()
            for index, alarm in enumerate(self._alarms):
                if alarm.status is AlarmStatus.DISMISSED or alarm.trigger_time > now:
                    continue
                if alarm.last_alert_at is not None and now - alarm.last_alert_at < ALERT_INTERVAL:
                    continue
                ringing = replace(alarm, status=AlarmStatus.RINGING, last_alert_at=now)
                self._alarms[index] = ringing
                alerts.append(ringing)
        return alerts

    def snooze(self, alarm_id: int) -> Alarm:
        with self._lock:
            index = self._find_index(alarm_id, require_ringing=True)
            pending = Alarm(alarm_id, self._now() + SNOOZE_DURATION)
            self._alarms[index] = pending
            return pending

    def dismiss(self, alarm_id: int) -> Alarm:
        with self._lock:
            index = self._find_index(alarm_id, require_ringing=True)
            dismissed = replace(self._alarms[index], status=AlarmStatus.DISMISSED)
            self._alarms[index] = dismissed
            return dismissed

    def _find_index(self, alarm_id: int, *, require_ringing: bool = False) -> int:
        """Caller must hold the scheduler lock."""
        for index, alarm in enumerate(self._alarms):
            if alarm.id == alarm_id:
                if require_ringing and alarm.status is not AlarmStatus.RINGING:
                    raise ValueError(f"Alarm {alarm_id} is not ringing.")
                return index
        raise ValueError(f"No alarm found with ID {alarm_id}.")


class AlarmWorker(Thread):
    """Start once with start(), then call stop() from the controlling thread."""

    def __init__(self, scheduler: Scheduler):
        super().__init__(name="alarm-worker")
        self._scheduler = scheduler
        self._stop_event = Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            for alarm in self._scheduler.check_due():
                if self._stop_event.is_set():
                    return
                sound.play_alert()
            if self._stop_event.wait(1):
                return

    def stop(self) -> None:
        self._stop_event.set()
        self.join()
