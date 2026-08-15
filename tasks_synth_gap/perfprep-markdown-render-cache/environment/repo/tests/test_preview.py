import unittest

from docsmith.preview import changed_blocks, preview_patch


class PreviewTest(unittest.TestCase):
    def test_patch_payload(self):
        source = "# Title\n\nOld paragraph."
        self.assertEqual(preview_patch(source, 1),
                         {"block": 1, "html": "<p>Old paragraph.</p>"})

    def test_changed_blocks(self):
        old = "# Title\n\nOld paragraph."
        new = "# Title\n\nNew paragraph.\n\nExtra."
        self.assertEqual(changed_blocks(old, new), [1, 2])

    def test_no_changes(self):
        source = "# Title\n\nSame."
        self.assertEqual(changed_blocks(source, source), [])


if __name__ == "__main__":
    unittest.main()
