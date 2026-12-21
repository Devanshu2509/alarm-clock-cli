# Alarm Clock CLI

Set multiple alarms in your terminal using Python 3.10 or newer. No extra packages are needed.

## Run

From the project folder, run `python main.py`. Use `python3` if that's how you start Python.

At the `alarm>` prompt, enter a command. Times use the local 24-hour clock. If a time has passed, the alarm is set for tomorrow.

| Command | What it does |
| --- | --- |
| `add 7:30` or `add 14:30` | Set an alarm for a specific time |
| `add in 15m` | Set an alarm for 15 minutes from now |
| `list` | Show alarm IDs, times and statuses |
| `cancel 1` | Remove alarm 1 |
| `snooze 2` | Delay ringing alarm 2 by five minutes |
| `dismiss 2` | Stop ringing alarm 2 |
| `help` or `help add` | Show commands or help for one command |
| `exit` or Ctrl+C | Stop the clock and clear all alarms |

Alerts repeat every 10 seconds. Use `list` to find the ID of a ringing alarm.

## Run tests

From the project folder, run `python -m unittest discover`.

## Known limitations

- Keep the program running and the computer awake. Alarms are lost on exit.
- Alarms are one-time only. AM/PM and recurring schedules aren't supported.
- The clock uses Windows sound when available. Some terminals mute the fallback bell.

## How I used AI

I chose the features and reviewed the design. I used Codex to implement the clock in stages and run tests after each step. I asked for a fake clock so we could test snoozing and repeat alerts without waiting.
