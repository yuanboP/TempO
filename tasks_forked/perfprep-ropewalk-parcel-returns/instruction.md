## Parcel returned yarns

Ship chandlers send coils back to the walk when the serving has worn
through. Each returned yarn must be parceled with a named canvas grade
and then laid, producing a ticket the chandler files against the coil.

Add `parcel_returns(yarns, canvas, lay="right")` to `hawser.returns`.

- `yarns` is a sequence of `hawser.types.Yarn`.
- `canvas` is a grade accepted by `hawser.canvas.check_grade`.
- `lay` is one of `right`, `left`, or `cable`.
- Return a list of `hawser.types.Ticket`, one per input yarn, in the
  same order.
- Each ticket's `tag` and `fibre` match the source yarn, `wrap` equals
  `canvas`, and `lay` equals the given `lay`.
- Each ticket has a non-empty `hawser_id`.
- Do not mutate the input `Yarn` values; a source yarn's `wrap` stays
  as the caller supplied it.
- `parcel_returns([], canvas)` returns `[]`.
- Unknown canvas grades and unknown lays raise `ValueError`, matching
  the rest of the package.
- A one-yarn call must agree with `hawser.single.parcel_one` on `tag`,
  `fibre`, `wrap`, and `lay`. The `hawser_id` may differ.
- `ReturnBin` and the desk helpers (`take_in_coil`, `splice_remnants`,
  `proof_sample`) keep their current behaviour.
