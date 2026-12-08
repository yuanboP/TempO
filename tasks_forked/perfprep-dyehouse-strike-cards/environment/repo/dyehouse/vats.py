from __future__ import annotations

from dyehouse.types import Lot, Recipe, VatLoad


def liquor_for(lot: Lot, recipe: Recipe) -> float:
    return lot.weight_kg * recipe.liquor_ratio


def pack_vats(
    lots: list[Lot],
    recipes: list[Recipe],
    vat_capacity_l: float,
) -> list[VatLoad]:
    """Pack lots into vats. A vat holds one klass; liquor must fit."""
    if len(lots) != len(recipes):
        raise ValueError("lots and recipes must align")
    loads: list[VatLoad] = []
    bucket_refs: list[str] = []
    bucket_liquor = 0.0
    bucket_klass: str | None = None

    def flush() -> None:
        nonlocal bucket_refs, bucket_liquor, bucket_klass
        if bucket_klass is None or not bucket_refs:
            return
        loads.append(
            VatLoad(
                vat_no=len(loads) + 1,
                klass=bucket_klass,
                lot_refs=tuple(bucket_refs),
                liquor_l=bucket_liquor,
            )
        )
        bucket_refs = []
        bucket_liquor = 0.0
        bucket_klass = None

    for lot, recipe in zip(lots, recipes):
        need = liquor_for(lot, recipe)
        if need > vat_capacity_l:
            raise ValueError(f"{lot.ref} liquor {need} exceeds vat {vat_capacity_l}")
        klass_break = bucket_klass is not None and recipe.klass != bucket_klass
        full = bucket_liquor + need > vat_capacity_l
        if klass_break or full:
            flush()
        if bucket_klass is None:
            bucket_klass = recipe.klass
        bucket_refs.append(lot.ref)
        bucket_liquor += need
    flush()
    return loads
