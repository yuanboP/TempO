from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from waledock.types import Craft, PassageScore


@dataclass(frozen=True)
class LedgerEntry:
    kind: str
    craft_id: str
    pound_id: str
    clears: bool
    draft: float
    note: str = ""


class PassageLedger:
    def __init__(self) -> None:
        self._entries: List[LedgerEntry] = []

    def note_admit(self, craft: Craft, score: PassageScore) -> LedgerEntry:
        entry = LedgerEntry(
            kind="admit",
            craft_id=craft.id,
            pound_id=score.pound_id,
            clears=score.clears,
            draft=score.draft,
        )
        self._entries.append(entry)
        return entry

    def note_away(self, craft: Craft, score: PassageScore, reason: str = "") -> LedgerEntry:
        entry = LedgerEntry(
            kind="away",
            craft_id=craft.id,
            pound_id=score.pound_id,
            clears=score.clears,
            draft=score.draft,
            note=reason,
        )
        self._entries.append(entry)
        return entry

    def note_passage(self, craft: Craft, score: PassageScore) -> LedgerEntry:
        entry = LedgerEntry(
            kind="passage",
            craft_id=craft.id,
            pound_id=score.pound_id,
            clears=score.clears,
            draft=score.draft,
        )
        self._entries.append(entry)
        return entry

    def entries(self) -> Tuple[LedgerEntry, ...]:
        return tuple(self._entries)

    def last_for(self, craft_id: str) -> Optional[LedgerEntry]:
        for entry in reversed(self._entries):
            if entry.craft_id == craft_id:
                return entry
        return None

    def of_kind(self, kind: str) -> Tuple[LedgerEntry, ...]:
        return tuple(entry for entry in self._entries if entry.kind == kind)
