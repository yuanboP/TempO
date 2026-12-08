## Per-leaf markers on the bench

`Bindery` can already stamp a gathering as a whole (`spine_marker`) and its first
leaf (`title_marker`). Finishing has asked for the same identification on every
leaf, so that a sheet found loose on the floor can be traced back to the
gathering it was sewn into.

Add a method `leaf_markers(gathering)` to `Bindery` in `bindery/bindery.py`.

It returns a list of `(slug, marker)` pairs, one per leaf, in bound order.
`marker` is the leaf's marker exactly as the shop already defines it: the
gathering's seal blended with that leaf's slug -- the same string
`bindery.manifest.leaf_marker(gathering, leaf)` returns for that leaf.

Details:

- A gathering with no leaves gives an empty list.
- Once a leaf has been added to a gathering, the returned markers describe the
  gathering as it now stands.
- The rest of the bench keeps behaving as it does today, and the existing tests
  keep passing.
