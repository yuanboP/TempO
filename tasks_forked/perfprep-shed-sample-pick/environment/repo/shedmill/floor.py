"""The weaving floor throws picks from drafts held in the vault."""

from __future__ import annotations

from shedmill.swatch import face_row
from shedmill.vault import DraftVault


class WeavingFloor:
    def __init__(self, vault: DraftVault) -> None:
        self.vault = vault
        self.cloth: list[dict] = []

    def throw(self, name: str, weft: str) -> dict:
        draft = self.vault.lookup(name)
        pick = len(self.cloth)
        row = face_row(draft, pick, weft)
        self.cloth.append(row)
        return row

    def weave(self, name: str, wefts: list[str]) -> list[dict]:
        return [self.throw(name, weft) for weft in wefts]

    def cut(self) -> list[dict]:
        piece = list(self.cloth)
        self.cloth.clear()
        return piece
