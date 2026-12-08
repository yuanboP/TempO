# Audit a manifest as a single document

The gate office can grade parcels, count outcomes per grade and pull the
heaviest hold off a load, but there is nothing that hands back one summary of
an arriving manifest. The weighbridge clerks want that summary so they can
sign a load off without opening five separate screens.

Add `audit_manifest(manifest)` to `assay/screening.py`.

It takes an `assay.models.Manifest` and returns a plain dict with exactly
these keys:

- `"reference"` -- the manifest's own reference string.
- `"entries"` -- a list of `Verdict` records, one per parcel, in the same
  order the parcels appear on the manifest. Each verdict must be what that
  parcel's grade rulebook says about it, exactly as the existing screening
  operations report it.
- `"holds"` -- how many entries came back with status `"hold"`.
- `"cleared"` -- how many entries came back with status `"clear"`.
- `"top_flag"` -- the flag code raised by the most entries. A flag counts once
  per verdict that carries it. If two codes are level, take the one that sorts
  first alphabetically. If no entry raised a flag, this is `None`.

An empty manifest audits to an empty entry list, zero holds, zero cleared and
a `top_flag` of `None`.

The existing test suite must keep passing.
