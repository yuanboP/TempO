"""Export tests."""

import os
import tempfile
import unittest

from inkwell import NoteStore, export_all, to_markdown


class ExportTest(unittest.TestCase):
    def test_to_markdown_lists_tags_sorted(self):
        store = NoteStore()
        made = store.add("Tea Log", body="steep 3 min", tags=["recipe", "journal"])
        text = to_markdown(made)
        self.assertIn("# Tea Log", text)
        self.assertIn("Tags: journal, recipe", text)
        self.assertIn("steep 3 min", text)

    def test_export_all_writes_one_file_per_note(self):
        store = NoteStore()
        store.add("Tea Log", body="steep 3 min")
        store.add("Packing List")
        with tempfile.TemporaryDirectory() as root:
            paths = export_all(store, root)
            self.assertEqual(len(paths), 2)
            for path in paths:
                self.assertTrue(os.path.exists(path))
            self.assertTrue(paths[0].endswith("tea-log-1.md"))


if __name__ == "__main__":
    unittest.main()
