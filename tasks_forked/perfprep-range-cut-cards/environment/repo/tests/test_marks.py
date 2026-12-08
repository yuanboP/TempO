import unittest

from rangebook.marks import BrandSpec, EarMark


def _spec(**overrides):
    base = dict(
        code="XBAR",
        iron="bar-over-X",
        position="LH",
        earmarks=(EarMark("L", "crop"),),
        owner="Calder",
        ranch="Open A",
    )
    base.update(overrides)
    return BrandSpec(**base)


class BrandSpecTests(unittest.TestCase):
    def test_accepts_recorded_mark(self):
        spec = _spec()
        self.assertEqual(spec.code, "XBAR")
        self.assertEqual(spec.earmarks[0].style, "crop")

    def test_rejects_bad_code(self):
        with self.assertRaises(ValueError):
            _spec(code="too-long-code")
        with self.assertRaises(ValueError):
            _spec(code="XA*")

    def test_rejects_unknown_position(self):
        with self.assertRaises(ValueError):
            _spec(position="XX")

    def test_rejects_empty_owner(self):
        with self.assertRaises(ValueError):
            _spec(owner="")

    def test_earmark_sides_and_styles(self):
        with self.assertRaises(ValueError):
            EarMark("M", "crop")
        with self.assertRaises(ValueError):
            EarMark("L", "notch")
