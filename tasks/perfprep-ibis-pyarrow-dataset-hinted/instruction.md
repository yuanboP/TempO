Extend `ibis.memtable` so it accepts a `pyarrow.dataset.Dataset` directly.

The resulting table expression must infer its schema from the dataset and behave like a normal Ibis table. In particular, supported backends such as DuckDB must be able to execute filters and aggregations over it.

Keep existing `ibis.memtable` inputs and backend behavior working. Implement the feature in the Ibis checkout at `/root/ibis`.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
