import os
import tempfile
import unittest

from loomworks import export, library


class ExportTest(unittest.TestCase):
    def test_grid_text(self):
        draft = library.plain_weave(ends=4, picks=2)
        self.assertEqual(export.grid_text(draft), "#.#.\n.#.#")

    def test_summary_text(self):
        draft = library.twill_2_2(ends=8, picks=4)
        text = export.summary_text(draft)
        self.assertIn("2/2 twill", text)
        self.assertIn("8 ends on 4 shafts", text)

    def test_write_sheet(self):
        draft = library.plain_weave(ends=4, picks=2)
        with tempfile.TemporaryDirectory() as room:
            path = os.path.join(room, "sheet.txt")
            export.write_sheet(draft, path)
            with open(path) as handle:
                body = handle.read()
        self.assertTrue(body.endswith("#.#.\n.#.#\n"))


if __name__ == "__main__":
    unittest.main()
