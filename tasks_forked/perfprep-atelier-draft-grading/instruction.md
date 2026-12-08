## Grade a block drafted for one order

A cutter often drafts a block for a single order and never adds it to the house
catalogue. `atelier.grading` can only produce a sheet for a block that is already
in the register, so today a one-off draft has to be given a name before anyone in
the cutting room can see it.

Add `grade_draft` to `atelier/grading.py`:

```python
grade_draft(spec, sizes=None, ease=None)
```

* `spec` is a block spec in the shape `blocks.register` accepts.
* The result is what `grade_run` returns for an equivalent registered block: a
  list of `{"size": ..., "points": {...}}` rows in run order.
* `sizes` picks out a subset of the run and keeps the order it is given in.
* `ease` stands in for the spec's own ease when it is not `None`; the spec passed
  by the caller is not modified.
* Asking for a size the spec does not carry raises `blocks.BlockError`.

The existing tests must keep passing.
