"""Lock cottage board: the keeper's working picture of the flight."""

import copy
from typing import List, Optional

from lockside.models import Craft
from lockside.office import Office


class Cottage:
    """Board hanging in the lock cottage for the current watch.

    At the start of a watch the keeper copies the navigation office list
    onto the board. During the watch they pencil arrivals, lock-ins, and
    departures as they happen on the flight.
    """

    def __init__(self, office: Office) -> None:
        self.office = office
        self._held: List[Craft] = []

    def copy_from_office(self) -> None:
        self._held = self.office.list_craft()

    def held(self) -> List[Craft]:
        return [copy.copy(c) for c in self._held]

    def pencil_arrival(self, craft: Craft) -> None:
        incoming = copy.copy(craft)
        for i, existing in enumerate(self._held):
            if existing.id == incoming.id:
                self._held[i] = incoming
                return
        self._held.append(incoming)

    def pencil_lock_in(self, craft_id: str, chamber_id: str) -> None:
        for craft in self._held:
            if craft.id == craft_id:
                craft.chamber_id = chamber_id
                return

    def pencil_lock_out(self, craft_id: str, pound_id: str) -> None:
        for craft in self._held:
            if craft.id == craft_id:
                craft.chamber_id = None
                craft.pound_id = pound_id
                return

    def pencil_depart(self, craft_id: str) -> None:
        self._held = [c for c in self._held if c.id != craft_id]

    def on_board(self, craft_id: str) -> Optional[Craft]:
        for craft in self._held:
            if craft.id == craft_id:
                return copy.copy(craft)
        return None
