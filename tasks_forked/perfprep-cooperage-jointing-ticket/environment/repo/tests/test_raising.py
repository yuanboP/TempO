import unittest

from rivenloft.catalog import sample_tun, stave, cluster, cant, cask
from rivenloft.raising import all_staves, raise_cask, run_of, walk_pieces


class WalkTests(unittest.TestCase):
    def test_parent_before_children(self):
        tun = sample_tun()
        marks = [p.mark for p in walk_pieces(tun)]
        self.assertEqual(marks[0], "tun")
        self.assertIn("windward", marks)
        self.assertLess(marks.index("windward"), marks.index("w1"))
        self.assertEqual(len(marks), len(set(marks)))

    def test_all_staves_order(self):
        tun = sample_tun()
        marks = [s.mark for s in all_staves(tun)]
        self.assertEqual(marks, ["wa", "wb", "lc", "th"])


class RaiseTests(unittest.TestCase):
    def test_run_matches_manual_sum(self):
        tun = sample_tun()
        raise_cask(tun)
        # wa 14, wb 12, lc 12, th 20
        self.assertEqual(tun.run, 58)
        by_mark = {p.mark: p.run for p in walk_pieces(tun)}
        self.assertEqual(by_mark["w1"], 14)
        self.assertEqual(by_mark["w2"], 12)
        self.assertEqual(by_mark["windward"], 26)
        self.assertEqual(by_mark["lee"], 12)
        self.assertEqual(by_mark["l1"], 12)
        self.assertEqual(by_mark["top"], 20)

    def test_run_of_agrees_with_raised_field(self):
        tun = sample_tun()
        raise_cask(tun)
        for piece in walk_pieces(tun):
            fresh = sample_tun()
            twin = next(p for p in walk_pieces(fresh) if p.mark == piece.mark)
            self.assertEqual(run_of(twin), piece.run)

    def test_raise_is_idempotent(self):
        tun = sample_tun()
        raise_cask(tun)
        first = tun.run
        raise_cask(tun)
        self.assertEqual(tun.run, first)

    def test_nested_cant(self):
        inner = cluster("in", [stave("s", bilge=5, croze=1, shave=0, grain=(1,))])
        outer = cask("keg", [cant("body", [inner])])
        raise_cask(outer)
        self.assertEqual(outer.run, 8)
        self.assertEqual(outer.parts[0].run, 8)
        self.assertEqual(inner.run, 8)


if __name__ == "__main__":
    unittest.main()
