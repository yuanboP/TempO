"""Named catalogue of drafts ready for the floor."""

from __future__ import annotations

from shedmill.draft import Draft, parse_draft
from shedmill.errors import DraftError, UnknownDraftError


class DraftVault:
    """Holds drafts the mill has accepted, keyed by the name on the ticket."""

    def __init__(self) -> None:
        self._named: dict[str, Draft] = {}

    def catalog(self, name: str, source: str) -> Draft:
        if not name or not str(name).strip():
            raise DraftError("draft name is empty")
        key = str(name).strip()
        held = self._named.get(key)
        if held is not None:
            return held
        draft = parse_draft(source)
        self._named[key] = draft
        return draft

    def lookup(self, name: str) -> Draft:
        try:
            return self._named[name]
        except KeyError:
            raise UnknownDraftError(name) from None

    def names(self) -> tuple[str, ...]:
        return tuple(self._named)

    def drop(self, name: str) -> None:
        self._named.pop(name, None)
