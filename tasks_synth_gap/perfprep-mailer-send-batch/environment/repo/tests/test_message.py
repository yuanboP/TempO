import unittest

from mailroom.message import InvalidAddress, Message, compile_envelope


class CompileEnvelopeTest(unittest.TestCase):
    def test_payload_contains_headers_and_body(self):
        msg = Message("kim@example.com", "Hello", "Line one", headers={"X-Tag": "ops"})
        env = compile_envelope(msg, "no-reply@example.com")
        self.assertEqual(env.sender, "no-reply@example.com")
        self.assertEqual(env.recipient, "kim@example.com")
        self.assertIn("Subject: Hello", env.payload)
        self.assertIn("X-Tag: ops", env.payload)
        self.assertTrue(env.payload.endswith("Line one"))

    def test_extra_headers_are_sorted(self):
        msg = Message("kim@example.com", "s", "b", headers={"X-B": "2", "X-A": "1"})
        env = compile_envelope(msg, "no-reply@example.com")
        self.assertLess(env.payload.index("X-A: 1"), env.payload.index("X-B: 2"))

    def test_rejects_bad_recipient(self):
        with self.assertRaises(InvalidAddress):
            compile_envelope(Message("not-an-address", "s", "b"), "no-reply@example.com")

    def test_rejects_bad_sender(self):
        with self.assertRaises(InvalidAddress):
            compile_envelope(Message("kim@example.com", "s", "b"), "broken")


if __name__ == "__main__":
    unittest.main()
