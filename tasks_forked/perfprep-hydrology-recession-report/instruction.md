## Recession report

`stagewatch.recession` already has the arithmetic for a falling limb, but nothing
that turns a set of gauges into a report. Add one.

Add `recession_report(archive, gauge_ids, window)` to `stagewatch/recession.py`.

Behaviour:

- Returns a `dict` keyed by gauge id. Repeated ids in `gauge_ids` produce a single
  entry, and the keys follow the order in which each id first appears.
- Each value is a `dict` with exactly these keys:
  - `"constant"` -- `recession_constant` of the gauge's stage values in `window`
  - `"baseflow_index"` -- `baseflow_index` of those same values
  - `"receding"` -- `is_receding` of those same values
  - `"span"` -- the number of samples inside `window`, as an `int`
- A gauge id the backend does not know about lets the backend's `KeyError`
  propagate out of `recession_report` unchanged.
- An empty `gauge_ids` gives an empty dict.

Export `recession_report` from the `stagewatch` package alongside the other
recession helpers, and keep it working with the same `Archive` the crest and
floodmap reports are given.
