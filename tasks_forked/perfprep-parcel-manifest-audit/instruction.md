## Manifest audit

A supervisor reviewing a truck's manifest can see where each parcel lands
(`Depot.route`) and how full each bin will be (`Depot.bin_loads`), but not which
*other* rules in the table would also have accepted a parcel. When two rules
overlap, the lower priority one never fires, and nobody notices until a bin sits
empty for a week.

Add `Depot.audit_manifest(parcels)`. It takes an iterable of `Parcel` and returns a
dict with three keys:

- `"rows"` -- one entry per parcel, in manifest order, each a dict with:
  - `"barcode"` -- the parcel's barcode
  - `"rule_id"` / `"bin_id"` -- the winning rule and the bin it feeds, or `None` when
    no rule accepts the address
  - `"fields"` -- the fields captured by the winning rule, `{}` when nothing wins
  - `"candidates"` -- the ids of every rule that accepts the address, in table order
- `"unrouted"` -- barcodes of the parcels no rule accepts, in manifest order
- `"shadowed"` -- `{rule_id: count}` counting, per rule, the parcels it accepted but
  did not win; a rule that never loses is absent from the mapping

Addresses are read the same way `route` reads them, so the winning rule for a parcel
is always the first entry of its `candidates` list.
