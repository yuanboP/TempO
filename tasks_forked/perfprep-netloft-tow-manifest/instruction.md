# Tow manifest

The dispatch desk needs a tow manifest for a vessel leaving the loft.

Add `tow_manifest(board, rack_ids)` to `netloft.clerk`.

`board` is a `LoftBoard`. `rack_ids` is an ordered sequence of rack id strings.

Return a list of slip dicts, one for each id that exists on the board, in the same order as `rack_ids`. Skip ids the board does not know. If an id appears more than once, emit one slip per occurrence.

Each slip dict has exactly these keys:

- `rack_id` (str)
- `mesh_mm` (int)
- `twine` (str)
- `holes` (int)
- `ready_to_tow` (bool) — true only when `holes` is at or below that rack's `tow_hole_limit` and the rack is tar-cured

An empty `rack_ids` argument returns an empty list.
