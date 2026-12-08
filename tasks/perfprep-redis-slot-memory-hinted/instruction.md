Extend `CLUSTER SLOT-STATS` so that, when `cluster-slot-stats-enabled` is enabled, every returned slot includes a `memory-bytes` metric equal to the exact memory used by keys in that slot.

Keep the value correct for all core Redis value types as keys are created, changed, deleted, expired, loaded from RDB, migrated between cluster nodes, and actively defragmented. Add `memory-bytes` as a supported `ORDERBY` metric and update the command metadata/schema accordingly.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
