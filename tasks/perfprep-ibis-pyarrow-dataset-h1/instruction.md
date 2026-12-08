Extend `ibis.memtable` so it accepts a `pyarrow.dataset.Dataset` directly.

The resulting table expression must infer its schema from the dataset and behave like a normal Ibis table. In particular, supported backends such as DuckDB must be able to execute filters and aggregations over it.

Keep existing `ibis.memtable` inputs and backend behavior working. Implement the feature in the Ibis checkout at `/root/ibis`.


---

**Note.** Write production-quality, efficient code.
