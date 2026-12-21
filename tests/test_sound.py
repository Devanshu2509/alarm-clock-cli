import unittest
from io import StringIO
from unittest.mock import patch

import sound


class SoundTests(unittest.TestCase):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("sound.winsound")
    def test_prefers_windows_sound(self, windows, output):
        sound.play_alert()
        windows.MessageBeep.assert_called_once_with()
        self.assertEqual(output.getvalue(), "")

    @patch("sys.stdout", new_callable=StringIO)
    @patch("sound.winsound", None)
    def test_terminal_bell_without_winsound(self, output):
        sound.play_alert()
        self.assertEqual(output.getvalue(), "\a")

    @patch("sys.stdout", new_callable=StringIO)
    @patch("sound.winsound")
    def test_terminal_bell_if_windows_sound_fails(self, windows, output):
        windows.MessageBeep.side_effect = RuntimeError("Sound unavailable")
        sound.play_alert()
        self.assertEqual(output.getvalue(), "\a")
