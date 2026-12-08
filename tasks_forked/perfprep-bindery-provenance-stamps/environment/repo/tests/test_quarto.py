"""Tests for quarto."""

import unittest

from quarto import (
    Gathering,
    Leaf,
    Press,
    Volume,
    binding_report,
    collate,
    divergent,
    fold_seal,
    gathering_ids,
    leaves_of,
    mark_for,
    seal_of,
    signature_index,
    stamp_text,
)
from quarto.errors import UnknownGathering


def build_volume(titles=("aa", "bb", "cc"), per=4):
    gatherings = []
    for gathering_id in titles:
        leaves = tuple(
            Leaf(
                leaf_id="%s-%d" % (gathering_id, position),
                gathering_id=gathering_id,
                position=position,
                impression=("%s/%d" % (gathering_id, position)).encode("utf-8"),
            )
            for position in range(per)
        )
        gatherings.append(Gathering(gathering_id=gathering_id, leaves=leaves))
    return Volume(title="test volume", gatherings=tuple(gatherings))


class ModelTests(unittest.TestCase):
    def test_fold_order(self):
        volume = build_volume()
        gathering = volume.gathering("bb")
        self.assertEqual(
            [leaf.position for leaf in gathering.in_fold_order()], [0, 1, 2, 3]
        )

    def test_unknown_gathering(self):
        volume = build_volume()
        with self.assertRaises(UnknownGathering):
            volume.gathering("zz")

    def test_leaves_spans_the_volume(self):
        volume = build_volume()
        self.assertEqual(len(volume.leaves()), 12)
        self.assertEqual(volume.leaves()[0].leaf_id, "aa-0")
        self.assertEqual(volume.leaves()[-1].leaf_id, "cc-3")

    def test_recto(self):
        volume = build_volume()
        self.assertTrue(volume.leaves()[0].recto())
        self.assertFalse(volume.leaves()[1].recto())


class SealTests(unittest.TestCase):
    def test_seal_is_stable(self):
        volume = build_volume()
        self.assertEqual(
            fold_seal(volume.gathering("aa")), fold_seal(volume.gathering("aa"))
        )

    def test_seal_depends_on_the_gathering(self):
        volume = build_volume()
        self.assertNotEqual(
            fold_seal(volume.gathering("aa")), fold_seal(volume.gathering("bb"))
        )

    def test_press_agrees_with_fold_seal(self):
        volume = build_volume()
        press = Press(volume)
        self.assertEqual(press.seal("cc"), fold_seal(volume.gathering("cc")))

    def test_press_records_what_it_answered(self):
        volume = build_volume()
        press = Press(volume)
        press.seal("aa")
        press.seal("cc")
        self.assertEqual(press.sealed(), ["aa", "cc"])
        press.clear()
        self.assertEqual(press.sealed(), [])

    def test_seal_of(self):
        volume = build_volume()
        self.assertEqual(seal_of(volume, "bb"), fold_seal(volume.gathering("bb")))


class CollationTests(unittest.TestCase):
    def test_collate(self):
        volume = build_volume()
        sealed = collate(volume)
        self.assertEqual(sorted(sealed), ["aa", "bb", "cc"])
        self.assertEqual(sealed["aa"], fold_seal(volume.gathering("aa")))

    def test_divergent(self):
        volume = build_volume()
        expected = collate(volume)
        self.assertEqual(divergent(volume, expected), [])
        expected["bb"] = "0" * 64
        self.assertEqual(divergent(volume, expected), ["bb"])

    def test_signature_index(self):
        volume = build_volume()
        index = signature_index(volume)
        flat = sorted(g for ids in index.values() for g in ids)
        self.assertEqual(flat, ["aa", "bb", "cc"])

    def test_registry(self):
        volume = build_volume()
        self.assertEqual(gathering_ids(volume), ["aa", "bb", "cc"])
        self.assertEqual(len(leaves_of(volume, "aa")), 4)


class StampTests(unittest.TestCase):
    def test_mark_for(self):
        volume = build_volume()
        leaf = volume.leaves()[2]
        seal = seal_of(volume, leaf.gathering_id)
        self.assertEqual(mark_for(leaf, seal), "%s-002" % seal[:8])

    def test_stamp_text(self):
        volume = build_volume()
        text = stamp_text(volume, "aa")
        self.assertTrue(text.startswith("aa "))
        self.assertEqual(len(text.split()[1]), 12)


class ReportTests(unittest.TestCase):
    def test_binding_report(self):
        volume = build_volume()
        report = binding_report(volume)
        self.assertIn("volume: test volume", report)
        self.assertEqual(len(report.splitlines()), 4)
        self.assertIn("leaves=4", report)


if __name__ == "__main__":
    unittest.main()
