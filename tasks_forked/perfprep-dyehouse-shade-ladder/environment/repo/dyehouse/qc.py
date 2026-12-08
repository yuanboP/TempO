"""Quality control checks run alongside production."""

from .baths import draw_bath


def strip_test(plant, code, vat_id, goods_kg):
    """Strip a swatch and report the depth it stripped back to."""
    bath = draw_bath(plant, code, vat_id)
    depth = bath.depth(goods_kg)
    return {
        "recipe": bath.recipe.code,
        "vat": bath.vat.vat_id,
        "stripped_depth": round(depth * 0.12, 4),
    }


def liquor_card(plant, code, vat_id):
    """The standing-liquor card the lab files with a strip test."""
    bath = draw_bath(plant, code, vat_id)
    return {
        "recipe": bath.recipe.code,
        "vat": bath.vat.vat_id,
        "strength": round(bath.standing.strength, 4),
        "ph": round(bath.standing.ph, 3),
    }
