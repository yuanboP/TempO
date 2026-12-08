from __future__ import annotations

import copy
from typing import Dict, Iterable, List, Optional

from belfry.types import Bell


def turn_folio(book: "ParishBook") -> None:
    book.folios += 1


class ParishBook:
    """The vestry's bound register of every bell in the tower."""

    def __init__(self, bells: Optional[Iterable[Bell]] = None) -> None:
        self._by_mark: Dict[str, Bell] = {}
        self.folios = 0
        if bells:
            for bell in bells:
                self._by_mark[bell.mark] = bell

    def put(self, bell: Bell) -> None:
        self._by_mark[bell.mark] = bell

    def marks(self) -> List[str]:
        return list(self._by_mark.keys())

    def list_register(self) -> List[Bell]:
        turn_folio(self)
        return [copy.deepcopy(b) for b in self._by_mark.values()]

    def fetch_bell(self, mark: str) -> Optional[Bell]:
        turn_folio(self)
        bell = self._by_mark.get(mark)
        return copy.deepcopy(bell) if bell is not None else None
