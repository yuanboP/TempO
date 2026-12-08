import unittest

from rangebook.build import make_book
from rangebook.compile import compile_roll
from rangebook.marks import BrandSpec, EarMark


def _pair():
    return [
        BrandSpec(
            "XBAR",
            "bar-over-X",
            "LH",
            (EarMark("L", "crop"), EarMark("R", "split")),
            "Calder",
            "Open A",
        ),
        BrandSpec(
            "T11",
            "tumbling-T",
            "RS",
            (),
            "Ibarra",
            "Two Pines",
        ),
    ]


class CompileTests(unittest.TestCase):
    def test_roll_keys_and_fields(self):
        book = make_book("Willow", _pair())
        seal, roll = compile_roll(book)
        self.assertEqual(len(seal), 64)
        self.assertEqual(set(roll), {"XBAR", "T11"})
        rec = roll["XBAR"]
        self.assertEqual(rec["iron"], "bar-over-X")
        self.assertEqual(rec["position"], "LH")
        self.assertEqual(rec["owner"], "Calder")
        self.assertEqual(rec["ranch"], "Open A")
        self.assertEqual(
            rec["earmarks"],
            [{"ear": "L", "style": "crop"}, {"ear": "R", "style": "split"}],
        )

    def test_empty_book(self):
        book = make_book("Willow", [])
        seal, roll = compile_roll(book)
        self.assertEqual(roll, {})
        self.assertEqual(len(seal), 64)

    def test_seal_stable_for_same_roll(self):
        a = make_book("Willow", _pair())
        b = make_book("Willow", _pair())
        self.assertEqual(compile_roll(a)[0], compile_roll(b)[0])

    def test_seal_changes_with_content(self):
        a = make_book("Willow", _pair())
        other = list(_pair())
        other[0] = BrandSpec(
            "XBAR",
            "bar-over-X",
            "RH",
            other[0].earmarks,
            "Calder",
            "Open A",
        )
        b = make_book("Willow", other)
        self.assertNotEqual(compile_roll(a)[0], compile_roll(b)[0])

    def test_rejects_truncated_blob(self):
        book = make_book("Willow", _pair())
        book.blob = book.blob.split(b"X|")[0]
        with self.assertRaises(ValueError):
            compile_roll(book)
