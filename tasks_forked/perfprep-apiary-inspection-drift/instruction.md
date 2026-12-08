# Inspection drift

The yard book already has `render_drift()` in `apiary/report.py`, and
`DriftEntry` is already defined in `apiary/frames.py`, but nothing in the
package produces the entries yet. They are still written out by hand.

Add `inspection_drift(previous, incoming)` to `apiary/reconcile.py` and export
it from `apiary/__init__.py`.

`previous` and `incoming` are lists of `Frame`. Return a list of `DriftEntry`,
one per frame in `incoming`, in the order `incoming` is written -- not in slot
order.

For each frame in `incoming`:

- `tag` is the frame's tag.
- `to_slot` is the slot the frame is in on the new sheet.
- `from_slot` is the slot the same tag occupied on the previous sheet, or
  `None` if that tag is not on the previous sheet at all.
- `comb_changed` is `True` when the tag was on the previous sheet and the comb
  kind recorded then differs from the comb kind recorded now. When the tag is
  new it is `False`.

If a tag is written more than once on the previous sheet, the entry standing in
the lowest slot is the one that counts -- the same reading the rest of the
package takes.

`inspection_drift(previous, [])` is `[]`, and with an empty `previous` every
entry has `from_slot` of `None`.

Feeding the result straight into `render_drift()` must produce the yard-book
lines, e.g. `A3 2 -> 1`, `A2 1 -> 2 (comb)`, `B7 new at 3`, `A1 held 0`.
