## Ink coverage report

The estimating desk needs a per-sheet ink figure for a whole job.

Add `ink_coverage(job)` to `pressroom/reports.py`.

It returns one entry per sheet, in the order the sheets appear on the job:

    [{"sheet": "S000", "coverage": 0.9312}, {"sheet": "S001", "coverage": 1.4}, ...]

`coverage` is the makeready coverage of that sheet's cells under the press
profile named on the sheet (`sheet.profile`), i.e. the same number
`Makeready.coverage(sheet.cells)` reports for that profile. Keep whatever
rounding and ink-limit clamping the makeready already applies -- do not
recompute or re-round it yourself.

A job with no sheets returns `[]`. Sheets printed on different profiles may be
interleaved in any order on the job.
