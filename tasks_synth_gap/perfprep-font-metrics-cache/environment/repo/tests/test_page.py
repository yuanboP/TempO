import unittest

from quire.page import PAGE_SIZES, Page


class PageTests(unittest.TestCase):
    def test_default_is_a4(self):
        page = Page()
        self.assertEqual((page.width, page.height), PAGE_SIZES["a4"])

    def test_content_width_subtracts_margins(self):
        page = Page("letter", margin=36.0)
        self.assertAlmostEqual(page.content_width, 612.0 - 72.0)

    def test_content_box(self):
        page = Page("legal", margin=50.0)
        self.assertEqual(page.content_box(), (50.0, 50.0, 562.0, 958.0))


if __name__ == "__main__":
    unittest.main()
