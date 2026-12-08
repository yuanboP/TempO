## Provenance stamps for a whole volume

Conservation wants the tail margin of every leaf in a volume stamped, not just
the colophon line we already print per gathering.

Add `provenance_stamps(volume)` to `quarto/stamps.py`.

It returns a `list` of `Stamp`, one for every leaf of the volume, in the order
`Volume.leaves()` yields them (gathering id ascending, then fold order within
the gathering).

For each leaf the `Stamp` carries:

- `leaf_id` -- the leaf's own id
- `gathering_id` -- the id of the gathering the leaf belongs to
- `seal` -- the fold seal of that gathering
- `mark` -- `mark_for(leaf, seal)` for that same seal

A volume with three gatherings of four leaves therefore yields twelve stamps,
and the four stamps of one gathering all carry that gathering's seal.

Export `provenance_stamps` from `quarto/__init__.py` as well.
