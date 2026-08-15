import unittest

from feedlib.compose import CompositionError, mentions, prepare


class MentionsTest(unittest.TestCase):
    def test_finds_handles(self):
        self.assertEqual(mentions("cc @ada and @gh"), ["ada", "gh"])

    def test_deduplicates(self):
        self.assertEqual(mentions("@ada again @ada"), ["ada"])

    def test_plain_text(self):
        self.assertEqual(mentions("no one here"), [])


class PrepareTest(unittest.TestCase):
    def test_strips_and_shapes(self):
        draft = prepare("u1", "  hello @gh  ")
        self.assertEqual(
            draft, {"author_id": "u1", "body": "hello @gh", "mentions": ["gh"]}
        )

    def test_rejects_empty(self):
        with self.assertRaises(CompositionError):
            prepare("u1", "   ")

    def test_rejects_long_posts(self):
        with self.assertRaises(CompositionError):
            prepare("u1", "x" * 501)


if __name__ == "__main__":
    unittest.main()
