"""Grade book: bind recipes when they are entered, cook lots against the book."""

from __future__ import annotations

from typing import Iterable, Mapping

from furnish.exceptions import UnknownGrade
from furnish.lots import ChipLot, CookResult
from furnish.sheets import apply_sheet, compile_sheet, cook_from_text


class Kitchen:
    def __init__(self) -> None:
        self._book: dict[str, object] = {}

    def register_grade(self, name: str, recipe_text: str) -> None:
        sheet = compile_sheet(recipe_text)
        self._book[name] = sheet

    def replace_grade(self, name: str, recipe_text: str) -> None:
        if name not in self._book:
            raise UnknownGrade(name)
        sheet = compile_sheet(recipe_text)
        self._book[name] = sheet

    def drop_grade(self, name: str) -> None:
        if name not in self._book:
            raise UnknownGrade(name)
        del self._book[name]

    def grades(self) -> tuple[str, ...]:
        return tuple(sorted(self._book))

    def cook_lot(self, name: str, lot: ChipLot) -> CookResult:
        sheet = self._lookup(name)
        return apply_sheet(sheet, lot)

    def recook_bin(self, name: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        sheet = self._lookup(name)
        cooked: list[CookResult] = []
        for lot in lots:
            cooked.append(apply_sheet(sheet, lot))
        return cooked

    def lab_tray(self, recipe_text: str, lot: ChipLot) -> CookResult:
        return cook_from_text(recipe_text, lot)

    def trial_cook(self, recipe_text: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        raise NotImplementedError("trial_cook")

    def snapshot(self) -> Mapping[str, object]:
        return dict(self._book)

    def _lookup(self, name: str):
        try:
            return self._book[name]
        except KeyError as exc:
            raise UnknownGrade(name) from exc
