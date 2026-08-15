import unittest

from docsmith.frontmatter import split


class SplitTest(unittest.TestCase):
    def test_no_front_matter(self):
        meta, body = split("# Hi")
        self.assertEqual(meta, {})
        self.assertEqual(body, "# Hi")

    def test_parses_keys(self):
        meta, body = split("---\ntitle: Guide\nweight: 3\n---\n# Hi")
        self.assertEqual(meta, {"title": "Guide", "weight": "3"})
        self.assertEqual(body, "# Hi")

    def test_unclosed_block_is_body(self):
        meta, body = split("---\ntitle: Guide\n# Hi")
        self.assertEqual(meta, {})
        self.assertEqual(body, "---\ntitle: Guide\n# Hi")


if __name__ == "__main__":
    unittest.main()
