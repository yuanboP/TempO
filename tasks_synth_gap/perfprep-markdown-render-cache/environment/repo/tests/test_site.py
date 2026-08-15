import unittest

from docsmith.site import build_site


class BuildSiteTest(unittest.TestCase):
    def test_output_paths_and_content(self):
        out = build_site({
            "Getting Started": "---\ntitle: Getting Started\n---\n# Hello",
        })
        self.assertEqual(list(out), ["getting-started.html"])
        self.assertIn('<h1 id="hello">Hello</h1>', out["getting-started.html"])
        self.assertIn("<title>Getting Started</title>",
                      out["getting-started.html"])


if __name__ == "__main__":
    unittest.main()
