## Segment totals

`tallyroom.reports` can already count answers, cross-tabulate two columns and rank
the most common ones. Analysts also want the money side of that: for a coded answer
column, the sum of a numeric column within each answer group.

Add `segment_totals(table, key_column, value_column)` to `tallyroom/reports.py`.

Behaviour:

- Rows are grouped by the canonical label of `key_column`, exactly the grouping the
  other reports in that module use, so `"Yes"`, `"yes "`, `"YES."` and any codebook
  alias for them all land in the same group.
- Return a list of `SegmentTotal(label, total, responses)` records. `label` is the
  canonical label, `total` is the sum of `value_column` over the rows of that group
  as a float, and `responses` is how many rows the group holds.
- Groups come back in the order their label is first seen reading the table from the
  top.
- A table with no rows gives back an empty list.
- `value_column` may hold ints or floats, and values may be negative.
