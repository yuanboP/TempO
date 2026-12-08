## Drift report for a batch

`assay/reports.py` already produces per-batch tables (`intensity_table`,
`saturation_flags`, `window_totals`). The bench operators want one more: a table
that puts each specimen's reading next to the nominal value written on its
sample sheet, so a batch that has wandered away from the standards is visible at
a glance.

Add to `assay/reports.py`:

```python
def drift_report(batch, tolerance=0.05, bank=None):
    ...
```

It returns a list with one dict per specimen in `batch.specimens`, in the same
order, with these keys:

- `ident` - the specimen's identifier
- `window` - the window label, spelled the way `intensity_table` spells it
- `observed` - the specimen's absorbance
- `nominal` - the specimen's `nominal` field
- `drift` - `observed - nominal`, rounded to 4 decimal places
- `flagged` - `True` when `abs(drift)` is strictly greater than `tolerance`

`bank` defaults to the module-level default bank, exactly as the other report
functions treat it.
