"""Serial link to the cold-store terminal that fronts the vault racks."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Chamber:
    """A cold chamber in the vault."""

    code: str
    label: str
    setpoint_c: float
    decommissioned: bool = False


@dataclass(frozen=True)
class Lot:
    """A single accession lot sitting on a rack."""

    lot_id: str
    chamber: str
    taxon: str
    seeds: int
    last_test_day: int
    germination_pct: float
    quarantined: bool = False


class ColdTerminal:
    """Talks to the vault controller.

    Every public method on this class is one exchange with the controller and
    bumps :attr:`round_trips`.
    """

    def __init__(self, chambers, lots):
        self._chambers = list(chambers)
        self._lots = list(lots)
        self.round_trips = 0

    def snapshot(self):
        """Chambers and lots as the controller currently holds them."""
        self.round_trips += 1
        return list(self._chambers), list(self._lots)

    def scan_chamber(self, code):
        """Lots the controller holds against chamber `code`."""
        self.round_trips += 1
        return [lot for lot in self._lots if lot.chamber == code]

    def stage_lot(self, lot):
        """Place a new lot on a rack."""
        self.round_trips += 1
        self._lots.append(lot)

    def flag_lot(self, lot_id, quarantined=True):
        """Set or clear the quarantine flag on a lot."""
        self.round_trips += 1
        for index, lot in enumerate(self._lots):
            if lot.lot_id == lot_id:
                self._lots[index] = replace(lot, quarantined=quarantined)
                return
        raise KeyError(lot_id)
