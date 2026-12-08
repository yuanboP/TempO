## Bin provenance sheet

Weighbridge staff can already pull a single lot out of a bin with
`granary.provenance.find_lot`. Grain buyers now ask for the whole bin at once: one
row per lot, so a bin can be handed over as a sheet rather than lot by lot.

Add `bin_sheet(store, bin_id, grower=None)` to `granary/provenance.py`.

* It returns one row per lot currently in the bin, in deposit order.
* Each row has exactly the shape `find_lot` returns: the keys `lot`, `grower`,
  `silo`, `bin`, `kilos`, `seal`, with the same values `find_lot` would give for
  that lot.
* When `grower` is given, only that grower's lots appear. The remaining rows keep
  their deposit order.
* A bin with no lots gives `[]`.
* An unknown `bin_id` raises `KeyError`, the same as everywhere else in the package.
* A sheet taken after a deposit or a withdrawal reflects the bin as it stands then.

Leave the existing tests passing.
