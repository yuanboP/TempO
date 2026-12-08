"""Run-sheet planning helpers."""

from collections import defaultdict


def vat_loading(plant, sheet):
    """Total goods weight and mean shade depth booked onto each vat."""
    goods = defaultdict(float)
    depths = defaultdict(list)
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        goods[vat.vat_id] += entry["goods_kg"]
        depths[vat.vat_id].append(bath.depth(entry["goods_kg"]))
    rows = []
    for vat_id in sorted(goods):
        seen = depths[vat_id]
        rows.append(
            {
                "vat": vat_id,
                "goods_kg": round(goods[vat_id], 4),
                "lots": len(seen),
                "mean_depth": round(sum(seen) / len(seen), 4),
            }
        )
    return rows


def recipe_spread(plant, sheet):
    """Shallowest and deepest booking for each recipe on the sheet."""
    seen = defaultdict(list)
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        seen[recipe.code].append(bath.depth(entry["goods_kg"]))
    rows = []
    for code in sorted(seen):
        depths = seen[code]
        rows.append(
            {
                "recipe": code,
                "lots": len(depths),
                "shallowest": round(min(depths), 4),
                "deepest": round(max(depths), 4),
            }
        )
    return rows


def sheet_order(sheet):
    """The sheet sorted the way the floor runs it: light shades first."""
    return sorted(sheet, key=lambda entry: (entry["vat"], entry["goods_kg"]))
