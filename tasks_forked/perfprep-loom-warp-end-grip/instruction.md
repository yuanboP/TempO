## Warp end grip

`loomworks/coverage.py` reports how a draft loads the shafts and treadles of a
loom. Add one more report to that module, this one about a single warp end.

    end_grip(draft, end) -> dict

For the warp end at index `end`, return a dict with exactly these keys:

- `"end"` -- the index that was asked for.
- `"shaft"` -- the shaft carrying that end.
- `"up"` -- the number of picks on which the end lies over the weft.
- `"longest_float"` -- the length of the longest run of consecutive picks on
  which the end lies over the weft, or `0` if it never does. Runs carry on past
  the last pick into the first, the way the draft repeats up the cloth, so an
  end lying over the weft on the last two picks and on the first pick has a run
  of three.
- `"changes"` -- the number of times the end swaps between over and under as the
  cloth repeats, counting the swap between the last pick and the first. An end
  lying over the weft on every pick, or under it on every pick, has `0`.

Raise `DraftError` when `end` is not a warp end of the draft.

The floats reported here have to agree with the ones `float_report` already
reports for the same cloth.
