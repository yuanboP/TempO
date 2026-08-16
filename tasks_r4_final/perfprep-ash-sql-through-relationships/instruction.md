Add support for Ash relationship definitions that use `through` paths in SQL-backed queries.

A `has_many` or `has_one` relationship declared with `through [:relationship, ...]` must work anywhere an ordinary relationship path works, including filters, joins, nested relationship paths, and aggregates. Existing non-through relationship behavior must remain unchanged.
