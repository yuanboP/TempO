from __future__ import annotations

from dyehouse import archive
from dyehouse.types import Lot, Recipe, StrikeCard


def recipe_for(house_id: str, lot: Lot) -> Recipe:
    """Recipe the house uses for this lot's shade."""
    return archive.pull_folio(house_id).recipe(lot.shade)


def strike_card_for(lot: Lot, recipe: Recipe) -> StrikeCard:
    if recipe.klass == "reactive":
        aftertreat = "soap"
    elif recipe.klass == "mordant":
        aftertreat = "afterchrome"
    else:
        aftertreat = "rinse"
    return StrikeCard(
        lot_ref=lot.ref,
        shade=lot.shade,
        dyestuff=recipe.dyestuff,
        mordant=recipe.mordant,
        liquor_l=lot.weight_kg * recipe.liquor_ratio,
        hold_minutes=recipe.hold_minutes,
        temp_c=recipe.temp_c,
        aftertreat=aftertreat,
    )


def preview_lot(house_id: str, lot: Lot) -> str:
    recipe = recipe_for(house_id, lot)
    return f"{lot.ref}: {recipe.dyestuff} @ {recipe.temp_c}C for {recipe.hold_minutes}m"


def write_strike_cards(house_id: str, lots: list[Lot]) -> list[StrikeCard]:
    """Issue a strike card for every lot in the list, in list order."""
    raise NotImplementedError("write_strike_cards")
