## Per-reading flags on a run

`Run` in `bench/runs.py` reports whole-run views -- `levels()`, `peak()`, `floor()`,
`span()` and `drift_mean()`. A bench operator reading a run sheet still cannot see
*which* readings left the profile's limits, only that the span looks wide.

Add a `flags()` method to `Run`.

**Behaviour**

- `run.flags()` returns a list of `bench.verdicts.Verdict` values.
- One entry per reading whose band is not `"nominal"`, in reading order.
- Readings inside the profile limits are not included.
- A run whose readings are all nominal returns `[]`.
- Each returned `Verdict` must equal the verdict that `bench.verdicts.assess`
  reports for the same profile and the same raw reading -- identical `raw`,
  `level`, `band`, `drift` and `code`.

Nothing else about `Run` changes, and the existing tests must still pass.
