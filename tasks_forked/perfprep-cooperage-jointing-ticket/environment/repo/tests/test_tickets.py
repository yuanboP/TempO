import unittest

from rivenloft.catalog import cluster, sample_tun, stave
from rivenloft.tickets import (
    croze_check,
    grain_flags,
    heading_blank,
    hoop_order,
    loose_cluster_run,
)


class TicketTests(unittest.TestCase):
    def test_hoop_order(self):
        self.assertEqual(hoop_order(sample_tun()), 2)

    def test_heading_blank(self):
        self.assertEqual(heading_blank(sample_tun()), 20)

    def test_croze_check_default_passes(self):
        self.assertTrue(croze_check(sample_tun()))

    def test_croze_check_tight_limit(self):
        self.assertFalse(croze_check(sample_tun(), limit=20))

    def test_grain_flags_empty_on_sample(self):
        self.assertEqual(grain_flags(sample_tun()), [])

    def test_grain_flags_wild_stock(self):
        tun = sample_tun()
        tun.parts[0].parts[0].staves[0].grain = (-4,)
        self.assertEqual(grain_flags(tun), ["wa"])

    def test_loose_cluster_run(self):
        cl = cluster("loose", [stave("x", bilge=7, croze=1, shave=1, grain=(2,))])
        self.assertEqual(loose_cluster_run(cl), 10)
        self.assertIsNone(cl.run)


if __name__ == "__main__":
    unittest.main()
