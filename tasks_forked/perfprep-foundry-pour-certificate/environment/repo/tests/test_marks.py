import unittest

from crucible import assay, marks

from tests.fixtures import make_heat


class MarksTest(unittest.TestCase):
    def test_compose(self):
        self.assertEqual(marks.compose_mark("abc123", "H-001"), "abc123-H-001")

    def test_ingot_mark(self):
        heat = make_heat("H3001", "AA6061", 3, 7)
        ingot = heat.ingots[1]
        self.assertEqual(
            marks.ingot_mark(heat, ingot),
            "%s-%s" % (assay.short_stamp(heat), ingot.code),
        )

    def test_parse(self):
        self.assertEqual(marks.parse_mark("abc123-H1-004"), ("abc123", "H1-004"))


if __name__ == "__main__":
    unittest.main()
