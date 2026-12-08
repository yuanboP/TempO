import unittest

import fixtures

from sluice import topology


class TopologyTest(unittest.TestCase):
    def test_route_runs_from_the_head(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(network.route("LAT-A1"), ("HEAD", "MAIN-A", "LAT-A1"))
        self.assertEqual(network.route("HEAD"), ("HEAD",))

    def test_sequence_is_head_outwards(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(network.sequence[0], "HEAD")
        self.assertEqual(network.sequence[-1], "LAT-B1")

    def test_head_share_is_limited_by_the_narrowest_reach(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(topology.head_share(network, "LAT-A2"), 80)
        self.assertEqual(topology.head_share(network, "MAIN-B"), 50)

    def test_single_channel_helpers_agree(self):
        district = fixtures.small()
        network = topology.resolve_network(district)
        for cid in network.sequence:
            self.assertEqual(
                topology.channel_head_share(district, cid),
                topology.head_share(network, cid),
            )
            self.assertEqual(
                topology.channel_deliverable(district, cid),
                topology.deliverable(network, cid),
            )

    def test_unknown_parent_is_rejected(self):
        district = fixtures.small()
        district.channels["LAT-C1"] = type(district.channels["HEAD"])(
            "LAT-C1", "MAIN-Z", 100
        )
        with self.assertRaises(KeyError):
            topology.resolve_network(district)


if __name__ == "__main__":
    unittest.main()
