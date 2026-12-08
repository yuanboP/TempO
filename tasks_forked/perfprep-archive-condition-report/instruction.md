# Condition report for a worksheet

The conservation lab works off a worksheet: a list of references a technician
has pulled together by hand. Worksheets come in out of order, sometimes with
the same reference written twice, and sometimes with a reference that belongs
to another vault entirely.

Add `condition_report(catalog, refs)` to `stacks/report.py`, along with the
two records it returns.

`ConditionRow` -- a frozen dataclass with these fields, in this order:

- `ref` -- the reference
- `collection` -- the collection the finding aid files it under
- `emulsion` -- the emulsion the exposure was struck on
- `density` -- its measured density
- `grade` -- see below

`ConditionReport` -- a frozen dataclass with these fields, in this order:

- `rows` -- a tuple of `ConditionRow`
- `flagged` -- how many rows carry a grade other than `"sound"`
- `collections` -- a tuple of the distinct collections appearing in `rows`,
  in alphabetical order

The grade is read off the density:

| density | grade |
| --- | --- |
| `>= 0.85` | `"sound"` |
| `>= 0.60` and `< 0.85` | `"watch"` |
| `< 0.60` | `"fading"` |

Rules:

- A reference the catalogue does not hold is simply left off the report. It is
  not an error, and the rest of the worksheet is still reported.
- A reference written more than once on the worksheet gets one row.
- Rows come back ordered by density ascending, ties broken by reference
  ascending.
- An empty worksheet gives an empty report: no rows, `flagged` of `0`, and
  `collections` of `()`.

Also add `condition_lines(report)`, which renders a report as plain text the
way `shelf_lines` renders a shelf report: a summary line, then one indented
line per row.
