## Rack drift audit

`RackPlanner` already orders a rack for rotation and estimates settling times.
Before a rack is signed off, the cellar office also has to know which casks in
it have drifted past the rack's tolerance.

Add a method `drift_audit(self, rack)` to `RackPlanner` in
`cellarworks/racking.py`.

For every code listed in `rack.codes`:

- If the cellar does not hold that cask at all, skip it.
- Read the cask's `strength`, `residue` and `oak_index`, and its maturation
  `curve`.
- Let `seasons = min(rack.seasons, len(curve))`.
- `drift = round(sum(curve[:seasons]) * (oak_index / 10.0) - residue * (strength / 100.0), 3)`
- Keep the cask only when `drift > rack.tolerance`.

Return a list of `(code, drift)` tuples, sorted by `drift` descending and, for
equal drift, by `code` ascending.

The existing behaviour of `RackPlanner` must not change.
