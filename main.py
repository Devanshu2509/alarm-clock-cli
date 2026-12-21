"""Interactive command-line alarm clock."""

import cmd

from scheduler import AlarmWorker, Scheduler


class AlarmShell(cmd.Cmd):
    prompt = "alarm> "
    intro = "Alarm clock. Type help for commands or help add for time formats."

    def __init__(self, scheduler: Scheduler, stdout=None):
        super().__init__(stdout=stdout)
        self.scheduler = scheduler

    def onecmd(self, line):
        if line.strip() == "EOF":
            return True
        try:
            return super().onecmd(line)
        except ValueError as error:
            self.stdout.write(f"Error: {error}\n")
            return False

    def emptyline(self):
        # cmd.Cmd would otherwise repeat the previous command.
        return False

    def default(self, line):
        self.stdout.write("Unknown command. Type help for available commands.\n")

    @staticmethod
    def _alarm_id(arg):
        if not arg.isascii() or not arg.isdecimal() or not arg.strip("0"):
            raise ValueError("Enter one positive alarm ID, e.g. cancel 1.")
        return int(arg)

    def do_add(self, arg):
        """add 7:30 | add 14:30 | add in 15m -- Set an alarm in local time."""
        alarm = self.scheduler.add(arg)
        self.stdout.write(f"Alarm {alarm.id} set for {alarm.trigger_time:%Y-%m-%d %H:%M:%S}.\n")

    def do_list(self, arg):
        """list -- Show alarm IDs, local trigger times and statuses."""
        if arg:
            raise ValueError("Usage: list")
        alarms = self.scheduler.list_alarms()
        if not alarms:
            self.stdout.write("No alarms.\n")
            return
        self.stdout.write("  ID  Local time           Status\n")
        for alarm in alarms:
            self.stdout.write(
                f"{alarm.id:4}  {alarm.trigger_time:%Y-%m-%d %H:%M:%S}  {alarm.status.value}\n"
            )

    def do_cancel(self, arg):
        """cancel ID -- Remove an alarm."""
        alarm = self.scheduler.cancel(self._alarm_id(arg))
        self.stdout.write(f"Canceled alarm {alarm.id}.\n")

    def do_snooze(self, arg):
        """snooze ID -- Delay a ringing alarm by five minutes."""
        alarm = self.scheduler.snooze(self._alarm_id(arg))
        self.stdout.write(f"Alarm {alarm.id} snoozed until {alarm.trigger_time:%Y-%m-%d %H:%M:%S}.\n")

    def do_dismiss(self, arg):
        """dismiss ID -- Stop a ringing alarm."""
        alarm = self.scheduler.dismiss(self._alarm_id(arg))
        self.stdout.write(f"Dismissed alarm {alarm.id}.\n")

    def do_exit(self, arg):
        """exit -- Stop the clock and discard all alarms."""
        if arg:
            raise ValueError("Usage: exit")
        return True


def main():
    scheduler = Scheduler()
    shell = AlarmShell(scheduler)
    worker = AlarmWorker(scheduler)
    worker.start()
    try:
        shell.cmdloop()
    except KeyboardInterrupt:
        print()
    finally:
        worker.stop()
    print("Alarm clock stopped.")


if __name__ == "__main__":
    main()
