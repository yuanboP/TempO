## Floating selvedges in the cloth render

`loomworks.weave.weave_cloth(draft)` renders a draft as cloth: one row per pick,
each row a tuple of booleans across the warp, `True` where that warp end rides
above the weft.

Weavers on a floor loom often hang two extra warp ends off the back beam, one at
each edge, that are not heddled into the pattern shafts. These *floating
selvedges* are raised by hand on alternate picks so the shuttle catches the edge
of the cloth cleanly.

### What to add

Add `weave_selvedged(draft)` to `loomworks/weave.py`.

It returns one row per pick, in weaving order. Each row covers the warp of
`draft` with one floating selvedge end added at each edge:

- the first entry of the row is the left selvedge end,
- the last entry is the right selvedge end,
- the entries between them are the draft's own warp ends, in their existing
  order and with their existing state.

Both selvedge ends are raised together on picks with an even index (0, 2, 4, ...)
and stay down on picks with an odd index.

For every pick, the interior of the returned row is equal to the corresponding
row of `weave_cloth(draft)`.

`Draft.with_floating_selvedge(lifted)` returns a draft that carries the two extra
edge ends, either raised or down.
