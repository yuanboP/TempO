"""Runs: an ordered sequence of picks the loom will beat."""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Pick:
    """One beat of the weft."""

    index: int
    draft_id: str
    step: int
    shuttle: str = "A"


@dataclass
class Run:
    run_id: str
    picks: List[Pick] = field(default_factory=list)
    base_tension: float = 12.5

    def draft_ids(self):
        """The drafts this run touches, first-seen order."""
        seen = []
        for pick in self.picks:
            if pick.draft_id not in seen:
                seen.append(pick.draft_id)
        return seen

    def picks_for(self, draft_id):
        return [p for p in self.picks if p.draft_id == draft_id]

    def __len__(self):
        return len(self.picks)
