"""Exercise Windows browser startup races without launching a user's browser."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[1] / "plugins/windows/presentation-pipeline-windows/tools/browser.py"
spec = importlib.util.spec_from_file_location("windows_deck_browser", path)
browser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(browser)


class BrowserStartup(unittest.TestCase):
    def setUp(self):
        def replace(target, name, **options):
            mock = patch.object(target, name, **options)
            self.addCleanup(mock.stop)
            return mock.start()

        replace(browser, "find", return_value="msedge.exe")
        replace(browser.tempfile, "mkdtemp", return_value="profile")
        self.process = replace(browser.subprocess, "Popen").return_value
        self.process.poll.return_value = 0
        self.read = replace(browser, "read_text")
        self.socket = replace(browser, "Socket")
        self.close = replace(browser.Browser, "close")
        replace(browser.Browser, "call", return_value={"processInfo": []})
        replace(browser.time, "sleep")

    def test_waits_until_chromium_releases_the_complete_file(self):
        self.read.side_effect = [FileNotFoundError(), PermissionError(), "", "4132\n",
                                 "4132\r\n/devtools/browser/demo"]
        browser.Browser()
        self.socket.assert_called_once_with("ws://127.0.0.1:4132/devtools/browser/demo")
        self.assertEqual(self.read.call_count, 5)
        self.close.assert_not_called()

    def test_failed_browser_exits_without_waiting(self):
        self.process.poll.return_value = 1
        self.read.side_effect = PermissionError()
        with self.assertRaises(SystemExit):
            browser.Browser()
        self.close.assert_called_once()

    def test_timeout_still_cleans_up(self):
        self.read.side_effect = PermissionError()
        with patch.object(browser.time, "monotonic", side_effect=[0, 31]):
            with self.assertRaises(SystemExit):
                browser.Browser()
        self.close.assert_called_once()

    def test_socket_error_cleans_up(self):
        self.read.return_value = "4132\n/devtools/browser/demo"
        self.socket.side_effect = ConnectionError()
        with self.assertRaises(ConnectionError):
            browser.Browser()
        self.close.assert_called_once()
