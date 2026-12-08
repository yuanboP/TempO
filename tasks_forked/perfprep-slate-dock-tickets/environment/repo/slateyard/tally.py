from __future__ import annotations

from typing import Dict, List, Optional

from slateyard.models import Bargain, Sett
from slateyard.wharf import WharfNote, issue_wharf_note


class YardBook:
    def __init__(self) -> None:
        self._setts: Dict[str, Sett] = {}
        self._bargains: List[Bargain] = []

    def register_sett(self, sett: Sett) -> None:
        self._setts[sett.sett_id] = sett

    def post_bargain(self, bargain: Bargain) -> WharfNote:
        if bargain.sett_id not in self._setts:
            raise KeyError(f"unknown sett {bargain.sett_id}")
        self._bargains.append(bargain)
        return issue_wharf_note(bargain)

    def bargains_for(self, sett_id: str) -> List[Bargain]:
        return [b for b in self._bargains if b.sett_id == sett_id]

    def lookup(self, sett_id: str, bargain_no: int) -> Optional[Bargain]:
        for bargain in self._bargains:
            if bargain.sett_id == sett_id and bargain.bargain_no == bargain_no:
                return bargain
        return None

    def posted_stamps(self) -> List[str]:
        return [b.stamp for b in self._bargains]
