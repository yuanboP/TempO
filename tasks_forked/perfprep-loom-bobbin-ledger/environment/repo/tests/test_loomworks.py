import unittest

from loomworks import MillSession, build_warp, shade_family, shade_key, strand_tag
from loomworks.dressing import (
    anchor_note,
    dressing_plan,
    dressing_summary,
    reed_map,
)
from loomworks.rack import matching_warps, rack_card, rack_slots

ROWS = [
    (0, "linen", 12, "L-441"),
    (1, "linen", 12, "L-441"),
    (2, "wool", 9, "W-207"),
    (3, "wool", 9, "W-207"),
    (4, "silk", 21, "S-018"),
    (5, "silk", 21, "S-019"),
]


def floor():
    session = MillSession()
    session.admit(build_warp("herringbone-a", 2, ROWS))
    session.admit(build_warp("herringbone-b", 2, ROWS[:4]))
    return session


class ShadeTests(unittest.TestCase):
    def test_key_is_stable(self):
        warp = build_warp("x", 2, ROWS)
        self.assertEqual(shade_key(warp), shade_key(build_warp("x", 2, ROWS)))

    def test_key_follows_strand_order_not_input_order(self):
        shuffled = list(reversed(ROWS))
        self.assertEqual(
            shade_key(build_warp("x", 2, ROWS)),
            shade_key(build_warp("x", 2, shuffled)),
        )

    def test_key_changes_with_a_strand(self):
        other = ROWS[:-1] + [(5, "silk", 21, "S-777")]
        self.assertNotEqual(
            shade_key(build_warp("x", 2, ROWS)),
            shade_key(build_warp("x", 2, other)),
        )

    def test_strand_tag_carries_slot(self):
        warp = build_warp("x", 2, ROWS)
        tag = strand_tag(warp, warp.strands[2])
        self.assertTrue(tag.endswith("/002"))
        self.assertTrue(tag.startswith(shade_key(warp)[:10]))

    def test_index_matches_direct_reading(self):
        session = floor()
        warp = session.warp("herringbone-a")
        self.assertEqual(session.shade_key(warp), shade_key(warp))

    def test_index_follows_a_redress(self):
        session = floor()
        warp = session.warp("herringbone-a")
        first = session.shade_key(warp)
        warp.strands = warp.strands[:3]
        session.redress(warp)
        self.assertNotEqual(session.shade_key(warp), first)

    def test_shade_family(self):
        self.assertEqual(shade_family("abcdef"), "ab")


class DressingTests(unittest.TestCase):
    def test_plan_has_a_row_per_strand_in_slot_order(self):
        session = floor()
        warp = session.warp("herringbone-a")
        plan = dressing_plan(session, warp)
        self.assertEqual([row["slot"] for row in plan], [0, 1, 2, 3, 4, 5])
        self.assertEqual(plan[4]["fibre"], "silk")
        self.assertEqual(plan[0]["shade"], shade_key(warp)[:6])

    def test_reed_map_groups_by_dent(self):
        session = floor()
        dents = reed_map(session, session.warp("herringbone-a"))
        self.assertEqual(dents, {0: [0, 1], 1: [2, 3], 2: [4, 5]})

    def test_anchor_note_names_lowest_slot(self):
        session = floor()
        self.assertTrue(anchor_note(session.warp("herringbone-a")).endswith("/000"))

    def test_summary(self):
        session = floor()
        warp = session.warp("herringbone-a")
        summary = dressing_summary(session, warp)
        self.assertEqual(summary["warp"], "herringbone-a")
        self.assertEqual(summary["ends"], 6)
        self.assertEqual(summary["shade"], shade_key(warp))
        self.assertEqual(summary["mean_twist"], 14.0)


class RackTests(unittest.TestCase):
    def test_rack_card(self):
        session = floor()
        warp = session.warp("herringbone-b")
        self.assertIn("sett 2", rack_card(session, warp))
        self.assertIn(shade_key(warp)[:10], rack_card(session, warp))

    def test_rack_slots_cover_every_warp(self):
        session = floor()
        names = sorted(n for group in rack_slots(session).values() for n in group)
        self.assertEqual(names, ["herringbone-a", "herringbone-b"])

    def test_matching_warps(self):
        session = MillSession()
        first = session.admit(build_warp("one", 2, ROWS))
        session.admit(build_warp("two", 2, ROWS))
        session.admit(build_warp("three", 2, ROWS[:2]))
        self.assertEqual(matching_warps(session, first), ["two"])


if __name__ == "__main__":
    unittest.main()
