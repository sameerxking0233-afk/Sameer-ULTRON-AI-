import unittest

from app.services.command_service import CommandService


class CommandServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = CommandService()

    def assertCommand(self, text, action, target=""):
        result = self.service.parse(text)
        self.assertTrue(result["matched"], text)
        self.assertEqual(result["action"], action, text)
        if target:
            self.assertEqual(result["target"], target, text)

    def assertNoCommand(self, text):
        self.assertFalse(
            self.service.parse(text)["matched"],
            f"Unexpected command match: {text}"
        )

    def test_open_apps_hindi_and_english(self):
        for text in ("YouTube खोलो", "Open YouTube", "Chrome launch",
                     "WhatsApp चालू करो"):
            with self.subTest(text=text):
                self.assertCommand(text, "open_app")

    def test_settings_commands(self):
        self.assertCommand("Wi-Fi खोलो", "open_settings", "wifi")
        self.assertCommand("Wi-Fi चालू करो", "open_settings", "wifi")
        self.assertCommand("Bluetooth खोलो", "open_settings", "bluetooth")
        self.assertCommand("Settings खोलो", "open_settings", "main")

    def test_information_commands(self):
        self.assertCommand("बैटरी बताओ", "read_battery")
        self.assertCommand("अभी समय क्या है", "tell_time")
        self.assertCommand("आज की तारीख बताओ", "tell_time")

    def test_sensitive_actions_require_confirmation(self):
        for text, action in (
            ("अलार्म लगाओ", "set_alarm"),
            ("कॉल करो", "open_dialer"),
            ("SMS भेजो", "open_sms"),
        ):
            with self.subTest(text=text):
                result = self.service.parse(text)
                self.assertTrue(result["matched"])
                self.assertEqual(result["action"], action)
                self.assertTrue(result["needs_confirmation"])

    def test_information_requests_do_not_open_apps(self):
        self.assertNoCommand("मुझे YouTube के बारे में बताओ")
        self.assertNoCommand("YouTube की जानकारी दो")
        self.assertNoCommand("Chrome क्या होता है")

    def test_unsupported_toggle_commands_are_not_misrepresented(self):
        self.assertNoCommand("Wi-Fi बंद करो")
        self.assertNoCommand("Bluetooth बंद करो")
        self.assertNoCommand("Wi-Fi on करो")

    def test_unrelated_text_is_not_a_command(self):
        self.assertNoCommand("नमस्ते ULTRON")
        self.assertNoCommand("आज मौसम अच्छा है")


if __name__ == "__main__":
    unittest.main(verbosity=2)
