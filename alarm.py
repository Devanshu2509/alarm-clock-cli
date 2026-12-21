"""Alarm data and local time parsing for the interactive shell."""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Callable


class AlarmStatus(Enum):
    PENDING = "pending"
    RINGING = "ringing"
    DISMISSED = "dismissed"


@dataclass(frozen=True)
class Alarm:
    id: int
    trigger_time: datetime
    status: AlarmStatus = AlarmStatus.PENDING
    last_alert_at: datetime | None = None

    def __post_init__(self):
        if not isinstance(self.status, AlarmStatus):
            raise TypeError("status must be an AlarmStatus")


def parse_time(value: str, now: Callable[[], datetime] = datetime.now) -> datetime:
    """Return the next H:MM or HH:MM occurrence, or a delay of 'in Nm'."""
    value = value.strip()
    current = now()

    absolute = re.fullmatch(r"([01]?[0-9]|2[0-3]):([0-5][0-9])", value)
    if absolute:
        hour, minute = map(int, absolute.groups())
        target = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target < current:
            target += timedelta(days=1)
        return target

    relative = re.fullmatch(r"in +([0-9]+)m", value)
    if relative:
        try:
            minutes = int(relative.group(1))
            if minutes > 0:
                return current + timedelta(minutes=minutes)
        except (ValueError, OverflowError) as error:
            raise ValueError("Delay is too large.") from error

    raise ValueError("Use 24-hour H:MM or HH:MM, or a positive delay like 'in 15m'.")
