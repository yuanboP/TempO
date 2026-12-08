## Run a whole worklist

`assaykit.worklist` can describe a worklist (`worklist_stats`) and read its
leading entry (`spot_check`), but there is no way to take a worklist all the
way through a profile and get something the day sheet can use.

Add to `assaykit/worklist.py`:

**`WorklistReport`** -- a frozen dataclass with four fields, in this order:

- `profile` -- the profile name the worklist was run against
- `readings` -- a tuple of `Reading`, one per worklist entry, in worklist order
- `flagged` -- a tuple of the sample ids whose reading carried a flag other
  than `"ok"`, sorted lexicographically
- `mean_concentration` -- the mean concentration of the readings flagged
  `"ok"`, rounded to 4 decimal places; `0.0` when there are none

**`run_worklist(rows, profile)`** -- normalise `rows` the way the rest of the
module does (same ordering and same duplicate handling as `parse_worklist`,
and the same errors for unusable rows), read every resulting entry against
`profile`, and return the matching `WorklistReport`.

An empty worklist yields a report with no readings, no flagged ids, and a
mean concentration of `0.0`.

Export both names from `assaykit/__init__.py`.
