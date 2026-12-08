## Per-interval certification

`Certifier.certify(batch)` returns one verdict for the whole batch. The review desk
now wants to see *where* a batch went wrong, interval by interval.

Add a method `certify_intervals(batch)` to `Certifier` in `assay/certification.py`.

It returns a `list` of `Verdict` objects, one per entry of `batch.intervals`, in the
order the intervals appear.

Intervals in a batch are not all assayed the same way. The method for an interval is
`interval.method` when it is set, otherwise `batch.default_method`. Each interval's
verdict must be decided against the grade envelope for *that* method, so two
intervals of the same batch logged under different methods are judged against
different envelopes. Method spellings are folded the same way the rest of the package
folds them (`"FA"` and `"fire_assay"` name the same envelope).

For every interval, the returned `Verdict` carries:

* `subject` -- the interval id
* `status` -- `"certified"` when the envelope accepts the interval's grade at the
  interval midpoint depth, otherwise `"rejected"`
* `detail` -- the canonical method name, then `" @ "`, then the midpoint depth
  formatted to two decimal places, e.g. `"icp_oes @ 41.25"`

An empty batch raises `EmptyBatch`, as `certify` does. The behaviour of `certify` and
of every other module is unchanged.
