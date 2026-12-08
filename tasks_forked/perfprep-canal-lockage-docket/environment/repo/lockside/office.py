"""Navigation office catalogue of craft on the waterway."""

import copy
from typing import List, Optional

from lockside.models import Craft


class Office:
    """Registered craft as held in the navigation office ledger."""

    def __init__(self) -> None:
        self._craft = {}

    def record(self, craft: Craft) -> None:
        self._craft[craft.id] = copy.copy(craft)

    def withdraw(self, craft_id: str) -> None:
        self._craft.pop(craft_id, None)

    def list_craft(self, pound_id: Optional[str] = None) -> List[Craft]:
        """Return craft in the office ledger, optionally limited to one pound."""
        rows = list(self._craft.values())
        if pound_id is not None:
            rows = [c for c in rows if c.pound_id == pound_id]
        rows.sort(key=lambda c: (c.pound_id, c.id))
        return [copy.copy(c) for c in rows]

    def by_id(self, craft_id: str) -> Optional[Craft]:
        row = self._craft.get(craft_id)
        return copy.copy(row) if row is not None else None
