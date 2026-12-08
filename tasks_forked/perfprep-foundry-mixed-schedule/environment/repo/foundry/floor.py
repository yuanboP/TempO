"""Pour-floor bookkeeping for one shift."""

from . import alloys
from .crucible import Crucible
from .tickets import Casting, MouldTicket, normalise


class Foundry:
    """One pour floor, holding whatever the shift has up to heat."""

    def __init__(self, shop_code="A1"):
        self.shop_code = shop_code
        self._crucibles = {}
        self._serial = 0
        self.log = []

    def _crucible_for(self, grade):
        spec = alloys.lookup(grade)
        crucible = self._crucibles.get(spec.grade)
        if crucible is None:
            crucible = Crucible.charge(spec)
            self._crucibles[spec.grade] = crucible
        return crucible

    def register_pour(self, crucible, ticket):
        """Pour ``ticket`` off ``crucible`` and write it into the shift log.

        ``ticket`` must already be normalised.
        """
        self._serial += 1
        net = crucible.pour(ticket.cavities)
        casting = Casting(
            serial="%s-%05d" % (self.shop_code, self._serial),
            grade=crucible.spec.grade,
            mould_id=ticket.mould_id,
            cavities=ticket.cavities,
            net_kg=net,
            tap_c=crucible.tap_c,
        )
        self.log.append(casting.serial)
        return casting

    def pour_run(self, grade, mould_ids, cavities=None):
        """Pour a run of moulds that all share one grade."""
        crucible = self._crucible_for(grade)
        castings = []
        for mould_id in mould_ids:
            ticket = normalise(MouldTicket(grade, mould_id, cavities))
            castings.append(self.register_pour(crucible, ticket))
        return castings

    def pour_trial(self, grade, mould_id, cavities=None):
        """Pour a single trial mould against the shift log."""
        ticket = normalise(MouldTicket(grade, mould_id, cavities))
        crucible = self._crucible_for(ticket.grade)
        return self.register_pour(crucible, ticket)

    def top_off(self, grade, mould_ids):
        """Re-pour short-filled moulds from an earlier run."""
        crucible = self._crucible_for(grade)
        return [
            self.register_pour(crucible, normalise(MouldTicket(grade, mould_id, 1)))
            for mould_id in mould_ids
        ]

    def charged_grades(self):
        return sorted(self._crucibles)
