## Report the drift a hold leaves on its shelf

A long hold does not leave a shelf where the program says it does: the shelf
trails the elements around it, and the longer the hold runs the further behind
it ends up. Operators reading a finished summary want that trailing figure next
to the hold that produced it.

Add a `hold_drift` key to every row `kilnplan.report.summarize()` returns.

* `hold_drift` is the segment's `hold_minutes` multiplied by the lag the kiln
  profile shows at the shelf that segment targets (`segment.shelf`), rounded to
  3 decimal places.
* The lag of a shelf is the value the profile's thermal response reports for it
  -- the same quantity `preview_rows()` folds into its `settle` column.
* Every existing key in the row keeps its current name and value, and
  `summarize()` keeps its current signature and its one-row-per-segment shape.
* `total_hold()` and `hottest()` are unchanged.

Rows come out in schedule order, as they do today.
