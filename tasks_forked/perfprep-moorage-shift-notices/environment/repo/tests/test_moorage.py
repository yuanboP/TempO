import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moorage.model import Berth, ManifestEntry, Marina, Reservation, canonical
from moorage.index import alias_forms, berth_holding, occupancy_index, reservation_index
from moorage.reconcile import plan_moorings, unclaimed_slips
from moorage.departures import departure_order, still_alongside
from moorage.tides import grounding_risk
from moorage.notices import Notice, berth_notice, render, reservation_notice


def sample_marina():
    return Marina(
        name="Culvert Reach",
        berths=[
            Berth("A1", "GB-1174-K", aliases=("old kestrel",), draft_m=1.8),
            Berth("A2", "gb 2280 t", draft_m=1.1),
            Berth("B4", "IE-9031-M", aliases=("HALCYON II", "ie9031"), draft_m=2.4),
        ],
        reservations=[Reservation("GB-4410-P", "C7")],
        soundings_m={"A1": 3.0, "A2": 1.2, "B4": 3.2, "C7": 4.0},
    )


class TestCanonical(unittest.TestCase):
    def test_strips_and_uppers(self):
        self.assertEqual(canonical("gb-1174 k"), "GB1174K")
        self.assertEqual(canonical("GB1174K"), "GB1174K")


class TestIndex(unittest.TestCase):
    def test_alias_forms_dedupes(self):
        berth = Berth("B4", "IE-9031-M", aliases=("ie 9031 m", "Halcyon II"))
        self.assertEqual(alias_forms(berth), ["IE9031M", "HALCYONII"])

    def test_occupancy_index_reaches_aliases(self):
        index = occupancy_index(sample_marina().berths)
        self.assertEqual(index["OLDKESTREL"].slip, "A1")
        self.assertEqual(index["IE9031"].slip, "B4")

    def test_berth_holding(self):
        marina = sample_marina()
        self.assertEqual(berth_holding(marina.berths, "gb 2280 t").slip, "A2")
        self.assertIsNone(berth_holding(marina.berths, "ZZ-0000-X"))

    def test_reservation_index(self):
        marina = sample_marina()
        self.assertEqual(reservation_index(marina.reservations), {"GB4410P": "C7"})


class TestReconcile(unittest.TestCase):
    def test_keeps_vessels_where_they_sit(self):
        marina = sample_marina()
        manifest = [
            ManifestEntry("old kestrel", "D9"),
            ManifestEntry("GB-2280-T", "A2"),
            ManifestEntry("GB-4410-P", "D1"),
        ]
        self.assertEqual(
            plan_moorings(marina, manifest),
            [("old kestrel", "A1"), ("GB-2280-T", "A2"), ("GB-4410-P", "C7")],
        )

    def test_unclaimed_slips(self):
        marina = sample_marina()
        manifest = [ManifestEntry("ie9031", "B4")]
        self.assertEqual(unclaimed_slips(marina, manifest), ["A1", "A2"])


class TestDepartures(unittest.TestCase):
    def test_deepest_first(self):
        marina = sample_marina()
        order = departure_order(marina, ["GB-2280-T", "old kestrel", "HALCYON II"])
        self.assertEqual(order, ["B4", "A1", "A2"])

    def test_still_alongside(self):
        marina = sample_marina()
        self.assertEqual(still_alongside(marina, ["ie9031", "ZZ0"]), ["ZZ0"])


class TestTides(unittest.TestCase):
    def test_flags_shallow_slip(self):
        marina = sample_marina()
        manifest = [ManifestEntry("GB-2280-T", "A2"), ManifestEntry("ie9031", "B4")]
        self.assertEqual(grounding_risk(marina, manifest), [("GB-2280-T", "A2")])


class TestNotices(unittest.TestCase):
    def test_states(self):
        marina = sample_marina()
        self.assertEqual(
            berth_notice(marina, "old kestrel", "A1"), Notice("old kestrel", "holding", "A1")
        )
        self.assertEqual(
            berth_notice(marina, "ie 9031 m", "C2"), Notice("ie 9031 m", "shifting", "B4")
        )
        self.assertEqual(
            berth_notice(marina, "GB-4410-P", "C7"), Notice("GB-4410-P", "arriving", None)
        )

    def test_reservation_notice(self):
        marina = sample_marina()
        self.assertEqual(
            reservation_notice(marina, "gb4410p"), Notice("gb4410p", "reserved", None)
        )
        self.assertEqual(
            reservation_notice(marina, "GB-2280-T"), Notice("GB-2280-T", "unreserved", None)
        )

    def test_render(self):
        self.assertEqual(render(Notice("X", "arriving", None)), "X: arriving")
        self.assertEqual(render(Notice("X", "shifting", "A1")), "X: shifting from A1")


if __name__ == "__main__":
    unittest.main()
