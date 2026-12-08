## Proof sheets

The proofing desk can format and total rows, but nothing in the package
produces them, so the front counter types the numbers in by hand before
every customer call.

Add `proof_sheet(panels)` to `stencilworks/proofs.py`.

It takes an iterable of `Panel` objects and returns a list of dicts, one per
panel, in the order the panels were handed over. Each dict has exactly these
keys:

- `label` -- the panel's label, written the way `label_for` writes it
- `marked` -- how many cells of the panel finish under vinyl, where a cell
  covered by several glyphs still counts as a single cell
- `ratio` -- that count as a fraction of the panel's cells, reported the way
  the rest of the shop reports coverage

`render_sheet` and `summarise` must take the result unchanged, and an empty
iterable gives an empty list. The package's existing tests keep passing.
