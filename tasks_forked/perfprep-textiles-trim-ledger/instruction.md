## Trim allowance ledger

The cutting floor wants a per-order view of the trim each cutting order leaves
on the bolt, so the day's dockets can be sorted by how much cloth the run gives
back to the offcut bin.

Add `trim_allowance_ledger(catalog, run)` to `ripstop/reports.py`.

It takes a `Catalog` and a `Run` and returns a list of dicts, one per order in
the run that draws at least one bolt. Each dict has exactly these keys:

- `order_id` -- the order's id
- `pattern_key` -- the pattern the order is cut against
- `trim_mm_per_bolt` -- the trim the order's pattern leaves on a single bolt
- `bolts` -- the number of bolts the order draws
- `allowance_mm` -- `trim_mm_per_bolt` multiplied by `bolts`

The list is ordered by `allowance_mm` descending, and ties are broken by
`order_id` ascending.

Orders that draw no bolts (`bolts` of zero or less) are left out entirely; a
run with no qualifying orders gives back an empty list.
