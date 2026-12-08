Add `compose_peal_sheet(tower, order)` in `belfry/peal.py`.

A peal order carries a method name and a sequence of bell marks. The
function returns a `PealSheet` for that order against a tower that has
already been opened for practice.

Walk `order.marks` from first to last:

- If the tower has no bell with that mark, skip it.
- If the bell's clapper is not `"free"`, skip it.
- Otherwise append a `PealLine` carrying the bell's `mark`, `note`,
  `cwt`, and `clapper`.

If fewer than three lines remain, raise `PealError`.

The sheet's `method` is the order's method. The sheet's `tenor` is the
`mark` of the included line with the greatest `cwt`. When two included
lines share that hundredweight, use the one that appears later in
`order.marks`.

`PealSheet`, `PealLine`, `PealOrder`, and `PealError` already live in
`belfry.types`. Existing band and practice reports on the same tower
should keep behaving as they do today.
