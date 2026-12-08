import unittest

from bindery import Press, make_gathering, make_volume
from bindery.model import Leaf
from bindery import collation, lookup, reports, terminal


def sample_volume():
    a = make_gathering("A", [Leaf("a1"), Leaf("a2", "foxed"), Leaf("a3")])
    b = make_gathering("B", [Leaf("b1"), Leaf("b2")])
    c = make_gathering("C", [Leaf("c1", "torn")])
    return make_volume("MS 4", [a, b, c], binding="limp vellum")


class CollationTests(unittest.TestCase):
    def test_folios_run_across_the_whole_volume(self):
        folios = collation.fold_folios(sample_volume())
        self.assertEqual(folios["a1"], 1)
        self.assertEqual(folios["b1"], 4)
        self.assertEqual(folios["c1"], 6)

    def test_gathering_span(self):
        volume = sample_volume()
        folios = collation.fold_folios(volume)
        self.assertEqual(collation.gathering_span(folios, volume.gatherings[1]), (4, 5))

    def test_empty_gathering_has_no_span(self):
        folios = {}
        self.assertIsNone(collation.gathering_span(folios, make_gathering("Z", [])))

    def test_signature_at(self):
        volume = sample_volume()
        self.assertEqual(collation.signature_at(volume, 1), "A")
        self.assertEqual(collation.signature_at(volume, 5), "B")
        self.assertIsNone(collation.signature_at(volume, 99))

    def test_duplicate_leaf_is_rejected(self):
        volume = make_volume("MS 5", [make_gathering("A", [Leaf("x"), Leaf("x")])])
        with self.assertRaises(ValueError):
            collation.fold_folios(volume)


class PressTests(unittest.TestCase):
    def test_folio_index_matches_a_direct_collation(self):
        volume = sample_volume()
        press = Press()
        self.assertEqual(press.folio_index(volume), collation.fold_folios(volume))

    def test_open_and_release(self):
        volume = sample_volume()
        press = Press()
        press.open(volume)
        self.assertEqual(press.opened, ("MS 4",))
        press.release(volume)
        self.assertEqual(press.opened, ())


class LookupTests(unittest.TestCase):
    def test_position_of(self):
        self.assertEqual(lookup.position_of(sample_volume(), "b2"), 5)

    def test_missing_leaf(self):
        self.assertIsNone(lookup.position_of(sample_volume(), "zz"))
        self.assertFalse(lookup.leaf_in_volume(sample_volume(), "zz"))

    def test_leaf_by_id(self):
        self.assertEqual(lookup.leaf_by_id(sample_volume(), "a2").condition, "foxed")


class ReportTests(unittest.TestCase):
    def test_spine_label(self):
        self.assertEqual(reports.spine_label(Press(), sample_volume()), "MS 4 (6 ff.)")

    def test_binding_slip(self):
        slip = reports.binding_slip(Press(), sample_volume())
        self.assertEqual(slip["binding"], "limp vellum")
        self.assertEqual(slip["gatherings"][0]["span"], (1, 3))

    def test_shelf_report(self):
        lines = reports.shelf_report(Press(), sample_volume())
        self.assertEqual(lines[2], "C ff. 6-6")

    def test_folio_run(self):
        self.assertEqual(reports.folio_run(Press(), sample_volume(), "B"), [4, 5])
        self.assertEqual(reports.folio_run(Press(), sample_volume(), "Q"), [])


class TerminalTests(unittest.TestCase):
    def test_questions(self):
        volume = sample_volume()
        self.assertEqual(terminal.answer(volume, "folio: b1"), "f. 4")
        self.assertEqual(terminal.answer(volume, "present: c1"), "yes")
        self.assertEqual(terminal.answer(volume, "present: zz"), "no")
        self.assertEqual(terminal.answer(volume, "binding:"), "limp vellum")
        self.assertEqual(terminal.answer(volume, "weight:"), "no such question")


if __name__ == "__main__":
    unittest.main()
