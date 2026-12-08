from __future__ import annotations

from dyehouse.errors import UnknownShade
from dyehouse.types import Recipe


class Folio:
    def __init__(self, house_id: str, season: str, recipes: dict[str, Recipe]) -> None:
        self.house_id = house_id
        self.season = season
        self._recipes = dict(recipes)

    def recipe(self, shade: str) -> Recipe:
        rec = self._recipes.get(shade)
        if rec is None:
            raise UnknownShade(shade, self.house_id)
        return rec

    def known_shades(self) -> list[str]:
        return sorted(self._recipes)

    def __contains__(self, shade: str) -> bool:
        return shade in self._recipes

    def __len__(self) -> int:
        return len(self._recipes)
