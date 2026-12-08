## Add `reports.shelf_audit(policy, accessions)`

Curators want a single audit object for a policy document and a list of
accession codes, so they can see where a shipment would land before it is
unpacked.

Add `shelf_audit(policy, accessions)` to `vaultgrid/reports.py`. It takes a
`Policy` and an iterable of accession codes and returns a dict with exactly
these keys:

- `"policy"` -- the policy name.
- `"rows"` -- a list, one entry per accession that some rule claims, in the
  order the accessions were supplied. Each entry is a dict with the keys
  `"accession"`, `"vault"`, `"rule"` and `"shelf"`, carrying the same values
  the placement for that accession carries.
- `"per_vault"` -- a dict mapping vault name to the number of rows that landed
  in it. Only vaults that received at least one accession appear, and the keys
  are in sorted order.
- `"unplaced"` -- a list of the accession codes no rule claimed, in the order
  they were supplied.

A repeated accession code appears once per occurrence, in every part of the
result. If `accessions` is empty, `rows`, `per_vault` and `unplaced` are all
empty.

The existing report functions and tests must keep working unchanged.
