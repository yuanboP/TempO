import unittest

from bindery import Bindery, Gathering, Leaf, Volume
from bindery.manifest import cover_line, docket_lines, leaf_marker
from bindery.sealing import SealRegistry, blend, fold_gathering


def sample(gid="G-01", n=4):
    g = Gathering(gid=gid, revision=0)
    for i in range(n):
        g.add(Leaf(slug="%s-l%02d" % (gid, i), ink=b"ink" * (i + 1)))
    return g


class ModelTests(unittest.TestCase):
    def test_add_bumps_revision(self):
        g = sample(n=3)
        self.assertEqual(g.revision, 3)
        self.assertEqual(len(g.leaves), 3)

    def test_bulk_is_total_ink(self):
        g = sample(n=3)
        self.assertEqual(g.bulk(), 3 + 6 + 9)

    def test_volume_leaf_count(self):
        v = Volume(title="Atlas", gatherings=[sample("A", 2), sample("B", 5)])
        self.assertEqual(v.leaf_count(), 7)


class SealTests(unittest.TestCase):
    def test_fold_is_stable(self):
        g = sample()
        self.assertEqual(fold_gathering(g), fold_gathering(g))

    def test_fold_tracks_content(self):
        g = sample()
        before = fold_gathering(g)
        g.add(Leaf(slug="extra", ink=b"x"))
        self.assertNotEqual(before, fold_gathering(g))

    def test_fold_tracks_order(self):
        g = sample()
        before = fold_gathering(g)
        g.leaves.reverse()
        self.assertNotEqual(before, fold_gathering(g))

    def test_registry_agrees_with_fold(self):
        g = sample()
        r = SealRegistry()
        self.assertEqual(r.seal(g), fold_gathering(g))
        self.assertEqual(r.known(), 1)

    def test_registry_follows_revision(self):
        g = sample()
        r = SealRegistry()
        first = r.seal(g)
        g.add(Leaf(slug="late", ink=b"z"))
        self.assertNotEqual(first, r.seal(g))
        self.assertEqual(r.known(), 2)

    def test_forget(self):
        g = sample()
        r = SealRegistry()
        r.seal(g)
        r.forget(g)
        self.assertEqual(r.known(), 0)

    def test_blend_is_distinct_per_token(self):
        seal = fold_gathering(sample())
        self.assertNotEqual(blend(seal, "a"), blend(seal, "b"))


class ManifestTests(unittest.TestCase):
    def test_leaf_marker_matches_blend(self):
        g = sample()
        self.assertEqual(
            leaf_marker(g, g.leaves[2]), blend(fold_gathering(g), g.leaves[2].slug)
        )

    def test_cover_line_names_gathering(self):
        g = sample()
        line = cover_line(g)
        self.assertTrue(line.startswith("G-01 r4 "))

    def test_docket_lines_one_per_leaf(self):
        g = sample()
        lines = docket_lines(fold_gathering(g), g)
        self.assertEqual(len(lines), len(g.leaves))
        self.assertIn(g.leaves[0].slug, lines[0])


class BinderyTests(unittest.TestCase):
    def test_spine_marker_is_stable(self):
        b = Bindery()
        g = sample()
        self.assertEqual(b.spine_marker(g), b.spine_marker(g))

    def test_title_marker_matches_first_leaf(self):
        b = Bindery()
        g = sample()
        self.assertEqual(b.title_marker(g), leaf_marker(g, g.leaves[0]))

    def test_docket_and_bulk(self):
        b = Bindery()
        g = sample()
        self.assertEqual(len(b.docket(g)), 4)
        self.assertIn("leaves=4", b.bulk_note(g))

    def test_matches(self):
        b = Bindery()
        g = sample()
        self.assertTrue(b.matches(g, fold_gathering(g)))
        self.assertFalse(b.matches(g, "0" * 32))

    def test_volume_marker_depends_on_order(self):
        b = Bindery()
        a, c = sample("A", 2), sample("C", 3)
        one = b.volume_marker(Volume(title="V", gatherings=[a, c]))
        two = b.volume_marker(Volume(title="V", gatherings=[c, a]))
        self.assertNotEqual(one, two)

    def test_wrap_label(self):
        b = Bindery()
        g = sample()
        self.assertEqual(b.wrap_label(g), cover_line(g))


if __name__ == "__main__":
    unittest.main()
