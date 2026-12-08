import unittest

from lockside.models import Chamber, Craft, Pound
from lockside.cottage import Cottage
from lockside.office import Office
from lockside.sills import craft_that_ground


class SillTests(unittest.TestCase):
    def test_grounds_when_clearance_is_short(self):
        office = Office()
        pound = Pound("PU", "up", level_m=10.0)
        chamber = Chamber(
            "K", "k", upstream_id="PU", downstream_id="PD",
            max_beam_m=4.0, max_draft_m=3.0, sill_m=8.5,
        )
        office.record(
            Craft("ok", "Ok", 2.0, 1.0, "PU", hailed_at=1)
        )
        office.record(
            Craft("low", "Low", 2.0, 2.0, "PU", hailed_at=2)
        )
        cottage = Cottage(office)
        cottage.copy_from_office()
        flagged = craft_that_ground(chamber, pound, cottage)
        self.assertEqual([c.id for c in flagged], ["low"])


if __name__ == "__main__":
    unittest.main()
