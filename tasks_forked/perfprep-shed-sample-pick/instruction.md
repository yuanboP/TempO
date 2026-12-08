## Sample-board picks from an uncatalogued recipe

The mill office wants the sample board to show the cloth face for a
draft a weaver is still editing, before the vault has a name for it.

Add a function `sample_pick(source, pick, weft)` in `shedmill/swatch.py`.

* `source` is recipe text in the form `parse_draft` already accepts.
* `pick` is a 0-based pick index. It wraps through the treadling repeat
  the same way `face_row` does.
* `weft` is the weft yarn name thrown on that pick.

Return the same dict `face_row` returns for that pick: keys `pick`,
`weft`, `treadle`, and `face`. The `face` value is a list of visible
colour names, one per warp end (warp colour when that end's shaft is
lifted, otherwise the weft).

A recipe the vault has never held must still return that dict. The
result must match cataloguing the recipe under any name and then calling
`face_row` on the vault entry, including pick indices past the
treadling repeat. Malformed recipes raise the same `DraftError` that
`parse_draft` raises.
