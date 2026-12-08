"""The cellar book: racks, seals and the reports drawn off them."""

from . import lookup
from .bottles import Rack
from .seals import SealBook, seal_matches


class Cellar:
    """A cellar's racks together with the seals taken against them."""

    def __init__(self, rackset):
        self.racks = rackset
        self.seals = SealBook()

    # -- racks -----------------------------------------------------------

    def rack(self, rack_id):
        return self.racks.rack(rack_id)

    def open_rack(self, rack_id, aisle="A"):
        return self.racks.attach(Rack(rack_id, aisle=aisle))

    def shelve(self, rack_id, bottle):
        rack = self.rack(rack_id)
        rack.add(bottle)
        return rack

    def pull(self, rack_id, code):
        rack = self.rack(rack_id)
        return rack.remove(code)

    # -- single bottle ---------------------------------------------------

    def bottle(self, code):
        return lookup.find_bottle(self.racks, code)

    def where_is(self, code):
        return lookup.locate(self.racks, code)

    def seal_for_bottle(self, code):
        return lookup.seal_at(self.racks, code)

    def spot_check(self, code, expected_seal):
        """Confirm one bottle's rack still carries the seal on the docket."""
        return seal_matches(self.seal_for_bottle(code), expected_seal)

    # -- rack level ------------------------------------------------------

    def rack_seal(self, rack_id):
        return self.seals.seal_of(self.rack(rack_id))

    def verify_rack(self, rack_id, expected_seal):
        return seal_matches(self.seals.seal_of(self.rack(rack_id)), expected_seal)

    def export_rack(self, rack_id):
        rack = self.rack(rack_id)
        seal = self.seals.seal_of(rack)
        return {
            "rack_id": rack.rack_id,
            "aisle": rack.aisle,
            "seal": seal,
            "bottles": [b.describe() for b in rack.bottles],
        }

    def audit_manifest(self):
        """One line per rack for the cellar master's morning walk."""
        lines = []
        for rack in self.racks.in_order():
            seal = self.seals.seal_of(rack)
            lines.append(
                {
                    "rack_id": rack.rack_id,
                    "aisle": rack.aisle,
                    "count": len(rack.bottles),
                    "seal": seal,
                }
            )
        return lines

    def aisle_digest(self, aisle):
        """Seals for every rack in one aisle, keyed by rack id."""
        digest = {}
        for rack in self.racks.in_order():
            if rack.aisle != aisle:
                continue
            digest[rack.rack_id] = self.seals.seal_of(rack)
        return digest

    def reseal(self, rack_id):
        self.seals.forget(rack_id)
        return self.rack_seal(rack_id)
