## Add a shed report to `warproom/reports.py`

The shed foreman wants a single machine-readable view of a whole dressing list,
so the noticeboard printout and the weekly spreadsheet stop being maintained by
hand.

Add a function `shed_report(pieces)` to `warproom/reports.py`.

`pieces` is an iterable of `warproom.pieces.Piece`. Return a `list` of `dict`,
one entry per piece, **in the order the pieces were given**. Each entry has
exactly these keys:

| key           | value                                                        |
| ------------- | ------------------------------------------------------------ |
| `piece`       | the piece id (`str`)                                          |
| `model`       | the loom model the piece is dressed onto (`str`)              |
| `shafts`      | the shafts the threading touches, ascending, as a `list[int]` |
| `lift_groups` | the lift groups of those shafts, sorted, as a `list[str]`     |
| `warp_ends`   | the warp ends the piece needs (`int`)                         |
| `reed_dents`  | the reed dents the piece occupies (`int`)                     |
| `sheds`       | the number of distinct sheds in the treadling (`int`)         |
| `picks`       | the piece's pick count (`int`)                                |

Every value must agree with the dressing plan the rest of the package already
produces for that piece.

If a piece cannot be dressed onto its loom, let the existing `PlanningError`
propagate; do not swallow it and do not emit a partial row for that piece.

An empty `pieces` gives an empty list.

The existing tests must keep passing.
