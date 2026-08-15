Add hit testing to the pointer module.

`src/pointer.mjs` can already say which row a y coordinate falls in and whether a
coordinate is inside the grid at all. Add a function

    cellAt(grid, x, y)

which maps a pixel coordinate to the cell under it and returns `{ column, row }`
with zero-based indices, or `null` when the coordinate is outside the grid.

Columns sit side by side in order, each as wide as `Column.width()` reports, the
first starting at zero. A coordinate belongs to the column whose span contains it,
so a pixel exactly where one column ends belongs to the next one. Row `r` covers `y`
from `r * ROW_HEIGHT` up to but not including `(r + 1) * ROW_HEIGHT`. A negative
coordinate, an `x` at or past the total width, or a `y` at or past the grid height
returns `null`. A grid with no columns or no rows returns `null` for every
coordinate.

Export `cellAt` from the package entry point. Keep the existing functions unchanged
and the existing tests passing.
