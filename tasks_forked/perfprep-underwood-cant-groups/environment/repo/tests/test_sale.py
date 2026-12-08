import unittest

from underwood.check import assert_dense, labels_in_code_order
from underwood.coupes import Coupe
from underwood.roll import load_roll
from underwood.sale import (
    cant_counts,
    cant_for_tag,
    first_tags,
    open_sale,
    tags_in_slot,
    tonnage_by_cant,
)


def _coupes():
    return [
        Coupe("a1", "HAW-W3-17", 3, "2024/25"),
        Coupe("a2", "ALD-E2-11", 5, "2024/25"),
        Coupe("a3", "hawthorn/w3/17", 2, "2024/25"),
        Coupe("a4", "ASH-S1-04", 4, "2023/24"),
        Coupe("a5", "CRW8", 1, "2024/25"),
        Coupe("a6", "S1-ASH-08", 6, "2024/25"),
    ]


class SaleTests(unittest.TestCase):
    def setUp(self):
        self.roll = load_roll()
        self.sale = open_sale(_coupes(), self.roll)

    def test_open_assigns_shared_slots(self):
        codes = self.sale.slotting.codes
        self.assertEqual(len(codes), 6)
        self.assertEqual(codes[0], codes[2])
        self.assertEqual(codes[0], codes[4])
        self.assertEqual(codes[3], codes[5])
        self.assertNotEqual(codes[0], codes[1])
        self.assertEqual(
            self.sale.slotting.labels,
            ("hawthorn", "alder", "ashpole"),
        )

    def test_tonnage_uses_slots(self):
        self.assertEqual(
            tonnage_by_cant(self.sale),
            {"hawthorn": 6, "alder": 5, "ashpole": 10},
        )

    def test_tags_in_slot(self):
        haw = self.sale.slotting.slot_of("hawthorn")
        self.assertEqual(tags_in_slot(self.sale, haw), ["a1", "a3", "a5"])
        with self.assertRaises(IndexError):
            tags_in_slot(self.sale, 99)

    def test_cant_for_tag(self):
        self.assertEqual(cant_for_tag(self.sale, "a2"), "alder")
        self.assertEqual(cant_for_tag(self.sale, "a6"), "ashpole")
        with self.assertRaises(KeyError):
            cant_for_tag(self.sale, "missing")

    def test_first_tags_follow_first_seen_cant(self):
        self.assertEqual(first_tags(self.sale), ["a1", "a2", "a4"])

    def test_cant_counts(self):
        self.assertEqual(
            cant_counts(self.sale),
            {"hawthorn": 3, "alder": 1, "ashpole": 2},
        )

    def test_duplicate_tags_rejected(self):
        dup = [Coupe("x", "HAW-W3-17", 1, "2024/25"), Coupe("x", "ALD-E2-11", 1, "2024/25")]
        with self.assertRaises(ValueError):
            open_sale(dup, self.roll)

    def test_assert_dense_and_label_order(self):
        assert_dense(self.sale)
        self.assertEqual(
            labels_in_code_order(self.sale),
            list(self.sale.slotting.labels),
        )


if __name__ == "__main__":
    unittest.main()
