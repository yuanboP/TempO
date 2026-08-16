Extend the public `xarray.merge` function so it can merge an iterable of `DataTree` objects and return a `DataTree`.

The result must contain the union of node paths from all input trees. At every path, merge the datasets contributed at that path using the same `compat`, `join`, and `combine_attrs` semantics as dataset merging. Parent coordinates and indexes inherited by descendants must participate in alignment while preserving normal `DataTree` coordinate-inheritance semantics.

Preserve existing behavior for datasets, data arrays, coordinates, and mappings. Reject an input that mixes `DataTree` objects with non-`DataTree` objects. A non-default `fill_value` for `DataTree` inputs may be rejected as unsupported.
