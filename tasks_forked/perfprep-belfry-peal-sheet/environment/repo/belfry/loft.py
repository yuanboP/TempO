from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from belfry.types import Bell


class LoftCard:
    """The ringing loft's working card of the tower's bells."""

    def __init__(self) -> None:
        self._by_mark: Dict[str, Bell] = {}

    def replace(self, bells: Iterable[Bell]) -> None:
        self._by_mark = {bell.mark: bell for bell in bells}

    def put(self, bell: Bell) -> None:
        self._by_mark[bell.mark] = bell

    def drop(self, mark: str) -> None:
        self._by_mark.pop(mark, None)

    def all(self) -> List[Bell]:
        return list(self._by_mark.values())

    def bell(self, mark: str) -> Optional[Bell]:
        return self._by_mark.get(mark)

    def has(self, mark: str) -> bool:
        return mark in self._by_mark

    def in_ring(self, ring: str) -> List[Bell]:
        return [bell for bell in self._by_mark.values() if bell.ring == ring]

    def by_mark(self) -> Dict[str, Bell]:
        return dict(self._by_mark)

    def notes(self) -> List[str]:
        return [bell.note for bell in self._by_mark.values()]
