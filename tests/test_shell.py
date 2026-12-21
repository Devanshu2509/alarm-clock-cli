import unittest
from datetime import datetime
from io import StringIO
from unittest.mock import patch

from main import AlarmShell, main
from scheduler import Scheduler


class ShellTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = Scheduler(now=lambda: datetime(2026, 12, 21, 7))
        self.output = StringIO()
        self.shell = AlarmShell(self.scheduler, stdout=self.output)

    def command(self, line):
        self.output.seek(0)
        self.output.truncate()
        self.assertFalse(self.shell.onecmd(line))
        return self.output.getvalue()

    def test_add_list_cancel(self):
        self.assertIn("No alarms", self.command("list"))
        self.assertIn("Alarm 1", self.command("add 7:30"))
        self.assertIn("Alarm 2", self.command("add in 15m"))
        listing = self.command("list")
        self.assertIn("07:30:00  pending", listing)
        self.assertIn("07:15:00  pending", listing)
        self.assertIn("Canceled alarm 1", self.command("cancel 1"))
        self.assertNotIn("07:30", self.command("list"))

    def test_snooze_and_dismiss(self):
        self.command("add 7:00")
        self.command("add 07:00")
        self.scheduler.check_due()
        self.assertEqual(self.command("list").count("ringing"), 2)
        self.assertIn("07:05:00", self.command("snooze 1"))
        self.assertIn("Dismissed alarm 2", self.command("dismiss 2"))
        listing = self.command("list")
        self.assertIn("07:05:00  pending", listing)
        self.assertIn("07:00:00  dismissed", listing)

    def test_blank_line_does_not_repeat_add(self):
        self.command("add in 5m")
        self.command("  ")
        self.assertEqual(len(self.scheduler.list_alarms()), 1)

    def test_bad_input_keeps_shell_running(self):
        self.command("add 8:00")
        for line in ("add", "add 3:00 PM", "cancel", "cancel -1", "cancel 1 2",
                     "snooze abc", "dismiss 0", "list extra", "exit now"):
            with self.subTest(line=line):
                self.assertIn("Error:", self.command(line))
        self.assertIn("not ringing", self.command("snooze 1"))
        self.assertIn("No alarm found with ID 99", self.command("cancel 99"))
        self.assertIn("Unknown command", self.command("oops"))
        self.assertIn("08:00:00  pending", self.command("list"))

    def test_help_and_command_help(self):
        help_text = self.command("help")
        for name in ("add", "list", "cancel", "snooze", "dismiss", "help", "exit"):
            self.assertIn(name, help_text)
        self.assertIn("in 15m", self.command("help add"))

    def test_exit_eof_and_ctrl_c_stop_worker(self):
        for ending in ("exit", EOFError(), KeyboardInterrupt()):
            with self.subTest(ending=ending), patch("main.AlarmWorker") as worker, \
                    patch("builtins.input", side_effect=[ending]), patch("sys.stdout", new_callable=StringIO) as out:
                main()
                worker.return_value.start.assert_called_once_with()
                worker.return_value.stop.assert_called_once_with()
                self.assertIn("Alarm clock stopped.", out.getvalue())
