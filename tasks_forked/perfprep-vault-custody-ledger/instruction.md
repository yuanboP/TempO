## Add a custody ledger

Custodians currently have to ask for one receipt at a time
(`vault.custody.custodian_receipt`). Compliance reviews arrive as a flat list of
leaf ids that has been pasted together from several bundles, in no particular
order, and they want one table back.

Add `custody_ledger(store, leaf_ids)` to `vault/custody.py`.

**Arguments**

- `store` - a `vault.store.Store`
- `leaf_ids` - an iterable of leaf ids, possibly repeated, possibly drawn from
  many different bundles, in arbitrary order

**Returns**

A `list` of `dict` rows, one row per *distinct* leaf id, each with exactly these
keys:

- `"leaf"` - the leaf id
- `"bundle"` - the id of the bundle that leaf belongs to
- `"custodian"` - the leaf's custodian
- `"seal"` - the seal of the bundle that leaf belongs to
- `"position"` - the leaf's 1-based position within its bundle's stored order

Rows are sorted by `("bundle", "position")`.

**Behaviour**

- A repeated leaf id produces a single row.
- An empty `leaf_ids` produces `[]`.
- A leaf id that the store does not know raises `KeyError`.
- The `"seal"` value for a leaf must equal what `vault.probe.seal_for` reports
  for that leaf's bundle, and the `"position"` value must match the leaf's index
  in `store.leaves_in(bundle)` counting from 1.

Export `custody_ledger` from `vault/__init__.py` alongside the other custody
helpers. The existing tests must keep passing.
