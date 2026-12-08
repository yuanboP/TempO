import unittest

from rigging import catalog
from rigging.checks import overloaded, spare_capacity
from rigging.labels import render_labels
from rigging.loads import LoadIndex, subtree_load
from rigging.plan import hang_order, plan_hangs
from rigging.report import by_leg, summary
from rigging.truss import Cluster, Fixture, clusters, depth_of, fixtures
from rigging.validate import branch_weight, find_cluster, fits_on


def small_rig():
    downstage = Cluster(
        "downstage",
        180.0,
        [
            Fixture("d1", "spot-1200", ["gobo-wheel", "iris"]),
            Fixture("d2", "spot-1200", ["gobo-wheel"]),
            Fixture("d3", "wash-575", ["barndoor", "gel-frame"], clamps=2),
        ],
    )
    upstage = Cluster(
        "upstage",
        90.0,
        [
            Fixture("u1", "par-64", ["gel-frame"]),
            Fixture("u2", "par-64", ["gel-frame"]),
            Cluster("ladder", 40.0, [Fixture("l1", "beam-230", ["top-hat"])]),
        ],
    )
    return Cluster("house", 400.0, [downstage, upstage])


class CatalogTest(unittest.TestCase):
    def test_rated_load_adds_body_accessories_clamps_and_bond(self):
        f = Fixture("x", "par-64", ["gel-frame"], clamps=2)
        self.assertAlmostEqual(f_load(f), 4.3 + 0.35 + 1.8 + 0.4)

    def test_unknown_body_is_rejected(self):
        with self.assertRaises(catalog.UnknownPart):
            catalog.rated_load(Fixture("x", "no-such-lamp"))

    def test_unknown_accessory_is_rejected(self):
        with self.assertRaises(catalog.UnknownPart):
            catalog.rated_load(Fixture("x", "par-64", ["moon-boots"]))


def f_load(fixture):
    return catalog.rated_load(fixture)


class TrussTest(unittest.TestCase):
    def test_counts(self):
        rig = small_rig()
        self.assertEqual(sum(1 for _ in clusters(rig)), 4)
        self.assertEqual(sum(1 for _ in fixtures(rig)), 6)

    def test_depth(self):
        rig = small_rig()
        ladder = find_cluster(rig, "ladder")
        self.assertEqual(depth_of(rig, ladder), 2)
        self.assertEqual(depth_of(rig, Cluster("stranger", 1.0)), -1)


class LoadTest(unittest.TestCase):
    def test_index_matches_direct_walk(self):
        rig = small_rig()
        index = LoadIndex.build(rig)
        for node in list(clusters(rig)) + list(fixtures(rig)):
            self.assertEqual(index.load_of(node), subtree_load(node))

    def test_index_covers_every_node(self):
        rig = small_rig()
        index = LoadIndex.build(rig)
        self.assertEqual(len(index), 10)
        self.assertIn(rig, index)

    def test_unknown_node_raises(self):
        index = LoadIndex.build(small_rig())
        with self.assertRaises(KeyError):
            index.load_of(Cluster("stranger", 1.0))

    def test_root_total_is_sum_of_lamps(self):
        rig = small_rig()
        expected = round(sum(catalog.rated_load(f) for f in fixtures(rig)), 3)
        self.assertAlmostEqual(subtree_load(rig), expected, places=3)


class PlanTest(unittest.TestCase):
    def test_shape(self):
        plan = plan_hangs(small_rig())
        self.assertEqual(plan["cluster"], "house")
        self.assertEqual(len(plan["children"]), 2)
        self.assertEqual(plan["children"][0]["cluster"], "downstage")
        self.assertEqual(plan["children"][0]["children"][0]["tag"], "d1")

    def test_hang_order_is_heaviest_first(self):
        order = hang_order(small_rig())
        self.assertEqual(order[0], "house")
        self.assertEqual(order[1], "downstage")
        self.assertEqual(order[-1], "ladder")


class CheckTest(unittest.TestCase):
    def test_nothing_overloaded_on_a_sane_rig(self):
        self.assertEqual(overloaded(small_rig()), [])

    def test_tight_hoist_is_reported(self):
        rig = small_rig()
        find_cluster(rig, "ladder").hoist = 1.0
        names = [row[0] for row in overloaded(rig)]
        self.assertEqual(names, ["ladder"])

    def test_spare_capacity_is_hoist_minus_carried(self):
        rig = small_rig()
        spare = spare_capacity(rig)
        index = LoadIndex.build(rig)
        for cluster in clusters(rig):
            self.assertAlmostEqual(
                spare[cluster.name], cluster.hoist - index.load_of(cluster), places=3
            )


class ReportTest(unittest.TestCase):
    def test_summary(self):
        s = summary(small_rig())
        self.assertEqual(s["rig"], "house")
        self.assertEqual(s["hoists"], 4)
        self.assertEqual(s["lamps"], 6)
        self.assertEqual(s["heaviest_leg"], "downstage")

    def test_by_leg(self):
        legs = by_leg(small_rig())
        self.assertEqual(sorted(legs), ["downstage", "upstage"])


class ValidateTest(unittest.TestCase):
    def test_branch_weight_matches_index(self):
        rig = small_rig()
        ladder = find_cluster(rig, "ladder")
        self.assertAlmostEqual(
            branch_weight(ladder), LoadIndex.build(rig).load_of(ladder), places=3
        )

    def test_fits_on(self):
        ladder = find_cluster(small_rig(), "ladder")
        self.assertTrue(fits_on(ladder, 40.0))
        self.assertFalse(fits_on(ladder, 2.0))


class LabelTest(unittest.TestCase):
    def test_indent_and_order(self):
        lines = render_labels(small_rig())
        self.assertEqual(len(lines), 10)
        self.assertTrue(lines[0].startswith("house :: hoist 400 kg"))
        self.assertTrue(lines[1].startswith("  downstage :: hoist 180 kg"))
        self.assertEqual(lines[2], "    - d1 [spot-1200]")

    def test_every_node_gets_a_line(self):
        rig = small_rig()
        lines = render_labels(rig)
        self.assertEqual(
            len(lines), sum(1 for _ in clusters(rig)) + sum(1 for _ in fixtures(rig))
        )


if __name__ == "__main__":
    unittest.main()
