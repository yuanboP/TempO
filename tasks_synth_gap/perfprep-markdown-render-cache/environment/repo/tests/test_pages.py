import unittest

from docsmith.pages import build_page


class BuildPageTest(unittest.TestCase):
    def test_uses_front_matter_title(self):
        html = build_page("---\ntitle: Install\n---\n# Install\n\nRun `pip`.")
        self.assertIn("<title>Install</title>", html)
        self.assertIn('<h1 id="install">Install</h1>', html)
        self.assertIn("<p>Run <code>pip</code>.</p>", html)

    def test_untitled_default(self):
        html = build_page("Just a paragraph.")
        self.assertIn("<title>Untitled</title>", html)
        self.assertIn("<p>Just a paragraph.</p>", html)


if __name__ == "__main__":
    unittest.main()
