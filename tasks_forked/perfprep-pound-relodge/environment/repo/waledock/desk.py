from typing import Dict, Tuple

from waledock import binding
from waledock.circulars import Circular
from waledock.clearance import score_craft
from waledock.ledger import PassageLedger
from waledock.types import Craft, PassageScore, Refused, UnknownCraft


class LockDesk:
    """A keeper's desk opened against one week's circular."""

    def __init__(self, circular: Circular) -> None:
        self.circular = circular
        self.book = binding.bind_circular(circular)
        self.ledger = PassageLedger()
        self._away: Dict[str, Craft] = {}
        self._admitted: Dict[str, Craft] = {}

    def assess(self, craft: Craft) -> PassageScore:
        return score_craft(craft, self.book)

    def admit(self, craft: Craft) -> PassageScore:
        score = score_craft(craft, self.book)
        if not score.clears:
            raise Refused(craft.id)
        self._admitted[craft.id] = craft
        self._away.pop(craft.id, None)
        self.ledger.note_admit(craft, score)
        return score

    def turn_away(self, craft: Craft, reason: str = "") -> PassageScore:
        score = score_craft(craft, self.book)
        self._away[craft.id] = craft
        self._admitted.pop(craft.id, None)
        self.ledger.note_away(craft, score, reason)
        return score

    def write_passage(self, craft: Craft) -> PassageScore:
        score = score_craft(craft, self.book)
        self.ledger.note_passage(craft, score)
        return score

    def chamber_fit(self, craft: Craft) -> bool:
        return craft.beam <= self.book.chamber_beam

    def headroom_for(self, craft: Craft) -> float:
        return score_craft(craft, self.book).headroom

    def sill_for(self, pound_id: str) -> float:
        return self.book.post(pound_id).water

    def away_craft(self, craft_id: str) -> Craft:
        try:
            return self._away[craft_id]
        except KeyError:
            raise UnknownCraft(craft_id)

    def away_ids(self) -> Tuple[str, ...]:
        return tuple(self._away)

    def admitted_ids(self) -> Tuple[str, ...]:
        return tuple(self._admitted)
