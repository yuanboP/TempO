Extend `ibis.memtable` so it accepts a `pyarrow.dataset.Dataset` directly.

The resulting table expression must infer its schema from the dataset and behave like a normal Ibis table. In particular, supported backends such as DuckDB must be able to execute filters and aggregations over it.

Keep existing `ibis.memtable` inputs and backend behavior working. Implement the feature in the Ibis checkout at `/root/ibis`.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
