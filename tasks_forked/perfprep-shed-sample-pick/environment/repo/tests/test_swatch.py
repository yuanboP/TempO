import unittest

from shedmill.draft import parse_draft
from shedmill.recipes import HERRINGBONE, TABBY
from shedmill.swatch import face_row, paint_face, visible_ends


class SwatchTests(unittest.TestCase):
    def test_face_row_wraps_the_repeat(self):
        draft = parse_draft(TABBY)
        first = face_row(draft, 0, "black")
        wrapped = face_row(draft, draft.repeat, "black")
        self.assertEqual(first["treadle"], wrapped["treadle"])
        self.assertEqual(first["face"], wrapped["face"])
        self.assertEqual(wrapped["pick"], draft.repeat)

    def test_visible_ends_follows_the_face(self):
        draft = parse_draft(TABBY)
        row = face_row(draft, 0, "black")
        self.assertEqual(visible_ends(row), row["face"])

    def test_paint_face_enumerates_picks(self):
        draft = parse_draft(HERRINGBONE)
        wefts = ["navy", "navy", "cream"]
        rows = paint_face(draft, wefts)
        self.assertEqual([row["pick"] for row in rows], [0, 1, 2])
        self.assertEqual([row["weft"] for row in rows], wefts)

    def test_empty_weft_list(self):
        draft = parse_draft(TABBY)
        self.assertEqual(paint_face(draft, []), [])


if __name__ == "__main__":
    unittest.main()
