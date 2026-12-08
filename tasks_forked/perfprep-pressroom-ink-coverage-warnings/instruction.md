## Ink coverage warnings on the run plan

`plan_run(job)` returns a plan with one entry per form. Pressroom wants the plan
to flag the ink units that will lay down more ink than the plate set allows, so
the operator can pull a form before it goes on press.

Add to every form entry a key `ink_warnings`: a list of strings, one per ink unit
that lands over its limit, with the units checked in plate-set order.

For an ink unit `u` on form `f`:

- the raw density is `f.densities.get(u, 0.0)`
- the inked value is what the plate set's `apply_gain(u, raw)` reports
- the limit is the plate set's `coverage_limit[u]`, except that a unit whose
  screen ruling in `job.separations` is 200 or more is held to
  `round(limit * 0.9, 6)` instead
- the unit is flagged when the inked value is strictly greater than that limit

Each warning string reads exactly:

    "form {form index}: {unit} {inked:.3f} > {limit:.3f}"

so form 3's magenta unit at an inked value of 0.912 against a limit of 0.734
gives `"form 3: M 0.912 > 0.734"`.

Also add a top-level `warning_count` key to the plan holding the total number of
warnings across all forms.

Everything the plan already returns must keep its current shape and values.
