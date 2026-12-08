## Proof renders that leave panels out

Proof operators want to check a sheet with some of its panels taken off: a crest
that is already bolted to the wall does not need to appear on the proof sent back
for the body copy.

Add `proof_sign(sheet_name, values, hide=())` to `signworks/proof.py`.

It renders the sheet named `sheet_name` against `values` the way `render_sign`
does, except that every panel whose name appears in `hide` is left out of the
result.

- `hide` is any iterable of panel names; the default `()` renders the whole sheet.
- The panels that remain keep their catalog order, and each one renders exactly
  as `render_sign` renders it.
- Naming the same panel twice in `hide` is not an error.
- Hiding every panel of a sheet returns `""`.
- A name in `hide` that the sheet does not define raises `UnknownPanel(name)`.
- An unknown `sheet_name` raises `UnknownSheet`, and a row that omits a slot the
  sheet needs raises `MissingSlot`, both the way `render_sign` does them.
- A sheet re-filed through `catalog.file_sheet` proofs from its new source.

The package's existing tests must keep passing.
