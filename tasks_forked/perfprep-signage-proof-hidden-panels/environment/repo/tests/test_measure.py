import unittest

from signworks import catalog, measure, prepared


class MeasureTest(unittest.TestCase):
    def test_panel_extents(self):
        extents = measure.panel_extents("atrium-north")
        self.assertEqual(extents["crest"], (34, 2))
        self.assertEqual(extents["body"], (34, 2))

    def test_sheet_extent(self):
        self.assertEqual(measure.sheet_extent("dock-east"), (28, 5))

    def test_panel_order(self):
        self.assertEqual(
            measure.panel_order("clinic-west"), ("crest", "body", "notice", "foot")
        )

    def test_new_revision_is_read_again(self):
        original = catalog.stencil_source("dock-east")
        try:
            catalog.file_sheet("dock-east", 'panel only width=10\n  line "hi"\n')
            self.assertEqual(measure.sheet_extent("dock-east"), (10, 1))
        finally:
            catalog.file_sheet("dock-east", original)
            prepared.forget("dock-east")
        self.assertEqual(measure.sheet_extent("dock-east"), (28, 5))


if __name__ == "__main__":
    unittest.main()
