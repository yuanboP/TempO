## Shade ladder for a run sheet

The shift supervisor wants to see, before the sheet starts, how far each lot
will wander from the first lot that ran on the same bath.

Add one function to `dyehouse/planning.py`:

    shade_ladder(plant, sheet, tolerance=0.35)

`sheet` is a list of run-sheet entries in the order the floor will run them.
Each entry is a mapping with the keys `lot`, `recipe`, `vat` and `goods_kg`.

Return a list of dicts, one per entry, in sheet order, with these keys:

* `lot` — the entry's lot id, unchanged.
* `depth` — the shade depth the entry's bath gives that goods weight,
  rounded to 4 decimal places.
* `drift` — `depth` minus the `depth` of the **first** entry on the sheet
  that names the same recipe and the same vat, rounded to 4 decimal places.
  For that first entry itself this is `0.0`.
* `flagged` — `True` when `abs(drift)` is strictly greater than `tolerance`,
  otherwise `False`.

Notes on inputs:

* Recipe codes and vat ids arrive as the floor typed them, so `"navy"` and
  `"NAVY-114"` name the same recipe and must group together for `drift`.
* An entry naming a recipe or a vat the plant does not know must raise the
  same error the rest of the package raises for it.
* An empty sheet returns an empty list.
