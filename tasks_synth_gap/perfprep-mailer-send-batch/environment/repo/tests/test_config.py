import unittest

from mailroom.config import DEFAULTS, from_env


class FromEnvTest(unittest.TestCase):
    def test_defaults_apply_when_env_is_empty(self):
        settings = from_env(env={})
        self.assertEqual(settings["host"], DEFAULTS["host"])
        self.assertEqual(settings["port"], 25)
        self.assertEqual(settings["sender"], DEFAULTS["sender"])

    def test_env_overrides_defaults(self):
        settings = from_env(env={"MAILROOM_HOST": "mx.example.com", "MAILROOM_PORT": "2525"})
        self.assertEqual(settings["host"], "mx.example.com")
        self.assertEqual(settings["port"], 2525)


if __name__ == "__main__":
    unittest.main()
