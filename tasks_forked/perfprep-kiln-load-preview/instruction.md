## Load preview for the kiln room board

Before anyone closes a chamber door, the studio wants the board outside it to
show what the firing is going to do to each piece in the load.

Add `preview_load(kiln, ware_list)` to `kilnworks/loads.py`. It returns a
`LoadPreview` with:

- `kiln_id` -- the chamber's id.
- `entries` -- a tuple of `LoadEntry(tag, peak_c, soak_minutes, risk)`, one per
  piece, in the order the pieces were handed in.
- `total_soak_minutes` -- the sum of every entry's `soak_minutes`.
- `hottest_tag` -- the tag of the entry with the highest `peak_c`. On a tie the
  earliest piece in input order wins. `None` when the load is empty.
- `at_risk` -- a tuple of the tags whose `risk` is anything other than `"ok"`,
  in input order.

Every entry's `peak_c`, `soak_minutes` and `risk` must be the values the chamber
would actually run for that piece -- the same ones the rest of the package
reports for it.

`LoadEntry` and `LoadPreview` are new frozen dataclasses in `kilnworks/loads.py`.
An empty `ware_list` gives no entries, a total of `0`, a `hottest_tag` of `None`
and an empty `at_risk`.

The package's existing tests must keep passing.
