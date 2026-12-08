"""The plant object the floor terminals talk to."""

from .baths import BathPool


class Plant:
    """A dyehouse: a recipe book, a vat floor and the baths standing on it."""

    def __init__(self, book, floor, pool=None):
        self.book = book
        self.floor = floor
        self.pool = pool if pool is not None else BathPool()

    def dye_lot(self, code, vat_id, goods_kg, minutes=45):
        """Book one lot onto a vat and report what it will come out like."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        return {
            "recipe": recipe.code,
            "vat": vat.vat_id,
            "goods_kg": goods_kg,
            "depth": round(bath.depth(goods_kg), 4),
            "exhaustion": round(bath.exhaustion(minutes), 4),
        }

    def shade_match(self, code, vat_id, target_depth):
        """Goods weight that lands closest to ``target_depth`` on this vat."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        best = None
        for tenths in range(1, int(vat.capacity_kg * 10) + 1):
            goods = tenths / 10.0
            gap = abs(bath.depth(goods) - target_depth)
            if best is None or gap < best[0]:
                best = (gap, goods)
        return {"recipe": recipe.code, "vat": vat.vat_id, "goods_kg": best[1]}

    def redye(self, code, vat_id, goods_kg, shortfall):
        """Top-up shot for a lot that came out short of shade."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        base = bath.depth(goods_kg)
        if base <= 0:
            return {"recipe": recipe.code, "vat": vat.vat_id, "shot_gpl": 0.0}
        shot = recipe.load * shortfall / base
        return {
            "recipe": recipe.code,
            "vat": vat.vat_id,
            "shot_gpl": round(shot, 4),
        }

    def vats_for(self, code, goods_kg):
        """Vats that will take ``goods_kg`` of a lot on ``code``."""
        self.book.normalise(code)
        return [vat.vat_id for vat in self.floor.fitting(goods_kg)]
